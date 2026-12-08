from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class CalculoDiarias:
    quantidade_diarias: int
    subtotal: Decimal


def calcular_diarias(
    checkin: date, checkout: date, preco_diaria: Decimal
) -> CalculoDiarias:
    """Calcula as diárias e o subtotal da estadia, excluindo o dia do checkout."""
    if any(
        not isinstance(data, date) or isinstance(data, datetime)
        for data in (checkin, checkout)
    ):
        raise TypeError("Check-in e checkout devem ser datas sem horário.")

    quantidade_diarias = (checkout - checkin).days
    if quantidade_diarias <= 0:
        raise ValueError("O checkout deve ser posterior ao check-in.")

    if not isinstance(preco_diaria, Decimal):
        raise TypeError("O preço da diária deve ser um Decimal.")
    if not preco_diaria.is_finite() or preco_diaria < 0:
        raise ValueError("O preço da diária deve ser finito e não negativo.")

    return CalculoDiarias(quantidade_diarias, quantidade_diarias * preco_diaria)
