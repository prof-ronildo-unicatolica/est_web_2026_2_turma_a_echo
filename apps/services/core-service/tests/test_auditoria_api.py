from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
from bson import ObjectId
from pymongo.errors import AutoReconnect, ServerSelectionTimeoutError

from app.core.database import get_mongo_db
from app.core.security import create_access_token
from app.main import app

ROTA = "/api/v1/admin/auditoria"


@pytest.fixture
def mongo_auditoria(client, monkeypatch):
    cursor = Mock(to_list=AsyncMock(return_value=[]))
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    colecao = Mock(count_documents=AsyncMock(return_value=0))
    colecao.find.return_value = cursor
    mongo = MagicMock()
    mongo.__getitem__.return_value = colecao
    dependencia = Mock(return_value=mongo)

    def get_mongo_db_teste():
        return dependencia()

    monkeypatch.setitem(app.dependency_overrides, get_mongo_db, get_mongo_db_teste)
    return dependencia, colecao, cursor


def _headers_token(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def headers_admin():
    return _headers_token(create_access_token("admin@hotel.com"))


def test_admin_consulta_logs_na_colecao_correta(client, headers_admin, mongo_auditoria):
    dependencia, colecao, cursor = mongo_auditoria
    log_id = ObjectId()
    colecao.count_documents.return_value = 1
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

    resposta = client.get(ROTA, headers=headers_admin)

    assert resposta.status_code == 200
    assert resposta.json() == {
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
        "total": 1,
        "total_paginas": 1,
    }
    dependencia.assert_called_once_with()
    dependencia.return_value.__getitem__.assert_called_once_with("logs_auditoria")


@pytest.mark.parametrize(
    ("caso", "status_esperado", "detalhe", "autenticacao"),
    [
        ("cliente", 403, "Acesso restrito a administradores", None),
        ("ausente", 403, "Not authenticated", None),
        ("invalido", 401, "Token invalido ou expirado", "Bearer"),
        ("expirado", 401, "Token invalido ou expirado", "Bearer"),
    ],
)
def test_acesso_rejeitado_sem_consultar_mongo(
    client, mongo_auditoria, caso, status_esperado, detalhe, autenticacao
):
    dependencia, colecao, _ = mongo_auditoria
    tokens = {
        "cliente": create_access_token("cliente@hotel.com"),
        "invalido": "token-invalido",
        "expirado": create_access_token(
            "admin@hotel.com", expires_delta=timedelta(seconds=-1)
        ),
    }
    headers = _headers_token(tokens[caso]) if caso in tokens else {}

    resposta = client.get(ROTA, headers=headers)

    assert resposta.status_code == status_esperado
    assert resposta.json() == {"detail": detalhe}
    assert resposta.headers.get("www-authenticate") == autenticacao
    dependencia.assert_not_called()
    assert colecao.mock_calls == []


def test_consulta_aplica_filtros_e_paginacao(client, headers_admin, mongo_auditoria):
    _, colecao, cursor = mongo_auditoria
    colecao.count_documents.return_value = 201

    resposta = client.get(
        ROTA,
        headers=headers_admin,
        params={
            "pagina": 2,
            "limite": 100,
            "evento": "disciplina.criada",
            "data_inicio": "2026-12-09T09:00:00-03:00",
            "data_fim": "2026-12-09T12:00:00.123456Z",
        },
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "registros": [],
        "pagina": 2,
        "limite": 100,
        "total": 201,
        "total_paginas": 3,
    }
    filtro = {
        "evento": {"$eq": "disciplina.criada", "$not": {"$type": "array"}},
        "timestamp": {
            "$gte": "2026-12-09T12:00:00+00:00",
            "$lte": "2026-12-09T12:00:00.123456+00:00",
            "$not": {"$type": "array"},
        },
    }
    colecao.count_documents.assert_awaited_once_with(
        filtro, collation={"locale": "simple"}
    )
    assert colecao.find.call_args.args[0] == filtro
    cursor.sort.assert_called_once_with([("timestamp", -1), ("_id", -1)])
    cursor.skip.assert_called_once_with(100)
    cursor.to_list.assert_awaited_once_with(length=100)


@pytest.mark.parametrize(
    "parametros",
    [
        {"pagina": 0},
        {"pagina": "primeira"},
        {"pagina": 2**63},
        {"limite": 0},
        {"limite": 101},
        {"limite": "1.5"},
        {"evento": ""},
        {"evento": " \t "},
        {"evento": "evento\x00invalido"},
        {"data_inicio": "invalida"},
        {"data_fim": "2026-12-09T12:00:00"},
        {"data_inicio": "0001-01-01T00:00:00+01:00"},
        {
            "data_inicio": "2026-12-09T12:00:00Z",
            "data_fim": "2026-12-09T13:00:00+02:00",
        },
    ],
)
def test_parametros_invalidos_retornam_422_sem_consulta(
    client, headers_admin, mongo_auditoria, parametros
):
    _, colecao, _ = mongo_auditoria

    resposta = client.get(ROTA, headers=headers_admin, params=parametros)

    assert resposta.status_code == 422
    assert colecao.mock_calls == []


def test_validacao_da_consulta_nao_reflete_o_valor_invalido(client, headers_admin):
    valor = "mongodb://usuario:segredo@servidor-interno:27017"

    resposta = client.get(ROTA, headers=headers_admin, params={"data_inicio": valor})

    assert resposta.status_code == 422
    assert "segredo" not in resposta.text
    assert "servidor-interno" not in resposta.text
    (erro,) = resposta.json()["detail"]
    assert erro["loc"] == ["query", "data_inicio"]
    assert set(erro) == {"type", "loc", "msg"}


@pytest.mark.parametrize("operacao", ["contagem", "leitura"])
def test_mongo_indisponivel_retorna_503_sem_detalhes(
    client, headers_admin, mongo_auditoria, operacao
):
    _, colecao, cursor = mongo_auditoria
    detalhe = "Falha ao conectar a mongodb://usuario:segredo@servidor-interno:27017"
    if operacao == "contagem":
        colecao.count_documents.side_effect = ServerSelectionTimeoutError(detalhe)
    else:
        cursor.to_list.side_effect = AutoReconnect(detalhe)

    resposta = client.get(ROTA, headers=headers_admin)

    assert resposta.status_code == 503
    assert resposta.json() == {
        "detail": "Logs de auditoria temporariamente indisponíveis."
    }


def test_resposta_preserva_apenas_campos_permitidos(
    client, headers_admin, mongo_auditoria
):
    _, colecao, cursor = mongo_auditoria
    log_id = ObjectId()
    colecao.count_documents.return_value = 1
    cursor.to_list.return_value = [
        {
            "_id": log_id,
            "evento": "evento.desconhecido",
            "timestamp": "2026-12-09T12:00:00+00:00",
            "nome": "nome-privado",
            "professor_id": "professor-privado",
            "payload": {"token": "token-privado"},
            "senha_hash": "hash-privado",
        }
    ]

    resposta = client.get(ROTA, headers=headers_admin)

    assert resposta.status_code == 200
    assert resposta.json()["registros"] == [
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
    projecao = colecao.find.call_args.kwargs["projection"]
    assert set(projecao) == set(resposta.json()["registros"][0])
    assert all(valor == 1 for valor in projecao.values())


def test_rota_de_auditoria_aceita_apenas_leitura(
    client, headers_admin, mongo_auditoria
):
    dependencia, _, _ = mongo_auditoria

    resposta = client.post(ROTA, headers=headers_admin)

    assert resposta.status_code == 405
    assert resposta.headers["allow"] == "GET"
    dependencia.assert_not_called()
