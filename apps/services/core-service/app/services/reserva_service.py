from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from itertools import pairwise


@dataclass(frozen=True)
class TarifaTemporada:
    """Período de vigência inclusivo para o multiplicador da diária."""

    data_inicio: date
    data_fim: date
    multiplicador: Decimal

    def __post_init__(self) -> None:
        _validar_datas(self.data_inicio, self.data_fim, "Início e fim da temporada")
        if self.data_fim < self.data_inicio:
            raise ValueError("A data_fim deve ser igual ou posterior à data_inicio.")
        if not isinstance(self.multiplicador, Decimal):
            raise TypeError("O multiplicador deve ser um Decimal.")
        if not self.multiplicador.is_finite() or self.multiplicador <= 0:
            raise ValueError("O multiplicador deve ser finito e positivo.")


@dataclass(frozen=True)
class CalculoDiarias:
    quantidade_diarias: int
    subtotal: Decimal


@dataclass(frozen=True)
class CalculoHospedes:
    quantidade_adultos: int
    quantidade_adultos_extras: int
    quantidade_criancas: int
    quantidade_bebes: int
    subtotal_adultos_extras: Decimal
    subtotal_criancas: Decimal

    @property
    def subtotal(self) -> Decimal:
        return self.subtotal_adultos_extras + self.subtotal_criancas


def _validar_valor_monetario(valor: Decimal, descricao: str) -> None:
    if not isinstance(valor, Decimal):
        raise TypeError(f"{descricao} deve ser um Decimal.")
    if not valor.is_finite() or valor < 0:
        raise ValueError(f"{descricao} deve ser finito e não negativo.")


def _validar_quantidade(valor: int, campo: str) -> None:
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise TypeError(f"{campo} deve ser um número inteiro.")
    if valor < 0:
        raise ValueError(f"{campo} deve ser não negativo.")


def _validar_datas(inicio: date, fim: date, descricao: str) -> None:
    if any(
        not isinstance(data, date) or isinstance(data, datetime)
        for data in (inicio, fim)
    ):
        raise TypeError(f"{descricao} devem ser datas sem horário.")


def calcular_diarias(
    checkin: date,
    checkout: date,
    preco_diaria: Decimal,
    *,
    tarifas_temporada: Iterable[TarifaTemporada] = (),
) -> CalculoDiarias:
    """Calcula as diárias do check-in até a véspera do checkout.

    Recebe as tarifas aplicáveis ao hotel. O RFO08 não define precedência,
    então intervalos sobrepostos no calendário informado geram ValueError.
    """
    _validar_datas(checkin, checkout, "Check-in e checkout")

    quantidade_diarias = (checkout - checkin).days
    if quantidade_diarias <= 0:
        raise ValueError("O checkout deve ser posterior ao check-in.")

    _validar_valor_monetario(preco_diaria, "O preço da diária")
    tarifas_ordenadas = sorted(tarifas_temporada, key=lambda tarifa: tarifa.data_inicio)
    if not tarifas_ordenadas:
        return CalculoDiarias(quantidade_diarias, quantidade_diarias * preco_diaria)

    for anterior, seguinte in pairwise(tarifas_ordenadas):
        if seguinte.data_inicio <= anterior.data_fim:
            raise ValueError("As tarifas de temporada não podem ser sobrepostas.")

    tarifas = iter(tarifas_ordenadas)
    tarifa = next(tarifas, None)
    subtotal = Decimal("0")
    for dia in range(quantidade_diarias):
        data_diaria = checkin + timedelta(days=dia)
        while tarifa is not None and tarifa.data_fim < data_diaria:
            tarifa = next(tarifas, None)

        if tarifa is not None and tarifa.data_inicio <= data_diaria:
            subtotal += preco_diaria * tarifa.multiplicador
        else:
            subtotal += preco_diaria

    return CalculoDiarias(quantidade_diarias, subtotal)


def calcular_hospedes(
    *,
    quantidade_adultos: int,
    quantidade_adultos_extras: int,
    quantidade_criancas: int,
    quantidade_bebes: int,
    tarifa_adulto_extra: Decimal,
    max_adultos: int | None = None,
    max_criancas: int | None = None,
) -> CalculoHospedes:
    """Calcula os adicionais por hóspede na mesma unidade da tarifa informada.

    Adultos extras são parte do total de adultos. As quantidades de crianças
    (6 a 12 anos) e de bebês (0 a 5 anos) chegam separadas.
    """
    for campo, quantidade in (
        ("quantidade_adultos", quantidade_adultos),
        ("quantidade_adultos_extras", quantidade_adultos_extras),
        ("quantidade_criancas", quantidade_criancas),
        ("quantidade_bebes", quantidade_bebes),
    ):
        _validar_quantidade(quantidade, campo)

    if quantidade_adultos_extras > quantidade_adultos:
        raise ValueError("quantidade_adultos_extras excede quantidade_adultos.")

    for campo, limite, quantidade in (
        ("max_adultos", max_adultos, quantidade_adultos),
        ("max_criancas", max_criancas, quantidade_criancas),
    ):
        if limite is not None:
            _validar_quantidade(limite, campo)
            if quantidade > limite:
                raise ValueError(f"A quantidade de hóspedes excede {campo}.")

    _validar_valor_monetario(tarifa_adulto_extra, "A tarifa de adulto extra")
    return CalculoHospedes(
        quantidade_adultos=quantidade_adultos,
        quantidade_adultos_extras=quantidade_adultos_extras,
        quantidade_criancas=quantidade_criancas,
        quantidade_bebes=quantidade_bebes,
        subtotal_adultos_extras=quantidade_adultos_extras * tarifa_adulto_extra,
        subtotal_criancas=quantidade_criancas * tarifa_adulto_extra * Decimal("0.50"),
    )
