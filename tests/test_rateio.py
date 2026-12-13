from decimal import Decimal

import pytest

from rateio_condominio import (
    Unidade,
    rateio_igualitario,
    rateio_por_consumo,
    rateio_por_fracao_ideal,
)


def test_rateio_agua_por_consumo():
    # Fatura de água rateada pelo consumo em m³ de cada unidade.
    unidades = [
        Unidade("1101", consumo=14),
        Unidade("1102", consumo=56),
        Unidade("Loja 1", consumo=10),
    ]
    resultado = rateio_por_consumo(unidades, total_fatura="2632.80")
    assert resultado.fator == Decimal("32.91")
    valores = {i.unidade: i.valor for i in resultado.itens}
    assert valores["1101"] == Decimal("460.74")
    assert valores["1102"] == Decimal("1842.96")
    assert valores["Loja 1"] == Decimal("329.10")
    assert resultado.confere()


def test_unidade_excluida_sai_do_denominador():
    unidades = [
        Unidade("101", consumo=10),
        Unidade("102", consumo=10),
        Unidade("Loja", consumo=80, excluida=True),  # contrato direto
    ]
    resultado = rateio_por_consumo(unidades, total_fatura="200.00")
    valores = {i.unidade: i.valor for i in resultado.itens}
    assert valores["101"] == Decimal("100.00")
    assert valores["102"] == Decimal("100.00")
    assert valores["Loja"] == Decimal("0.00")
    assert resultado.confere()


def test_valor_minimo_conta_minima():
    # Duas ligações pagam o mínimo; o resto é rateado por consumo.
    unidades = [
        Unidade("Ligacao A", consumo=1),
        Unidade("Ligacao B", consumo=2),
        Unidade("101", consumo=100),
    ]
    resultado = rateio_por_consumo(
        unidades, total_fatura="1030.00", valor_minimo="65.00"
    )
    valores = {i.unidade: i.valor for i in resultado.itens}
    assert valores["Ligacao A"] == Decimal("65.00")
    assert valores["Ligacao B"] == Decimal("65.00")
    assert valores["101"] == Decimal("900.00")
    assert resultado.confere()


def test_fechamento_em_centavos():
    unidades = [Unidade(str(i), consumo=1) for i in range(3)]
    resultado = rateio_por_consumo(unidades, total_fatura="100.00")
    assert resultado.total_rateado == Decimal("100.00")
    assert resultado.confere()


def test_rateio_igualitario():
    unidades = [Unidade("101"), Unidade("102"), Unidade("103")]
    resultado = rateio_igualitario(unidades, total="300.00")
    assert all(i.valor == Decimal("100.00") for i in resultado.itens)
    assert resultado.confere()


def test_rateio_por_fracao_ideal():
    unidades = [
        Unidade("101", fracao_ideal="0.25"),
        Unidade("Cobertura", fracao_ideal="0.75"),
    ]
    resultado = rateio_por_fracao_ideal(unidades, total="1000.00")
    valores = {i.unidade: i.valor for i in resultado.itens}
    assert valores["101"] == Decimal("250.00")
    assert valores["Cobertura"] == Decimal("750.00")
    assert resultado.confere()


def test_consumo_zerado_levanta_erro():
    with pytest.raises(ValueError):
        rateio_por_consumo([Unidade("101", consumo=0)], total_fatura="100.00")
