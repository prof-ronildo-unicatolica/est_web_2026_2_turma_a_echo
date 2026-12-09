from datetime import date, datetime
from decimal import Decimal

import pytest

from app.services.reserva_service import (
    TarifaTemporada,
    calcular_diarias,
    calcular_hospedes,
)


@pytest.mark.parametrize(
    ("checkin", "checkout", "preco_diaria", "quantidade", "subtotal"),
    [
        (date(2026, 12, 7), date(2026, 12, 8), Decimal("99.90"), 1, Decimal("99.90")),
        (date(2026, 12, 30), date(2027, 1, 2), Decimal("0.10"), 3, Decimal("0.30")),
        (date(2028, 2, 28), date(2028, 3, 1), Decimal("25.75"), 2, Decimal("51.50")),
        (date(2026, 12, 7), date(2026, 12, 9), Decimal("0.00"), 2, Decimal("0.00")),
    ],
)
def test_calcular_diarias_exclui_checkout_e_mantem_decimal(
    checkin, checkout, preco_diaria, quantidade, subtotal
):
    resultado = calcular_diarias(checkin, checkout, preco_diaria)

    assert resultado.quantidade_diarias == quantidade
    assert isinstance(resultado.subtotal, Decimal)
    assert resultado.subtotal == subtotal


@pytest.mark.parametrize("checkout", [date(2026, 12, 7), date(2026, 12, 6)])
def test_calcular_diarias_recusa_checkout_igual_ou_anterior(checkout):
    with pytest.raises(ValueError, match="posterior"):
        calcular_diarias(date(2026, 12, 7), checkout, Decimal("100.00"))


@pytest.mark.parametrize(
    ("checkin", "checkout"),
    [
        ("2026-02-30", date(2026, 12, 8)),
        (date(2026, 12, 7), None),
        (datetime(2026, 12, 7, 14), date(2026, 12, 8)),
        (date(2026, 12, 7), datetime(2026, 12, 8, 12)),
    ],
)
def test_calcular_diarias_recusa_datas_invalidas(checkin, checkout):
    with pytest.raises(TypeError, match="datas"):
        calcular_diarias(checkin, checkout, Decimal("100.00"))


@pytest.mark.parametrize("preco", ["-0.01", "NaN", "sNaN", "Infinity", "-Infinity"])
def test_calcular_diarias_recusa_preco_negativo_ou_nao_finito(preco):
    with pytest.raises(ValueError, match="finito"):
        calcular_diarias(date(2026, 12, 7), date(2026, 12, 8), Decimal(preco))


@pytest.mark.parametrize("preco", [0.1, "100.00"])
def test_calcular_diarias_recusa_preco_que_nao_seja_decimal(preco):
    with pytest.raises(TypeError, match="Decimal"):
        calcular_diarias(date(2026, 12, 7), date(2026, 12, 8), preco)


def test_calcular_diarias_atravessa_temporadas_e_datas_com_tarifa_padrao():
    tarifas = [
        TarifaTemporada(date(2027, 1, 3), date(2027, 1, 4), Decimal("0.80")),
        TarifaTemporada(date(2026, 12, 28), date(2026, 12, 30), Decimal("1.50")),
        TarifaTemporada(date(2027, 1, 1), date(2027, 1, 1), Decimal("1.25")),
    ]

    resultado = calcular_diarias(
        date(2026, 12, 29),
        date(2027, 1, 4),
        Decimal("99.99"),
        tarifas_temporada=tarifas,
    )

    assert resultado.quantidade_diarias == 6
    assert isinstance(resultado.subtotal, Decimal)
    assert resultado.subtotal == Decimal("704.9295")


@pytest.mark.parametrize(
    ("inicio", "fim", "subtotal"),
    [
        (date(2026, 12, 6), date(2026, 12, 6), Decimal("100.00")),
        (date(2026, 12, 7), date(2026, 12, 7), Decimal("150.00")),
        (date(2026, 12, 8), date(2026, 12, 8), Decimal("100.00")),
    ],
)
def test_calcular_diarias_aplica_temporada_de_um_dia_apenas_na_diaria_cobrada(
    inicio, fim, subtotal
):
    resultado = calcular_diarias(
        date(2026, 12, 7),
        date(2026, 12, 8),
        Decimal("100.00"),
        tarifas_temporada=[TarifaTemporada(inicio, fim, Decimal("1.50"))],
    )

    assert resultado.quantidade_diarias == 1
    assert resultado.subtotal == subtotal


