import uuid
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, delete, insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.hotel import Cidade, Hotel, Quarto
from app.models.tutorial import Base


@pytest.fixture
def sessao_quartos():
    engine = create_engine("sqlite://")
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys = ON")
            Base.metadata.create_all(connection)
            connection.commit()
            with Session(connection) as session:
                yield session
    finally:
        engine.dispose()


@pytest.fixture
def hoteis(sessao_quartos):
    cidade = Cidade(nome="Quixadá")
    primeiro = Hotel(nome="Hotel A", cidade=cidade, estrelas=3)
    segundo = Hotel(nome="Hotel B", cidade=cidade, estrelas=4)
    sessao_quartos.add_all([primeiro, segundo])
    sessao_quartos.flush()
    return primeiro, segundo


@pytest.fixture
def dados_quarto(hoteis):
    return {
        "hotel_id": hoteis[0].id,
        "numero": "101",
        "tipo": "Standard",
        "preco_diaria": Decimal("125.30"),
        "max_adultos": 2,
    }


def test_persiste_quarto_e_carrega_relacionamento(sessao_quartos, hoteis, dados_quarto):
    quarto = Quarto(**dados_quarto)
    sessao_quartos.add(quarto)
    sessao_quartos.flush()
    sessao_quartos.expire_all()

    assert quarto.id.version == 4
    assert quarto.max_criancas == 0
    assert isinstance(quarto.preco_diaria, Decimal)
    assert quarto.preco_diaria == Decimal("125.30")
    assert quarto.hotel is hoteis[0]
    assert hoteis[0].quartos == [quarto]


def test_default_de_criancas_tambem_existe_no_banco(sessao_quartos, dados_quarto):
    tabela = Quarto.__table__
    quarto_id = uuid.uuid4()
    sessao_quartos.execute(insert(tabela).values(id=quarto_id, **dados_quarto))
    consulta = select(tabela.c.max_criancas).where(tabela.c.id == quarto_id)

    assert sessao_quartos.execute(consulta).scalar_one() == 0


def test_mesmo_numero_em_hoteis_distintos(sessao_quartos, hoteis, dados_quarto):
    sessao_quartos.add(Quarto(**dados_quarto))
    sessao_quartos.add(Quarto(**(dados_quarto | {"hotel_id": hoteis[1].id})))
    sessao_quartos.flush()

    assert hoteis[0].quartos[0].numero == hoteis[1].quartos[0].numero == "101"


def test_rejeita_numero_duplicado_no_mesmo_hotel(sessao_quartos, dados_quarto):
    sessao_quartos.add_all([Quarto(**dados_quarto), Quarto(**dados_quarto)])

    with pytest.raises(IntegrityError):
        sessao_quartos.flush()


def test_remocao_do_hotel_exclui_quartos_no_banco(sessao_quartos, dados_quarto):
    quarto = Quarto(**dados_quarto)
    sessao_quartos.add(quarto)
    sessao_quartos.flush()

    hoteis = Hotel.__table__
    sessao_quartos.execute(delete(hoteis).where(hoteis.c.id == quarto.hotel_id))

    assert sessao_quartos.scalars(select(Quarto)).all() == []


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("hotel_id", uuid.uuid4()),
        ("hotel_id", None),
        ("numero", None),
        ("numero", "   "),
        ("numero", " \t\n"),
        ("tipo", None),
        ("tipo", ""),
        ("tipo", "\r\t"),
        ("preco_diaria", None),
        ("preco_diaria", Decimal("-0.01")),
        ("preco_diaria", Decimal("100000000.00")),
        ("max_adultos", None),
        ("max_adultos", 0),
        ("max_criancas", None),
        ("max_criancas", -1),
    ],
)
def test_banco_rejeita_quarto_invalido(sessao_quartos, dados_quarto, campo, valor):
    tabela = Quarto.__table__
    dados = dados_quarto | {"id": uuid.uuid4(), "max_criancas": 0} | {campo: valor}

    with pytest.raises(IntegrityError):
        sessao_quartos.execute(insert(tabela).values(**dados))
