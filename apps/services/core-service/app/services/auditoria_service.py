from datetime import datetime, timezone

from bson import Code, ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import DESCENDING

_CAMPOS_DISCIPLINA = {
    "disciplina_id": str,
    "nome": str,
    "ano": int,
    "semestre": int,
    "professor_id": str,
}
_PROJECAO = dict.fromkeys(("_id", "evento", "timestamp", *_CAMPOS_DISCIPLINA), 1)
_COLLATION = {"locale": "simple"}
_MAX_SKIP = 2**63 - 1


def _texto(valor: object) -> str | None:
    # Code é uma subclasse de str, mas representa JavaScript no BSON.
    return valor if isinstance(valor, str) and not isinstance(valor, Code) else None


def _evento_valido(valor: object) -> str | None:
    texto = _texto(valor)
    return texto if texto and texto.strip() and "\x00" not in texto else None


def _data_em_utc(data: datetime) -> str:
    if not isinstance(data, datetime) or data.utcoffset() is None:
        raise ValueError("A data deve ser um datetime com fuso horário.")
    try:
        # Usa a mesma precisão variável do isoformat() chamado pelo worker.
        return data.astimezone(timezone.utc).isoformat()
    except OverflowError as erro:
        raise ValueError("A data está fora do intervalo suportado em UTC.") from erro


def _timestamp_do_worker(valor: object) -> str | None:
    texto = _texto(valor)
    if texto is None or not texto.endswith("+00:00"):
        return None
    try:
        data = datetime.fromisoformat(texto)
    except ValueError:
        return None
    return texto if data.isoformat() == texto else None


def _serializar_log(documento: dict) -> dict:
    identificador = documento.get("_id")
    registro = {
        "_id": str(identificador) if isinstance(identificador, ObjectId) else None,
        "evento": _evento_valido(documento.get("evento")),
        "timestamp": _timestamp_do_worker(documento.get("timestamp")),
    }
    if registro["evento"] != "disciplina.criada":
        registro.update(dict.fromkeys(_CAMPOS_DISCIPLINA))
        return registro

    for campo, tipo in _CAMPOS_DISCIPLINA.items():
        valor = documento.get(campo)
        if tipo is int:
            # O BSON também pode decodificar inteiros como Int64.
            registro[campo] = (
                int(valor)
                if isinstance(valor, int) and not isinstance(valor, bool)
                else None
            )
        else:
            registro[campo] = _texto(valor)
    return registro


class AuditoriaService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self._colecao = db["logs_auditoria"]

    async def listar_logs(
        self,
        *,
        pagina: int = 1,
        limite: int = 20,
        evento: str | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
    ) -> dict:
        """Lista logs com limites de data inclusivos e metadados da consulta."""
        if not isinstance(pagina, int) or isinstance(pagina, bool) or pagina < 1:
            raise ValueError("A página deve ser um inteiro maior ou igual a 1.")
        if (
            not isinstance(limite, int)
            or isinstance(limite, bool)
            or not 1 <= limite <= 100
        ):
            raise ValueError("O limite deve ser um inteiro entre 1 e 100.")
        deslocamento = (pagina - 1) * limite
        if deslocamento > _MAX_SKIP:
            raise ValueError("A página excede o deslocamento suportado pelo MongoDB.")

        filtro = {}
        if evento is not None:
            texto_evento = _evento_valido(evento)
            if texto_evento is None:
                raise ValueError("O evento deve ser um texto não vazio e sem NUL.")
            # A igualdade nativa do MongoDB também pode casar elementos de arrays.
            filtro["evento"] = {"$eq": texto_evento, "$not": {"$type": "array"}}

        inicio = _data_em_utc(data_inicio) if data_inicio is not None else None
        fim = _data_em_utc(data_fim) if data_fim is not None else None
        if inicio is not None and fim is not None and inicio > fim:
            raise ValueError("A data inicial deve ser anterior ou igual à data final.")
        if inicio is not None or fim is not None:
            intervalo = {"$not": {"$type": "array"}}
            if inicio is not None:
                intervalo["$gte"] = inicio
            if fim is not None:
                intervalo["$lte"] = fim
            filtro["timestamp"] = intervalo

        total = await self._colecao.count_documents(filtro, collation=_COLLATION)
        cursor = (
            self._colecao.find(filtro, projection=_PROJECAO, collation=_COLLATION)
            .sort([("timestamp", DESCENDING), ("_id", DESCENDING)])
            .skip(deslocamento)
            .limit(limite)
        )
        documentos = await cursor.to_list(length=limite)
        return {
            "registros": [_serializar_log(documento) for documento in documentos],
            "pagina": pagina,
            "limite": limite,
            "total": total,
            "total_paginas": (total + limite - 1) // limite,
        }
