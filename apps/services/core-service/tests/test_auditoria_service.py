import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from bson import Code, ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorCursor

from app.services.auditoria_service import AuditoriaService


@pytest.fixture
def mongo():
    colecao = MagicMock(spec=AsyncIOMotorCollection)
    cursor = MagicMock(spec=AsyncIOMotorCursor)
    colecao.count_documents = AsyncMock(return_value=0)
    colecao.find.return_value = cursor
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[])
    db = MagicMock()
    db.__getitem__.return_value = colecao
    return db, colecao, cursor


def test_lista_logs_na_colecao_de_auditoria_com_paginacao_padrao(mongo):
    db, colecao, cursor = mongo
    log_id = ObjectId()
    colecao.count_documents.return_value = 21
    cursor.to_list.return_value = [
        {
            "_id": log_id,
            "evento": "disciplina.criada",
            "timestamp": "2026-12-09T12:00:00.123456+00:00",
            "disciplina_id": "7",
            "nome": "Redes",
            "ano": 2026,
            "semestre": 2,
            "professor_id": "3",
        }
    ]

    resultado = asyncio.run(AuditoriaService(db).listar_logs())

    db.__getitem__.assert_called_once_with("logs_auditoria")
    colecao.count_documents.assert_awaited_once_with({}, collation={"locale": "simple"})
    assert colecao.find.call_args.args[0] == {}
    assert colecao.find.call_args.kwargs["collation"] == {"locale": "simple"}
    cursor.sort.assert_called_once_with([("timestamp", -1), ("_id", -1)])
    cursor.skip.assert_called_once_with(0)
    cursor.limit.assert_called_once_with(20)
    cursor.to_list.assert_awaited_once_with(length=20)
    assert resultado == {
        "registros": [
            {
                "_id": str(log_id),
                "evento": "disciplina.criada",
                "timestamp": "2026-12-09T12:00:00.123456+00:00",
                "disciplina_id": "7",
                "nome": "Redes",
                "ano": 2026,
                "semestre": 2,
                "professor_id": "3",
            }
        ],
        "pagina": 1,
        "limite": 20,
        "total": 21,
        "total_paginas": 2,
    }


def test_consulta_pagina_posterior_com_limite_maximo(mongo):
    db, colecao, cursor = mongo
    colecao.count_documents.return_value = 250

    resultado = asyncio.run(AuditoriaService(db).listar_logs(pagina=4, limite=100))

    cursor.skip.assert_called_once_with(300)
    cursor.limit.assert_called_once_with(100)
    cursor.to_list.assert_awaited_once_with(length=100)
    assert resultado == {
        "registros": [],
        "pagina": 4,
        "limite": 100,
        "total": 250,
        "total_paginas": 3,
    }


def test_consulta_colecao_vazia(mongo):
    db, _, _ = mongo

    assert asyncio.run(AuditoriaService(db).listar_logs()) == {
        "registros": [],
        "pagina": 1,
        "limite": 20,
        "total": 0,
        "total_paginas": 0,
    }


def test_usa_evento_literal_e_intervalo_inclusivo_em_utc_ao_contar_e_buscar(mongo):
    db, colecao, _ = mongo
    fuso = timezone(timedelta(hours=-3))
    inicio = datetime(2026, 12, 9, 9, tzinfo=fuso)
    fim = datetime(2026, 12, 9, 12, 0, 0, 1, tzinfo=timezone.utc)

    asyncio.run(
        AuditoriaService(db).listar_logs(evento="$ne", data_inicio=inicio, data_fim=fim)
    )

    filtro = {
        "evento": {"$eq": "$ne", "$not": {"$type": "array"}},
        "timestamp": {
            "$gte": "2026-12-09T12:00:00+00:00",
            "$lte": "2026-12-09T12:00:00.000001+00:00",
            "$not": {"$type": "array"},
        },
    }
    colecao.count_documents.assert_awaited_once_with(
        filtro, collation={"locale": "simple"}
    )
    assert colecao.find.call_args.args[0] == filtro


@pytest.mark.parametrize(
    ("parametro", "operador"), [("data_inicio", "$gte"), ("data_fim", "$lte")]
)
def test_aceita_limite_de_data_independente(mongo, parametro, operador):
    db, colecao, _ = mongo
    data = datetime(2026, 12, 9, tzinfo=timezone.utc)

    asyncio.run(AuditoriaService(db).listar_logs(**{parametro: data}))

    assert colecao.find.call_args.args[0] == {
        "timestamp": {
            operador: "2026-12-09T00:00:00+00:00",
            "$not": {"$type": "array"},
        }
    }