def test_calcular_diarias_aceita_temporadas_em_dias_consecutivos():
    tarifas = [
        TarifaTemporada(date(2026, 12, 6), date(2026, 12, 6), Decimal("1.50")),
        TarifaTemporada(date(2026, 12, 7), date(2026, 12, 7), Decimal("0.80")),
        TarifaTemporada(date(2026, 12, 8), date(2026, 12, 8), Decimal("1.25")),
    ]

    resultado = calcular_diarias(
        date(2026, 12, 7),
        date(2026, 12, 9),
        Decimal("100.00"),
        tarifas_temporada=tarifas,
    )

    assert resultado.subtotal == Decimal("205.00")


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [(9, 11), (8, 8), (7, 9)],
    ids=["limite-inclusivo", "contida", "duplicada"],
)
def test_calcular_diarias_recusa_tarifas_sobrepostas(inicio, fim):
    tarifas = [
        TarifaTemporada(date(2026, 12, inicio), date(2026, 12, fim), Decimal("1.25")),
        TarifaTemporada(date(2026, 12, 7), date(2026, 12, 9), Decimal("1.50")),
    ]

    with pytest.raises(ValueError, match="sobrepostas"):
        calcular_diarias(
            date(2026, 12, 7),
            date(2026, 12, 11),
            Decimal("100.00"),
            tarifas_temporada=tarifas,
        )


def test_calcular_diarias_recusa_calendario_sobreposto_fora_da_estadia():
    tarifa = TarifaTemporada(date(2026, 12, 8), date(2026, 12, 9), Decimal("1.50"))

    with pytest.raises(ValueError, match="sobrepostas"):
        calcular_diarias(
            date(2026, 12, 7),
            date(2026, 12, 8),
            Decimal("100.00"),
            tarifas_temporada=[tarifa, tarifa],
        )


@pytest.mark.parametrize(
    "multiplicador", ["0", "-0.01", "NaN", "sNaN", "Infinity", "-Infinity"]
)
def test_tarifa_temporada_exige_multiplicador_finito_e_positivo(multiplicador):
    with pytest.raises(ValueError, match="multiplicador"):
        TarifaTemporada(date(2026, 12, 7), date(2026, 12, 8), Decimal(multiplicador))


@pytest.mark.parametrize("multiplicador", [1.5, 1, "1.50", True])
def test_tarifa_temporada_exige_multiplicador_decimal(multiplicador):
    with pytest.raises(TypeError, match="Decimal"):
        TarifaTemporada(date(2026, 12, 7), date(2026, 12, 8), multiplicador)


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [
        ("2026-12-07", date(2026, 12, 8)),
        (date(2026, 12, 7), None),
        (datetime(2026, 12, 7, 14), date(2026, 12, 8)),
        (date(2026, 12, 7), datetime(2026, 12, 8, 12)),
    ],
)
def test_tarifa_temporada_exige_datas_sem_horario(inicio, fim):
    with pytest.raises(TypeError, match="datas"):
        TarifaTemporada(inicio, fim, Decimal("1.50"))


def test_tarifa_temporada_recusa_intervalo_invertido():
    with pytest.raises(ValueError, match="data_fim"):
        TarifaTemporada(date(2026, 12, 8), date(2026, 12, 7), Decimal("1.50"))


@pytest.fixture
def dados_hospedes():
    return {
        "quantidade_adultos": 3,
        "quantidade_adultos_extras": 1,
        "quantidade_criancas": 2,
        "quantidade_bebes": 4,
        "tarifa_adulto_extra": Decimal("29.99"),
    }


