from datetime import date, datetime
from decimal import ROUND_DOWN, Decimal, localcontext

import pytest

from app.services.reserva_service import (
    ServicoAdicional,
    TarifaTemporada,
    TipoTarifa,
    calcular_diarias,
    calcular_hospedes,
    calcular_preco_reserva,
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


@pytest.fixture
def dados_reserva():
    return {
        "checkin": date(2026, 12, 7),
        "checkout": date(2026, 12, 9),
        "preco_diaria": Decimal("120.00"),
        "quantidade_adultos": 1,
        "tarifa_adulto_extra": Decimal("0"),
    }


@pytest.mark.parametrize(
    ("early", "late", "valor_early", "valor_late", "total"),
    [
        (False, False, "0", "0", "240.00"),
        (True, False, "36.00", "0", "276.00"),
        (False, True, "0", "36.00", "276.00"),
        (True, True, "36.00", "36.00", "312.00"),
    ],
)
def test_calcular_preco_reserva_cobra_opcionais_uma_vez_cada(
    dados_reserva, early, late, valor_early, valor_late, total
):
    resultado = calcular_preco_reserva(
        **dados_reserva, early_checkin=early, late_checkout=late
    )

    assert resultado.acrescimo_early_checkin == Decimal(valor_early)
    assert resultado.acrescimo_late_checkout == Decimal(valor_late)
    assert resultado.subtotal_diarias == Decimal("240.00")
    assert resultado.servicos == ()
    assert resultado.subtotal_servicos == Decimal("0")
    assert resultado.desconto == Decimal("0")
    assert isinstance(resultado.total, Decimal)
    assert resultado.total == Decimal(total)


@pytest.mark.parametrize(
    ("tipo", "desconto", "total"),
    [
        (TipoTarifa.REEMBOLSAVEL, "0", "240.00"),
        ("Nao Reembolsavel", "24.00", "216.00"),
    ],
)
def test_calcular_preco_reserva_desconta_apenas_tarifa_nao_reembolsavel(
    dados_reserva, tipo, desconto, total
):
    resultado = calcular_preco_reserva(**dados_reserva, tarifa_tipo=tipo)

    assert resultado.subtotal == Decimal("240.00")
    assert resultado.desconto == Decimal(desconto)
    assert resultado.total == Decimal(total)


def test_calcular_preco_reserva_discrimina_cenario_combinado(dados_reserva):
    dados_reserva.update(quantidade_adultos=2, tarifa_adulto_extra=Decimal("31.25"))
    tarifas = (
        TarifaTemporada(date(2026, 12, dia), date(2026, 12, dia), Decimal(fator))
        for dia, fator in [(9, "9.00"), (8, "0.80"), (7, "1.50")]
    )
    translado = ServicoAdicional("Translado", Decimal("19.99"), 2)
    cafe = ServicoAdicional("Café da manhã", Decimal("15.005"), 1)
    resultado = calcular_preco_reserva(
        **dados_reserva,
        quantidade_adultos_extras=1,
        quantidade_criancas=1,
        quantidade_bebes=3,
        max_adultos=2,
        max_criancas=1,
        tarifas_temporada=tarifas,
        early_checkin=True,
        late_checkout=True,
        servicos_adicionais=iter((translado, cafe)),
        tarifa_tipo=TipoTarifa.NAO_REEMBOLSAVEL,
    )

    assert resultado.quantidade_diarias == 2
    assert resultado.subtotal_diarias == Decimal("276.00")
    assert resultado.subtotal_adultos_extras == Decimal("62.50")
    assert resultado.subtotal_criancas == Decimal("31.25")
    assert resultado.acrescimo_early_checkin == Decimal("54.00")
    assert resultado.acrescimo_late_checkout == Decimal("28.80")
    assert [item.servico for item in resultado.servicos] == [translado, cafe]
    assert [item.subtotal for item in resultado.servicos] == [
        Decimal("39.98"),
        Decimal("15.005"),
    ]
    assert resultado.subtotal_servicos == Decimal("54.985")
    assert resultado.subtotal == Decimal("507.535")
    assert resultado.desconto == Decimal("50.7535")
    assert resultado.total == Decimal("456.78")


def test_calcular_preco_reserva_usa_a_mesma_noite_para_os_dois_opcionais(dados_reserva):
    dados_reserva["checkout"] = date(2026, 12, 8)
    tarifa = TarifaTemporada(date(2026, 12, 7), date(2026, 12, 7), Decimal("1.50"))

    resultado = calcular_preco_reserva(
        **dados_reserva,
        tarifas_temporada=[tarifa],
        early_checkin=True,
        late_checkout=True,
    )

    assert resultado.acrescimo_early_checkin == Decimal("54.00")
    assert resultado.acrescimo_late_checkout == Decimal("54.00")
    assert resultado.total == Decimal("288.00")


@pytest.mark.parametrize(
    ("valor", "total"),
    [
        ("0", "0.00"),
        ("0.0049", "0.00"),
        ("0.005", "0.01"),
        ("0.004999999999999999999999999999999", "0.00"),
        ("99999999.99", "99999999.99"),
        ("99999999.994", "99999999.99"),
    ],
)
def test_calcular_preco_reserva_arredonda_o_total_uma_vez(dados_reserva, valor, total):
    dados_reserva.update(checkout=date(2026, 12, 8), preco_diaria=Decimal(valor))

    with localcontext() as contexto:
        contexto.prec = 4
        contexto.rounding = ROUND_DOWN
        resultado = calcular_preco_reserva(**dados_reserva)
        assert contexto.prec == 4
        assert contexto.rounding == ROUND_DOWN

    assert resultado.subtotal == Decimal(valor)
    assert resultado.total == Decimal(total)
    assert resultado.total.as_tuple().exponent == -2


def test_calcular_preco_reserva_soma_fracoes_de_centavo_antes_de_arredondar(
    dados_reserva,
):
    dados_reserva["preco_diaria"] = Decimal("0.002")
    servico = ServicoAdicional("Serviço", Decimal("0.002"), 1)
    resultado = calcular_preco_reserva(**dados_reserva, servicos_adicionais=[servico])

    assert resultado.subtotal_diarias == Decimal("0.004")
    assert resultado.subtotal == Decimal("0.006")
    assert resultado.total == Decimal("0.01")


@pytest.mark.parametrize("valor", ["99999999.995", "100000000", "1E+999999"])
def test_calcular_preco_reserva_recusa_total_fora_do_numeric(dados_reserva, valor):
    dados_reserva.update(checkout=date(2026, 12, 8), preco_diaria=Decimal(valor))
    with pytest.raises(ValueError, match=r"NUMERIC\(10,2\)"):
        calcular_preco_reserva(**dados_reserva)


def test_calcular_preco_reserva_valida_o_limite_apos_o_desconto(dados_reserva):
    dados_reserva["preco_diaria"] = Decimal("55000000")
    resultado = calcular_preco_reserva(
        **dados_reserva, tarifa_tipo=TipoTarifa.NAO_REEMBOLSAVEL
    )

    assert resultado.subtotal == Decimal("110000000")
    assert resultado.total == Decimal("99000000.00")


@pytest.mark.parametrize("valor", ["1E+1000000", "0.1" + "2" * 64])
def test_calcular_preco_reserva_recusa_aritmetica_fora_da_precisao(
    dados_reserva, valor
):
    dados_reserva["preco_diaria"] = Decimal(valor)
    with pytest.raises(ValueError, match="precisão"):
        calcular_preco_reserva(**dados_reserva)


@pytest.mark.parametrize(
    ("alteracoes", "erro", "mensagem"),
    [
        ({"quantidade_adultos": 0}, ValueError, "pelo menos um adulto"),
        ({"quantidade_adultos": True}, TypeError, "quantidade_adultos"),
        ({"quantidade_adultos": -1}, ValueError, "quantidade_adultos"),
        ({"quantidade_adultos_extras": 2}, ValueError, "quantidade_adultos_extras"),
        ({"quantidade_bebes": -1}, ValueError, "quantidade_bebes"),
        ({"quantidade_criancas": 1, "max_criancas": 0}, ValueError, "max_criancas"),
        ({"max_adultos": 0}, ValueError, "max_adultos"),
        ({"tarifa_adulto_extra": Decimal("NaN")}, ValueError, "finito"),
        ({"preco_diaria": 120.0}, TypeError, "Decimal"),
        ({"checkout": date(2026, 12, 7)}, ValueError, "posterior"),
        ({"checkin": datetime(2026, 12, 7)}, TypeError, "datas"),
        ({"early_checkin": 1}, TypeError, "early_checkin"),
        ({"late_checkout": "false"}, TypeError, "late_checkout"),
        ({"tarifa_tipo": None}, TypeError, "tarifa_tipo"),
        ({"tarifa_tipo": "Promocional"}, ValueError, "tarifa_tipo"),
        ({"tarifas_temporada": [object()]}, TypeError, "TarifaTemporada"),
        ({"tarifas_temporada": None}, TypeError, "tarifas_temporada"),
        ({"tarifas_temporada": ""}, TypeError, "tarifas_temporada"),
        ({"tarifas_temporada": {}}, TypeError, "tarifas_temporada"),
        ({"servicos_adicionais": [{"quantidade": 2}]}, TypeError, "ServicoAdicional"),
        ({"servicos_adicionais": None}, TypeError, "servicos_adicionais"),
        ({"servicos_adicionais": b""}, TypeError, "servicos_adicionais"),
        ({"servicos_adicionais": {}}, TypeError, "servicos_adicionais"),
    ],
)
def test_calcular_preco_reserva_recusa_entrada_invalida(
    dados_reserva, alteracoes, erro, mensagem
):
    dados_reserva.update(alteracoes)
    with pytest.raises(erro, match=mensagem):
        calcular_preco_reserva(**dados_reserva)


def test_calcular_preco_reserva_recusa_sobreposicao_de_temporadas(dados_reserva):
    tarifa = TarifaTemporada(date(2026, 12, 7), date(2026, 12, 7), Decimal("1.50"))

    with pytest.raises(ValueError, match="sobrepostas"):
        calcular_preco_reserva(**dados_reserva, tarifas_temporada=[tarifa, tarifa])


def test_calcular_preco_reserva_aceita_servico_gratuito(dados_reserva):
    servico = ServicoAdicional("Berço", Decimal("0"), 1)
    resultado = calcular_preco_reserva(**dados_reserva, servicos_adicionais=[servico])

    assert resultado.servicos[0].subtotal == Decimal("0")
    assert resultado.total == Decimal("240.00")


@pytest.mark.parametrize(
    ("argumento", "valor", "erro", "mensagem"),
    [
        ("nome", None, TypeError, "nome"),
        ("nome", " ", ValueError, "nome"),
        ("preco_unitario", 2.50, TypeError, "Decimal"),
        ("preco_unitario", Decimal("-0.01"), ValueError, "não negativo"),
        ("preco_unitario", Decimal("NaN"), ValueError, "finito"),
        ("preco_unitario", Decimal("Infinity"), ValueError, "finito"),
        ("quantidade", False, TypeError, "quantidade"),
        ("quantidade", 1.5, TypeError, "quantidade"),
        ("quantidade", 0, ValueError, "quantidade"),
        ("quantidade", -1, ValueError, "quantidade"),
    ],
)
def test_servico_adicional_recusa_entrada_invalida(argumento, valor, erro, mensagem):
    dados = {"nome": "Serviço", "preco_unitario": Decimal("10.00"), "quantidade": 1}
    dados[argumento] = valor
    with pytest.raises(erro, match=mensagem):
        ServicoAdicional(**dados)
