import uuid
from decimal import Decimal

import pytest
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from app.core.security import create_access_token
from app.models.hotel import Cidade, Hotel, Quarto
from app.repositories.quarto_repository import QuartoRepository
from app.schemas.quarto import QuartoCreateSchema, QuartoUpdateSchema
from app.services.excecoes import (
    HotelNaoEncontradoError,
    NumeroQuartoJaExisteError,
    QuartoNaoEncontradoError,
)
from app.services.quarto_service import QuartoService

BASE = "/api/v1/quartos"


@pytest.fixture
def hoteis_quartos(db_session):
    cidade = Cidade(nome="Quixadá")
    primeiro = Hotel(nome="Hotel A", estrelas=3, cidade=cidade)
    segundo = Hotel(nome="Hotel B", estrelas=4, cidade=cidade)
    db_session.add_all([primeiro, segundo])
    db_session.commit()
    return primeiro, segundo


@pytest.fixture
def dados_quarto_api(hoteis_quartos):
    return {
        "hotel_id": str(hoteis_quartos[0].id),
        "numero": "101",
        "tipo": "Standard",
        "preco_diaria": "99999999.99",
        "max_adultos": 2,
    }


@pytest.fixture
def headers_admin_quartos():
    return {"Authorization": f"Bearer {create_access_token('admin@hotel.com')}"}


def test_repository_crud_com_filtro_e_decimal(
    db_session, hoteis_quartos, dados_quarto_api
):
    repo = QuartoRepository(db_session)
    dados = QuartoCreateSchema.model_validate(dados_quarto_api).model_dump()
    quarto = repo.create(Quarto(**dados))
    outro = repo.create(Quarto(**(dados | {"hotel_id": hoteis_quartos[1].id})))
    db_session.commit()

    assert len(repo.list()) == 2
    assert repo.list(hotel_id=hoteis_quartos[0].id) == [quarto]
    assert repo.get_by_hotel_and_numero(outro.hotel_id, "101") == outro
    encontrado = repo.get_by_id(quarto.id)
    assert encontrado is quarto
    assert isinstance(encontrado.preco_diaria, Decimal)
    assert encontrado.preco_diaria == Decimal("99999999.99")

    encontrado.preco_diaria = Decimal("15.07")
    assert repo.update(encontrado) is encontrado
    db_session.commit()
    assert repo.get_by_id(quarto.id).preco_diaria == Decimal("15.07")

    quarto_id = quarto.id
    repo.delete(quarto)
    db_session.commit()
    assert repo.get_by_id(quarto_id) is None
    assert repo.list() == [outro]


def test_service_valida_hotel_e_quarto_inexistentes(db_session, dados_quarto_api):
    service = QuartoService(db_session)
    ausente = uuid.uuid4()
    dados = QuartoCreateSchema.model_validate(dados_quarto_api | {"hotel_id": ausente})
    with pytest.raises(HotelNaoEncontradoError):
        service.criar(dados)
    with pytest.raises(HotelNaoEncontradoError):
        service.listar(hotel_id=ausente)
    with pytest.raises(QuartoNaoEncontradoError):
        service.buscar_por_id(ausente)
    with pytest.raises(QuartoNaoEncontradoError):
        service.atualizar(ausente, QuartoUpdateSchema())
    with pytest.raises(QuartoNaoEncontradoError):
        service.excluir(ausente)


