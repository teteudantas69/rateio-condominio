"""Núcleo do cálculo de rateio.

Regras implementadas (prática comum em condomínios brasileiros):

- Rateio por consumo: o valor da fatura é dividido pelo consumo total
  medido (m³ de água/gás, kWh), gerando um fator (R$/unidade de consumo).
  Cada unidade paga consumo × fator.
- Unidades sem medição ou isentas podem ser excluídas do rateio; o
  consumo delas sai do denominador e o valor é redistribuído entre as
  demais (é o que acontece, por exemplo, com lojas que têm contrato
  direto com a concessionária).
- Conta mínima: quando a concessionária cobra um valor mínimo por
  ligação (ex.: Enel tipo I), unidades abaixo do mínimo pagam o mínimo
  e o restante da fatura é rateado entre as demais.
- Fechamento em centavos: a soma dos valores por unidade fecha
  exatamente com o total da fatura. A diferença de arredondamento é
  ajustada na unidade de maior valor.
- Rateio igualitário e por fração ideal, para despesas gerais.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

CENTAVO = Decimal("0.01")


def _d(valor) -> Decimal:
    return Decimal(str(valor))


def _arredonda(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass
class Unidade:
    """Uma unidade do condomínio (apartamento, loja, vaga etc.)."""

    nome: str
    consumo: Decimal = Decimal("0")  # m³, kWh ou outra unidade medida
    fracao_ideal: Decimal = Decimal("0")  # ex.: 0.0125 = 1,25%
    excluida: bool = False  # fora do rateio (contrato direto, isenta...)

    def __post_init__(self):
        self.consumo = _d(self.consumo)
        self.fracao_ideal = _d(self.fracao_ideal)


@dataclass
class ItemRateio:
    unidade: str
    consumo: Decimal
    valor: Decimal
    observacao: str = ""


@dataclass
class ResultadoRateio:
    total_fatura: Decimal
    fator: Decimal | None  # R$ por unidade de consumo, quando aplicável
    itens: list[ItemRateio] = field(default_factory=list)

    @property
    def total_rateado(self) -> Decimal:
        return sum((i.valor for i in self.itens), Decimal("0"))

    def confere(self) -> bool:
        """True se a soma por unidade fecha com o total da fatura."""
        return _arredonda(self.total_rateado) == _arredonda(self.total_fatura)


def _fecha_centavos(itens: list[ItemRateio], total: Decimal) -> None:
    """Ajusta a diferença de arredondamento na unidade de maior valor."""
    if not itens:
        return
    diferenca = _arredonda(total) - _arredonda(
        sum((i.valor for i in itens), Decimal("0"))
    )
    if diferenca != 0:
        maior = max(itens, key=lambda i: i.valor)
        maior.valor = _arredonda(maior.valor + diferenca)


def rateio_por_consumo(
    unidades: list[Unidade],
    total_fatura,
    valor_minimo=None,
) -> ResultadoRateio:
    """Rateia uma fatura de consumo (água, gás, energia) entre unidades.

    Args:
        unidades: unidades com consumo medido no período.
        total_fatura: valor total da fatura da concessionária (R$).
        valor_minimo: valor mínimo por unidade, quando a concessionária
            cobra conta mínima. Unidades cujo valor calculado ficar
            abaixo do mínimo pagam o mínimo; o restante é redistribuído.
    """
    total = _d(total_fatura)
    minimo = _d(valor_minimo) if valor_minimo is not None else None

    participantes = [u for u in unidades if not u.excluida]
    excluidas = [u for u in unidades if u.excluida]
    if not participantes:
        raise ValueError("Nenhuma unidade participando do rateio.")

    # Unidades presas no valor mínimo saem do rateio proporcional.
    fixas: dict[str, Decimal] = {}
    restantes = list(participantes)
    if minimo is not None:
        mudou = True
        while mudou and restantes:
            mudou = False
            consumo_restante = sum((u.consumo for u in restantes), Decimal("0"))
            valor_restante = total - sum(fixas.values(), Decimal("0"))
            if consumo_restante <= 0:
                break
            fator = valor_restante / consumo_restante
            for u in list(restantes):
                if u.consumo * fator < minimo:
                    fixas[u.nome] = minimo
                    restantes.remove(u)
                    mudou = True

    consumo_total = sum((u.consumo for u in restantes), Decimal("0"))
    valor_a_ratear = total - sum(fixas.values(), Decimal("0"))
    if restantes and consumo_total <= 0:
        raise ValueError(
            "Consumo total zerado: não é possível ratear por consumo. "
            "Use rateio_igualitario ou rateio_por_fracao_ideal."
        )
    fator = (valor_a_ratear / consumo_total) if restantes else None

    itens: list[ItemRateio] = []
    for u in participantes:
        if u.nome in fixas:
            itens.append(
                ItemRateio(u.nome, u.consumo, _arredonda(fixas[u.nome]),
                           "valor mínimo")
            )
        else:
            itens.append(
                ItemRateio(u.nome, u.consumo, _arredonda(u.consumo * fator))
            )
    for u in excluidas:
        itens.append(
            ItemRateio(u.nome, u.consumo, Decimal("0.00"), "excluída do rateio")
        )

    _fecha_centavos([i for i in itens if i.observacao != "excluída do rateio"],
                    total)
    return ResultadoRateio(total_fatura=total, fator=fator, itens=itens)


def rateio_igualitario(unidades: list[Unidade], total) -> ResultadoRateio:
    """Divide o total em partes iguais entre as unidades participantes."""
    total = _d(total)
    participantes = [u for u in unidades if not u.excluida]
    if not participantes:
        raise ValueError("Nenhuma unidade participando do rateio.")
    cada = _arredonda(total / len(participantes))
    itens = [ItemRateio(u.nome, u.consumo, cada) for u in participantes]
    itens += [
        ItemRateio(u.nome, u.consumo, Decimal("0.00"), "excluída do rateio")
        for u in unidades if u.excluida
    ]
    _fecha_centavos([i for i in itens if i.observacao != "excluída do rateio"],
                    total)
    return ResultadoRateio(total_fatura=total, fator=None, itens=itens)


def rateio_por_fracao_ideal(unidades: list[Unidade], total) -> ResultadoRateio:
    """Rateia pela fração ideal de cada unidade (convenção do condomínio).

    As frações das unidades participantes são normalizadas, então não
    precisam somar exatamente 1.
    """
    total = _d(total)
    participantes = [u for u in unidades if not u.excluida]
    if not participantes:
        raise ValueError("Nenhuma unidade participando do rateio.")
    soma_fracoes = sum((u.fracao_ideal for u in participantes), Decimal("0"))
    if soma_fracoes <= 0:
        raise ValueError("Soma das frações ideais zerada.")
    itens = [
        ItemRateio(u.nome, u.consumo,
                   _arredonda(total * u.fracao_ideal / soma_fracoes))
        for u in participantes
    ]
    itens += [
        ItemRateio(u.nome, u.consumo, Decimal("0.00"), "excluída do rateio")
        for u in unidades if u.excluida
    ]
    _fecha_centavos([i for i in itens if i.observacao != "excluída do rateio"],
                    total)
    return ResultadoRateio(total_fatura=total, fator=None, itens=itens)
