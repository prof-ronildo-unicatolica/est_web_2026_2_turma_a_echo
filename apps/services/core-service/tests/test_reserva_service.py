from datetime import date, datetime
from decimal import Decimal

import pytest

from app.services.reserva_service import calcular_diarias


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