def test_service_atualiza_parcialmente_e_valida_antes_de_mutar(
    db_session, hoteis_quartos, dados_quarto_api, monkeypatch
):
    service = QuartoService(db_session)
    dados = QuartoCreateSchema.model_validate(dados_quarto_api)
    quarto_id = service.criar(dados).id
    quarto = service.buscar_por_id(quarto_id)
    service.criar(dados.model_copy(update={"hotel_id": hoteis_quartos[1].id}))

    with pytest.raises(HotelNaoEncontradoError):
        service.atualizar(
            quarto_id, QuartoUpdateSchema(tipo="Suíte", hotel_id=uuid.uuid4())
        )

    def verificar_antes_de_rollback():
        assert quarto.tipo == "Standard"
        assert quarto.hotel_id == hoteis_quartos[0].id
        assert quarto not in db_session.dirty
        rollback_original()

    rollback_original = db_session.rollback
    with monkeypatch.context() as patch:
        patch.setattr(db_session, "rollback", verificar_antes_de_rollback)
        with pytest.raises(NumeroQuartoJaExisteError):
            service.atualizar(
                quarto_id,
                QuartoUpdateSchema(tipo="Suíte", hotel_id=hoteis_quartos[1].id),
            )

    atualizado = service.atualizar(quarto_id, QuartoUpdateSchema(tipo=" Suíte "))
    assert atualizado.tipo == "Suíte"
    assert atualizado.hotel_id == hoteis_quartos[0].id
    assert atualizado.numero == "101"
    assert atualizado.preco_diaria == Decimal("99999999.99")

    movido = service.atualizar(
        quarto_id, QuartoUpdateSchema(hotel_id=hoteis_quartos[1].id, numero="102")
    )
    assert movido.hotel_id == hoteis_quartos[1].id
    assert movido.numero == "102"
    assert movido.tipo == "Suíte"


@pytest.mark.parametrize("operacao", ["criar", "atualizar"])
def test_service_trata_conflito_no_banco_e_reutiliza_sessao(
    db_session, dados_quarto_api, monkeypatch, operacao
):
    service = QuartoService(db_session)
    dados = QuartoCreateSchema.model_validate(dados_quarto_api)
    service.criar(dados)
    outro = service.criar(dados.model_copy(update={"numero": "102"}))
    outro_id = outro.id
    # A consulta prévia não viu a linha conflitante. A restrição real do banco
    # reproduz o erro que chegaria ao service numa corrida entre transações.
    monkeypatch.setattr(service.repository, "get_by_hotel_and_numero", lambda *_: None)

    with pytest.raises(NumeroQuartoJaExisteError) as erro:
        if operacao == "criar":
            service.criar(dados)
        else:
            service.atualizar(outro_id, QuartoUpdateSchema(numero="101", tipo="Suíte"))

    assert isinstance(erro.value.__cause__, IntegrityError)
    assert service.buscar_por_id(outro_id).numero == "102"
    assert service.buscar_por_id(outro_id).tipo == "Standard"
    assert service.criar(dados.model_copy(update={"numero": "103"})).id is not None
    assert len(service.listar()) == 3


def test_service_reverte_exclusao_quando_commit_falha(db_session, dados_quarto_api):
    service = QuartoService(db_session)
    quarto = service.criar(QuartoCreateSchema.model_validate(dados_quarto_api))
    quarto_id = quarto.id

    def falha_commit(_):
        raise IntegrityError("falha de teste", {}, Exception("erro não relacionado"))

    event.listen(db_session, "before_commit", falha_commit, once=True)
    with pytest.raises(IntegrityError, match="falha de teste"):
        service.excluir(quarto_id)

    assert service.buscar_por_id(quarto_id).numero == "101"
    service.excluir(quarto_id)
    with pytest.raises(QuartoNaoEncontradoError):
        service.buscar_por_id(quarto_id)


@pytest.mark.parametrize("operacao", ["criar", "atualizar"])
def test_service_responde_com_dados_da_propria_transacao(
    db_session, dados_quarto_api, operacao
):
    service = QuartoService(db_session)
    dados = QuartoCreateSchema.model_validate(dados_quarto_api)
    quarto_id = service.criar(dados).id if operacao == "atualizar" else None

    def bloquear_releitura(estado):
        if estado.is_column_load:
            pytest.fail("A resposta consultou uma segunda vez o quarto após o commit.")

    def depois_do_commit(sessao):
        event.listen(sessao, "do_orm_execute", bloquear_releitura)

    event.listen(db_session, "after_commit", depois_do_commit, once=True)
    if operacao == "criar":
        resposta = service.criar(dados)
        assert resposta.preco_diaria == Decimal("99999999.99")
    else:
        resposta = service.atualizar(
            quarto_id, QuartoUpdateSchema(preco_diaria="15.07")
        )
        assert resposta.preco_diaria == Decimal("15.07")