def test_calcular_hospedes_cobra_adulto_extra_e_meia_tarifa_por_crianca(dados_hospedes):
    resultado = calcular_hospedes(**dados_hospedes, max_adultos=3, max_criancas=2)

    assert resultado.quantidade_adultos == 3
    assert resultado.quantidade_adultos_extras == 1
    assert resultado.quantidade_criancas == 2
    assert resultado.quantidade_bebes == 4
    assert resultado.subtotal_adultos_extras == Decimal("29.99")
    assert resultado.subtotal_criancas == Decimal("29.99")
    assert isinstance(resultado.subtotal, Decimal)
    assert resultado.subtotal == Decimal("59.98")


def test_calcular_hospedes_bebes_sao_gratuitos_e_nao_ocupam_vagas_de_criancas(
    dados_hospedes,
):
    dados_hospedes.update(quantidade_adultos_extras=0, quantidade_criancas=0)

    resultado = calcular_hospedes(**dados_hospedes, max_criancas=0)

    assert resultado.quantidade_bebes == 4
    assert resultado.subtotal == Decimal("0.00")


def test_calcular_hospedes_cobra_crianca_mesmo_sem_adulto_extra(dados_hospedes):
    dados_hospedes.update(quantidade_adultos_extras=0, quantidade_criancas=1)

    resultado = calcular_hospedes(**dados_hospedes)

    assert resultado.subtotal_adultos_extras == Decimal("0.00")
    assert resultado.subtotal_criancas == Decimal("14.995")
    assert resultado.subtotal == Decimal("14.995")


def test_calcular_hospedes_aceita_tarifa_zero(dados_hospedes):
    dados_hospedes["tarifa_adulto_extra"] = Decimal("0.00")

    assert calcular_hospedes(**dados_hospedes).subtotal == Decimal("0.00")


@pytest.mark.parametrize(
    "campo",
    [
        "quantidade_adultos",
        "quantidade_adultos_extras",
        "quantidade_criancas",
        "quantidade_bebes",
        "max_adultos",
        "max_criancas",
    ],
)
@pytest.mark.parametrize(("valor", "erro"), [(-1, ValueError), (True, TypeError)])
def test_calcular_hospedes_recusa_quantidades_e_limites_invalidos(
    dados_hospedes, campo, valor, erro
):
    dados_hospedes[campo] = valor

    with pytest.raises(erro, match=campo):
        calcular_hospedes(**dados_hospedes)


@pytest.mark.parametrize(
    ("campo", "valor"), [("quantidade_criancas", 1.5), ("quantidade_bebes", "2")]
)
def test_calcular_hospedes_recusa_quantidades_nao_inteiras(
    dados_hospedes, campo, valor
):
    dados_hospedes[campo] = valor

    with pytest.raises(TypeError, match=campo):
        calcular_hospedes(**dados_hospedes)


@pytest.mark.parametrize(("limite", "valor"), [("max_adultos", 2), ("max_criancas", 1)])
def test_calcular_hospedes_recusa_capacidade_excedida(dados_hospedes, limite, valor):
    dados_hospedes[limite] = valor

    with pytest.raises(ValueError, match=limite):
        calcular_hospedes(**dados_hospedes)


def test_calcular_hospedes_recusa_mais_adultos_extras_que_adultos(dados_hospedes):
    dados_hospedes["quantidade_adultos_extras"] = 4

    with pytest.raises(ValueError, match="quantidade_adultos_extras"):
        calcular_hospedes(**dados_hospedes)


@pytest.mark.parametrize("preco", ["-0.01", "NaN", "sNaN", "Infinity", "-Infinity"])
def test_calcular_hospedes_recusa_tarifa_negativa_ou_nao_finita(dados_hospedes, preco):
    dados_hospedes["tarifa_adulto_extra"] = Decimal(preco)

    with pytest.raises(ValueError, match="finito"):
        calcular_hospedes(**dados_hospedes)


def test_calcular_hospedes_exige_tarifa_decimal(dados_hospedes):
    dados_hospedes["tarifa_adulto_extra"] = 29.99

    with pytest.raises(TypeError, match="Decimal"):
        calcular_hospedes(**dados_hospedes)
