"""Linha de comando: rateia uma fatura a partir de um CSV de leituras.

Uso:
    rateio-condominio leituras.csv --total 22482.52
    rateio-condominio leituras.csv --total 130.00 --minimo 65.00
    rateio-condominio leituras.csv --total 5000 --modo fracao

CSV de entrada (colunas: unidade, consumo, fracao_ideal, excluida).
Só `unidade` e `consumo` são obrigatórias no modo consumo.
"""

from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal

from .core import (
    Unidade,
    rateio_igualitario,
    rateio_por_consumo,
    rateio_por_fracao_ideal,
)


def _numero(texto: str) -> Decimal:
    """Aceita 1234.56 e 1.234,56."""
    texto = (texto or "0").strip().replace("R$", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return Decimal(texto or "0")


def ler_unidades(caminho: str) -> list[Unidade]:
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        primeira = f.readline()
        f.seek(0)
        linhas = list(
            csv.DictReader(f, delimiter=";" if ";" in primeira else ",")
        )
    unidades = []
    for linha in linhas:
        nome = (linha.get("unidade") or "").strip()
        if not nome:
            continue
        unidades.append(
            Unidade(
                nome=nome,
                consumo=_numero(linha.get("consumo", "0")),
                fracao_ideal=_numero(linha.get("fracao_ideal", "0")),
                excluida=(linha.get("excluida") or "").strip().lower()
                in {"sim", "s", "true", "1", "x"},
            )
        )
    return unidades


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="rateio-condominio",
        description="Rateio de água, gás, energia e despesas de condomínio.",
    )
    parser.add_argument("csv", help="CSV com as leituras por unidade")
    parser.add_argument("--total", required=True, help="Valor total da fatura (R$)")
    parser.add_argument(
        "--modo",
        choices=["consumo", "igualitario", "fracao"],
        default="consumo",
        help="Critério de rateio (padrão: consumo)",
    )
    parser.add_argument(
        "--minimo",
        help="Valor mínimo por unidade (conta mínima da concessionária)",
    )
    parser.add_argument("--saida", help="Grava o resultado neste CSV")
    args = parser.parse_args(argv)

    unidades = ler_unidades(args.csv)
    total = _numero(args.total)
    if args.modo == "consumo":
        resultado = rateio_por_consumo(
            unidades, total, valor_minimo=_numero(args.minimo) if args.minimo else None
        )
    elif args.modo == "igualitario":
        resultado = rateio_igualitario(unidades, total)
    else:
        resultado = rateio_por_fracao_ideal(unidades, total)

    if resultado.fator is not None:
        print(f"Fator: R$ {resultado.fator:.4f} por unidade de consumo")
    for item in resultado.itens:
        obs = f"  ({item.observacao})" if item.observacao else ""
        print(f"{item.unidade:>12}  consumo {item.consumo:>10}  R$ {item.valor:>10}{obs}")
    print(f"{'TOTAL':>12}  {'':>18}  R$ {resultado.total_rateado:>10}")
    print("Confere com a fatura." if resultado.confere() else "NÃO confere!")

    if args.saida:
        with open(args.saida, "w", newline="", encoding="utf-8") as f:
            escritor = csv.writer(f)
            escritor.writerow(["unidade", "consumo", "valor", "observacao"])
            for item in resultado.itens:
                escritor.writerow(
                    [item.unidade, item.consumo, item.valor, item.observacao]
                )
    return 0 if resultado.confere() else 1


if __name__ == "__main__":
    sys.exit(main())
