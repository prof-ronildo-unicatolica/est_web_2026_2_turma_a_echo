from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import (
    ROUND_HALF_UP,
    Context,
    Decimal,
    DecimalException,
    Inexact,
    InvalidOperation,
    Overflow,
    localcontext,
)
from enum import Enum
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


class TipoTarifa(str, Enum):
    REEMBOLSAVEL = "Reembolsavel"
    NAO_REEMBOLSAVEL = "Nao Reembolsavel"


@dataclass(frozen=True)
class ServicoAdicional:
    nome: str
    preco_unitario: Decimal
    quantidade: int

    def __post_init__(self) -> None:
        if not isinstance(self.nome, str):
            raise TypeError("O nome do serviço deve ser texto.")
        if not self.nome.strip():
            raise ValueError("O nome do serviço deve ser preenchido.")
        _validar_valor_monetario(self.preco_unitario, "O preço do serviço")
        _validar_quantidade(self.quantidade, "A quantidade do serviço")
        if self.quantidade == 0:
            raise ValueError("A quantidade do serviço deve ser de pelo menos um.")


@dataclass(frozen=True)
class CalculoServicoAdicional:
    servico: ServicoAdicional
    subtotal: Decimal


@dataclass(frozen=True)
class CalculoPrecoReserva:
    quantidade_diarias: int
    subtotal_diarias: Decimal
    subtotal_adultos_extras: Decimal
    subtotal_criancas: Decimal
    acrescimo_early_checkin: Decimal
    acrescimo_late_checkout: Decimal
    servicos: tuple[CalculoServicoAdicional, ...]
    subtotal_servicos: Decimal
    subtotal: Decimal
    desconto: Decimal
    total: Decimal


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


def calcular_preco_reserva(
    *,
    checkin: date,
    checkout: date,
    preco_diaria: Decimal,
    quantidade_adultos: int,
    tarifa_adulto_extra: Decimal,
    quantidade_adultos_extras: int = 0,
    quantidade_criancas: int = 0,
    quantidade_bebes: int = 0,
    max_adultos: int | None = None,
    max_criancas: int | None = None,
    tarifas_temporada: Iterable[TarifaTemporada] = (),
    early_checkin: bool = False,
    late_checkout: bool = False,
    servicos_adicionais: Iterable[ServicoAdicional] = (),
    tarifa_tipo: TipoTarifa | str = TipoTarifa.REEMBOLSAVEL,
) -> CalculoPrecoReserva:
    """Calcula o demonstrativo da estadia e arredonda somente o total a centavos."""
    _validar_quantidade(quantidade_adultos, "quantidade_adultos")
    if quantidade_adultos == 0:
        raise ValueError("A reserva exige pelo menos um adulto.")
    for campo, selecionado in (
        ("early_checkin", early_checkin),
        ("late_checkout", late_checkout),
    ):
        if not isinstance(selecionado, bool):
            raise TypeError(f"{campo} deve ser booleano.")
    if not isinstance(tarifa_tipo, str):
        raise TypeError("tarifa_tipo deve ser texto ou TipoTarifa.")
    try:
        tipo = TipoTarifa(tarifa_tipo)
    except ValueError:
        raise ValueError(
            "tarifa_tipo deve ser Reembolsavel ou Nao Reembolsavel."
        ) from None

    for campo, itens_informados in (
        ("tarifas_temporada", tarifas_temporada),
        ("servicos_adicionais", servicos_adicionais),
    ):
        if not isinstance(itens_informados, Iterable) or isinstance(
            itens_informados, (str, bytes, bytearray, Mapping)
        ):
            raise TypeError(f"{campo} deve ser um iterável de objetos.")

    tarifas = tuple(tarifas_temporada)
    if any(not isinstance(tarifa, TarifaTemporada) for tarifa in tarifas):
        raise TypeError("tarifas_temporada deve conter objetos TarifaTemporada.")
    servicos = tuple(servicos_adicionais)
    if any(not isinstance(servico, ServicoAdicional) for servico in servicos):
        raise TypeError("servicos_adicionais deve conter objetos ServicoAdicional.")

    zero = Decimal("0")
    taxa_opcional = Decimal("0.30")
    um_dia = timedelta(days=1)
    try:
        with localcontext(
            Context(
                prec=64,
                rounding=ROUND_HALF_UP,
                traps=[Inexact, InvalidOperation, Overflow],
            )
        ) as contexto:
            diarias = calcular_diarias(
                checkin, checkout, preco_diaria, tarifas_temporada=tarifas
            )
            hospedes = calcular_hospedes(
                quantidade_adultos=quantidade_adultos,
                quantidade_adultos_extras=quantidade_adultos_extras,
                quantidade_criancas=quantidade_criancas,
                quantidade_bebes=quantidade_bebes,
                tarifa_adulto_extra=tarifa_adulto_extra,
                max_adultos=max_adultos,
                max_criancas=max_criancas,
            )
            adultos_extras = (
                hospedes.subtotal_adultos_extras * diarias.quantidade_diarias
            )
            criancas = hospedes.subtotal_criancas * diarias.quantidade_diarias

            early = zero
            if early_checkin:
                primeira = calcular_diarias(
                    checkin, checkin + um_dia, preco_diaria, tarifas_temporada=tarifas
                )
                early = primeira.subtotal * taxa_opcional
            late = zero
            if late_checkout:
                ultima = calcular_diarias(
                    checkout - um_dia, checkout, preco_diaria, tarifas_temporada=tarifas
                )
                late = ultima.subtotal * taxa_opcional

            itens = tuple(
                CalculoServicoAdicional(
                    servico, servico.preco_unitario * servico.quantidade
                )
                for servico in servicos
            )
            subtotal_servicos = sum((item.subtotal for item in itens), zero)
            subtotal = (
                diarias.subtotal
                + adultos_extras
                + criancas
                + early
                + late
                + subtotal_servicos
            )
            desconto = (
                subtotal * Decimal("0.10")
                if tipo is TipoTarifa.NAO_REEMBOLSAVEL
                else zero
            )
            total_liquido = subtotal - desconto
            # A partir desse empate, ROUND_HALF_UP ultrapassa 99.999.999,99.
            if total_liquido >= Decimal("99999999.995"):
                raise ValueError(
                    "O total arredondado excede o limite de NUMERIC(10,2)."
                )

            contexto.traps[Inexact] = False
            total = total_liquido.quantize(Decimal("0.01"))
    except DecimalException as erro:
        raise ValueError(
            "Os valores excedem a precisão de cálculo da reserva."
        ) from erro

    return CalculoPrecoReserva(
        quantidade_diarias=diarias.quantidade_diarias,
        subtotal_diarias=diarias.subtotal,
        subtotal_adultos_extras=adultos_extras,
        subtotal_criancas=criancas,
        acrescimo_early_checkin=early,
        acrescimo_late_checkout=late,
        servicos=itens,
        subtotal_servicos=subtotal_servicos,
        subtotal=subtotal,
        desconto=desconto,
        total=total,
    )
