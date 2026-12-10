import uuid
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.schemas.quarto import (
    QuartoCreateSchema,
    QuartoResponseSchema,
    QuartoUpdateSchema,
)


@pytest.fixture
def dados_quarto():
    return {
        "hotel_id": str(uuid.uuid4()),
        "numero": "101",
        "tipo": "Standard",
        "preco_diaria": "125.30",
        "max_adultos": 2,
    }


def test_cadastro_normaliza_textos_e_preserva_preco(dados_quarto):
    quarto = QuartoCreateSchema.model_validate(
        dados_quarto | {"numero": " 101 ", "tipo": " Standard \t"}
    )

    assert quarto.hotel_id == uuid.UUID(dados_quarto["hotel_id"])
    assert quarto.numero == "101"
    assert quarto.tipo == "Standard"
    assert isinstance(quarto.preco_diaria, Decimal)
    assert quarto.preco_diaria == Decimal("125.30")
    assert quarto.max_criancas == 0


@pytest.mark.parametrize(
    "campo", ["hotel_id", "numero", "tipo", "preco_diaria", "max_adultos"]
)
def test_cadastro_exige_campos_obrigatorios(dados_quarto, campo):
    dados_quarto.pop(campo)

    with pytest.raises(ValidationError):
        QuartoCreateSchema.model_validate(dados_quarto)


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("hotel_id", "uuid-invalido"),
        ("numero", ""),
        ("numero", " \t\n"),
        ("numero", "101\x00"),
        ("numero", "1" * 11),
        ("tipo", ""),
        ("tipo", "  "),
        ("tipo", "Stand\x00ard"),
        ("tipo", "x" * 51),
        ("preco_diaria", "-0.01"),
        ("preco_diaria", "NaN"),
        ("preco_diaria", "Infinity"),
        ("preco_diaria", "-Infinity"),
        ("preco_diaria", "100000000.00"),
        ("preco_diaria", "125.301"),
        ("preco_diaria", "0.001"),
        ("preco_diaria", 125.30),
        ("max_adultos", 0),
        ("max_adultos", 2147483648),
        ("max_adultos", 1.5),
        ("max_adultos", True),
        ("max_criancas", -1),
        ("max_criancas", 2147483648),
        ("max_criancas", 0.5),
        ("max_criancas", False),
        ("hotel_id", None),
        ("numero", None),
        ("tipo", None),
        ("preco_diaria", None),
        ("max_adultos", None),
        ("max_criancas", None),
    ],
)
def test_cadastro_e_atualizacao_rejeitam_entradas_invalidas(dados_quarto, campo, valor):
    with pytest.raises(ValidationError):
        QuartoCreateSchema.model_validate(dados_quarto | {campo: valor})

    with pytest.raises(ValidationError):
        QuartoUpdateSchema.model_validate({campo: valor})


def test_atualizacao_parcial_preserva_campos_omitidos():
    quarto = QuartoUpdateSchema(numero=" 1234567890 ", preco_diaria="99999999.99")

    assert quarto.model_dump(exclude_unset=True) == {
        "numero": "1234567890",
        "preco_diaria": Decimal("99999999.99"),
    }
    assert QuartoUpdateSchema().model_dump(exclude_unset=True) == {}


def test_atualizacao_rejeita_preco_json_que_perderia_precisao():
    with pytest.raises(ValidationError):
        QuartoUpdateSchema.model_validate_json('{"preco_diaria": 99999999.9900000001}')


def test_schema_de_atualizacao_indica_campos_opcionais_sem_nulo():
    schema = QuartoUpdateSchema.model_json_schema()

    assert not schema.get("required")
    assert schema["properties"]["numero"]["type"] == "string"
    assert "default" not in schema["properties"]["numero"]


def test_cadastro_aceita_limites_validos(dados_quarto):
    quarto = QuartoCreateSchema.model_validate(
        dados_quarto
        | {
            "tipo": "x" * 50,
            "preco_diaria": "0.00",
            "max_adultos": 1,
            "max_criancas": 2147483647,
        }
    )

    assert quarto.preco_diaria == Decimal("0.00")
    assert quarto.max_adultos == 1
    assert quarto.max_criancas == 2147483647


def test_resposta_le_atributos_e_serializa_decimal(dados_quarto):
    quarto = SimpleNamespace(id=uuid.uuid4(), max_criancas=0, **dados_quarto)
    resposta = QuartoResponseSchema.model_validate(quarto)

    assert resposta.id == quarto.id
    assert resposta.preco_diaria == Decimal("125.30")
    assert resposta.model_dump(mode="json")["preco_diaria"] == "125.30"