@pytest.mark.parametrize(
    "parametros",
    [
        {"pagina": 0},
        {"pagina": True},
        {"pagina": "1"},
        {"pagina": 2**63},
        {"limite": 0},
        {"limite": 101},
        {"limite": 1.5},
        {"limite": False},
        {"evento": ""},
        {"evento": "  "},
        {"evento": {"$ne": None}},
        {"evento": Code("disciplina.criada")},
        {"evento": ["disciplina.criada"]},
        {"evento": "evento\x00invalido"},
        {"data_inicio": "invalida"},
        {"data_fim": datetime(2026, 12, 9)},
        {"data_inicio": datetime.min.replace(tzinfo=timezone(timedelta(hours=1)))},
        {
            "data_inicio": datetime(2026, 12, 9, 12, tzinfo=timezone.utc),
            "data_fim": datetime(2026, 12, 9, 13, tzinfo=timezone(timedelta(hours=2))),
        },
    ],
)
def test_rejeita_entrada_invalida_antes_de_consultar_mongo(mongo, parametros):
    db, colecao, _ = mongo

    with pytest.raises(ValueError):
        asyncio.run(AuditoriaService(db).listar_logs(**parametros))

    assert colecao.mock_calls == []


def test_projeta_campos_permitidos_e_descarta_dados_sensiveis(mongo):
    db, colecao, cursor = mongo
    log_id = ObjectId()
    cursor.to_list.return_value = [
        {
            "_id": log_id,
            "evento": "disciplina.criada",
            "timestamp": "2026-12-09T12:00:00+00:00",
            "nome": {"senha": "secreta"},
            "disciplina_id": ["segredo"],
            "ano": True,
            "professor_id": Code("secreto", scope={"token": "secreto"}),
            "payload": {"token": "secreto"},
            "senha_hash": "segredo",
            "email": "privado@example.com",
        }
    ]

    resultado = asyncio.run(AuditoriaService(db).listar_logs())

    assert colecao.find.call_args.kwargs["projection"] == {
        "_id": 1,
        "evento": 1,
        "timestamp": 1,
        "disciplina_id": 1,
        "nome": 1,
        "ano": 1,
        "semestre": 1,
        "professor_id": 1,
    }
    assert resultado["registros"] == [
        {
            "_id": str(log_id),
            "evento": "disciplina.criada",
            "timestamp": "2026-12-09T12:00:00+00:00",
            "disciplina_id": None,
            "nome": None,
            "ano": None,
            "semestre": None,
            "professor_id": None,
        }
    ]
    colecao.insert_one.assert_not_called()
    colecao.update_one.assert_not_called()
    colecao.delete_one.assert_not_called()


def test_evento_desconhecido_preserva_metadados_e_oculta_campos_de_disciplina(mongo):
    db, _, cursor = mongo
    log_id = ObjectId()
    cursor.to_list.return_value = [
        {
            "_id": log_id,
            "evento": "evento.desconhecido",
            "timestamp": "2026-12-09T12:00:00+00:00",
            "disciplina_id": "7",
            "nome": "Informação privada",
            "ano": 2026,
            "semestre": 2,
            "professor_id": "3",
        }
    ]

    resultado = asyncio.run(AuditoriaService(db).listar_logs())

    assert resultado["registros"] == [
        {
            "_id": str(log_id),
            "evento": "evento.desconhecido",
            "timestamp": "2026-12-09T12:00:00+00:00",
            "disciplina_id": None,
            "nome": None,
            "ano": None,
            "semestre": None,
            "professor_id": None,
        }
    ]


def test_preserva_posicao_de_registros_incompletos_ou_malformados(mongo):
    db, colecao, cursor = mongo
    colecao.count_documents.return_value = 3
    cursor.to_list.return_value = [
        {"_id": {"token": "segredo"}, "evento": ["evento"], "timestamp": "invalido"},
        {"timestamp": "2026-12-09T12:00:00-03:00"},
        {},
    ]

    resultado = asyncio.run(AuditoriaService(db).listar_logs())

    assert resultado["total"] == 3
    assert (
        resultado["registros"]
        == [
            {
                "_id": None,
                "evento": None,
                "timestamp": None,
                "disciplina_id": None,
                "nome": None,
                "ano": None,
                "semestre": None,
                "professor_id": None,
            }
        ]
        * 3
    )