def test_api_crud_publico_nas_consultas_e_precisao(
    client, hoteis_quartos, dados_quarto_api, headers_admin_quartos
):
    criado = client.post(BASE, json=dados_quarto_api, headers=headers_admin_quartos)
    assert criado.status_code == 201
    dados = criado.json()
    assert dados["preco_diaria"] == "99999999.99"
    assert dados["max_criancas"] == 0
    url = f"{BASE}/{dados['id']}"

    outro_hotel = dados_quarto_api | {"hotel_id": str(hoteis_quartos[1].id)}
    assert (
        client.post(BASE, json=outro_hotel, headers=headers_admin_quartos).status_code
        == 201
    )
    lista = client.get(BASE)
    assert lista.status_code == 200
    assert len(lista.json()) == 2
    filtrada = client.get(BASE, params={"hotel_id": dados["hotel_id"]})
    assert filtrada.status_code == 200
    assert filtrada.json() == [dados]
    consulta = client.get(url)
    assert consulta.status_code == 200
    assert consulta.json() == dados

    atualizado = client.put(
        url,
        json={"preco_diaria": "15.07", "max_criancas": 1},
        headers=headers_admin_quartos,
    )
    assert atualizado.status_code == 200
    assert atualizado.json() == dados | {"preco_diaria": "15.07", "max_criancas": 1}
    excluido = client.delete(url, headers=headers_admin_quartos)
    assert excluido.status_code == 204
    assert excluido.content == b""
    assert client.get(url).status_code == 404


def test_api_responde_404_409_e_422(client, dados_quarto_api, headers_admin_quartos):
    headers = headers_admin_quartos
    ausente = str(uuid.uuid4())
    assert client.get(BASE, params={"hotel_id": ausente}).status_code == 404
    assert client.get(BASE, params={"hotel_id": "inválido"}).status_code == 422
    assert client.get(f"{BASE}/inválido").status_code == 422
    assert client.get(f"{BASE}/{ausente}").status_code == 404
    assert client.put(f"{BASE}/{ausente}", json={}, headers=headers).status_code == 404
    assert client.delete(f"{BASE}/{ausente}", headers=headers).status_code == 404

    sem_hotel = dados_quarto_api | {"hotel_id": ausente}
    assert client.post(BASE, json=sem_hotel, headers=headers).status_code == 404
    invalido = dados_quarto_api | {"preco_diaria": "1.001"}
    assert client.post(BASE, json=invalido, headers=headers).status_code == 422
    criado = client.post(BASE, json=dados_quarto_api, headers=headers)
    assert criado.status_code == 201
    url = f"{BASE}/{criado.json()['id']}"
    assert client.post(BASE, json=dados_quarto_api, headers=headers).status_code == 409
    assert (
        client.put(url, json={"hotel_id": ausente}, headers=headers).status_code == 404
    )
    assert client.put(url, json={"numero": None}, headers=headers).status_code == 422
    segundo = client.post(
        BASE, json=dados_quarto_api | {"numero": "102"}, headers=headers
    )
    assert segundo.status_code == 201
    conflito = client.put(url, json={"numero": "102", "tipo": "Suíte"}, headers=headers)
    assert conflito.status_code == 409
    assert client.get(url).json() == criado.json()


@pytest.mark.parametrize("metodo", ["POST", "PUT", "DELETE"])
@pytest.mark.parametrize(
    ("credencial", "status_esperado"),
    [("ausente", 403), ("invalida", 401), ("cliente", 403)],
)
def test_api_bloqueia_escrita_sem_autorizacao(
    client, dados_quarto_api, metodo, credencial, status_esperado
):
    credenciais = {
        "ausente": {},
        "invalida": {"Authorization": "Bearer invalido"},
        "cliente": {
            "Authorization": f"Bearer {create_access_token('cliente@hotel.com')}"
        },
    }
    url = BASE if metodo == "POST" else f"{BASE}/{uuid.uuid4()}"
    payload = {} if metodo == "DELETE" else {"json": dados_quarto_api}
    resposta = client.request(metodo, url, headers=credenciais[credencial], **payload)

    assert resposta.status_code == status_esperado
    assert client.get(BASE).json() == []
