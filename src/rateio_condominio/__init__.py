"""Rateio de despesas de condomínio: água, gás, energia e rateio geral.

Ferramenta aberta para administradoras e síndicos no Brasil calcularem
o rateio de contas de consumo entre unidades, com conferência de centavos.
"""

from .core import (
    Unidade,
    ResultadoRateio,
    rateio_por_consumo,
    rateio_igualitario,
    rateio_por_fracao_ideal,
)

__all__ = [
    "Unidade",
    "ResultadoRateio",
    "rateio_por_consumo",
    "rateio_igualitario",
    "rateio_por_fracao_ideal",
]

__version__ = "0.1.0"
