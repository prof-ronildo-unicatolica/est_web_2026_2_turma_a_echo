"""Testes HTTP de cadastro, login, JWT e controle de acesso por perfil."""

import pytest

from app.core.security import decode_access_token
from app.repositories.usuario_repository import UsuarioRepository

BASE = "/api/v1/auth"


@pytest.mark.parametrize("rota", ["register", "login"])
@pytest.mark.parametrize(
    ("caso", "campo", "tipo"),
    [
        ("email_ausente", "email", "missing"),
        ("email_tipo_invalido", "email", "string_type"),
        ("senha_tipo_invalido", "senha", "string_type"),
        ("senha_ausente", "senha", "missing"),
    ],
)
def test_validacao_http_nao_expoe_entrada(client, rota, caso, campo, tipo):
    senha_ficticia = "marcador-ficticio-para-validacao"
    payload = {"nome": "Cliente", "email": "nova@example.com", "senha": senha_ficticia}
    if caso == "email_ausente":
        del payload["email"]
    elif caso == "senha_ausente":
        del payload["senha"]
    elif caso == "email_tipo_invalido":
        payload["email"] = ["nova@example.com"]
    else:
        payload["senha"] = {"valor": senha_ficticia}

    resposta = client.post(f"{BASE}/{rota}", json=payload)

    assert resposta.status_code == 422
    assert senha_ficticia not in resposta.text
    erro, = resposta.json()["detail"]
    assert erro["loc"] == ["body", campo]
    assert erro["type"] == tipo
    assert set(erro) == {"loc", "msg", "type"}


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("nome", ""),
        ("nome", " \t "),
        ("nome", "N" * 101),
        ("nome", "Nome\x00"),
        ("email", "sem-arroba.example"),
        ("email", "nome..sobrenome@example.com"),
        ("email", "nome@-example.com"),
        ("email", f"{'a' * 64}@{'b' * 63}.{'c' * 18}.com"),
        ("senha", ""),
        ("senha", "s" * 73),
        ("senha", "é" * 37),
    ],
)
def test_cadastro_recusa_campos_invalidos(client, db_session, campo, valor):
    payload = {"nome": "Cliente", "email": "nova@example.com", "senha": "senha-ficticia"}
    payload[campo] = valor

    resposta = client.post(f"{BASE}/register", json=payload)

    assert resposta.status_code == 422
    assert UsuarioRepository(db_session).get_by_email(payload["email"]) is None
    if campo == "senha" and valor:
        assert valor not in resposta.text


def test_cadastro_publico_normaliza_nome_e_preserva_senha_unicode(client):
    nome = "N" * 100
    email = f"{'A' * 64}@{'b' * 63}.{'c' * 17}.com"
    senha = f" {'é' * 35} "
    dados_login = {"email": email, "senha": senha}
    cadastro = client.post(
        f"{BASE}/register",
        json={**dados_login, "nome": f"  {nome}  ", "is_admin": True},
    )

    assert cadastro.status_code == 201
    assert cadastro.json() == {"nome": nome, "email": email, "is_admin": False}
    login = client.post(f"{BASE}/login", json=dados_login)
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    token = login.json()["access_token"]
    assert decode_access_token(token)["sub"] == email
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get(f"{BASE}/me", headers=headers).json() == cadastro.json()
    assert client.get(f"{BASE}/admin/verificacao", headers=headers).status_code == 403
    sem_espacos = client.post(f"{BASE}/login", json={**dados_login, "senha": senha.strip()})
    assert sem_espacos.status_code == 401


def test_cadastro_com_email_duplicado_retorna_409(client):
    resposta = client.post(
        f"{BASE}/register",
        json={"nome": "Outro", "email": "cliente@hotel.com", "senha": "senha-ficticia"},
    )

    assert resposta.status_code == 409


def test_cadastro_com_email_inserido_apos_consulta_retorna_409(
    client, db_session, monkeypatch
):
    # Simula uma consulta inicial que ainda não viu o cadastro concorrente.
    monkeypatch.setattr(UsuarioRepository, "email_exists", lambda *_: False)
    resposta = client.post(
        f"{BASE}/register",
        json={"nome": "Outro", "email": "cliente@hotel.com", "senha": "senha-ficticia"},
    )

    assert resposta.status_code == 409
    assert UsuarioRepository(db_session).get_by_email("cliente@hotel.com") is not None


def test_login_recusa_senha_que_ultrapassa_limite_bcrypt(client):
    senha = "é" * 36
    email = "limite@example.com"
    cadastro = client.post(
        f"{BASE}/register", json={"nome": "Cliente", "email": email, "senha": senha}
    )
    assert cadastro.status_code == 201

    resposta = client.post(f"{BASE}/login", json={"email": email, "senha": f"{senha}a"})

    assert resposta.status_code == 401


def test_login_com_hash_invalido_retorna_401(client, db_session):
    email = "hash-invalido@example.com"
    UsuarioRepository(db_session).create("Cliente", email, "hash-invalido")

    resposta = client.post(f"{BASE}/login", json={"email": email, "senha": "ficticia"})

    assert resposta.status_code == 401


def test_login_preserva_email_legado_com_formato_nao_aceito_no_cadastro(client, db_session):
    repositorio = UsuarioRepository(db_session)
    senha_hash = repositorio.get_by_email("cliente@hotel.com").senha_hash
    repositorio.create("Cliente legado", "Conta-Antiga", senha_hash)

    resposta = client.post(
        f"{BASE}/login", json={"email": "Conta-Antiga", "senha": "cliente123"}
    )

    assert resposta.status_code == 200
    assert decode_access_token(resposta.json()["access_token"])["sub"] == "Conta-Antiga"


def test_login_valido_retorna_token(client):
    resp = client.post(
        f"{BASE}/login", json={"email": "cliente@hotel.com", "senha": "cliente123"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


@pytest.mark.parametrize("senha", ["errada", ""])
def test_login_invalido_retorna_401(client, senha):
    resp = client.post(
        f"{BASE}/login", json={"email": "cliente@hotel.com", "senha": senha}
    )
    assert resp.status_code == 401


def test_rota_protegida_sem_token_e_bloqueada(client):
    resp = client.get(f"{BASE}/me")
    assert resp.status_code in (401, 403)


def test_rota_protegida_com_token_retorna_perfil(client):
    token = client.post(
        f"{BASE}/login", json={"email": "cliente@hotel.com", "senha": "cliente123"}
    ).json()["access_token"]
    resp = client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "cliente@hotel.com"
    assert body["is_admin"] is False
    assert "senha" not in body  # a senha nunca deve vazar na resposta


def test_cliente_nao_acessa_rota_admin(client):
    token = client.post(
        f"{BASE}/login", json={"email": "cliente@hotel.com", "senha": "cliente123"}
    ).json()["access_token"]
    resp = client.get(
        f"{BASE}/admin/verificacao", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


def test_admin_acessa_rota_admin(client):
    token = client.post(
        f"{BASE}/login", json={"email": "admin@hotel.com", "senha": "admin123"}
    ).json()["access_token"]
    resp = client.get(
        f"{BASE}/admin/verificacao", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
