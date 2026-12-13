# Rateio de Condomínio

Ferramenta aberta, em Python, para administradoras, síndicos e zeladores
calcularem o **rateio de contas de consumo** (água, gás, energia) e de
despesas gerais entre as unidades de um condomínio, com fechamento exato
em centavos.

Quem trabalha com administração condominial sabe: a fatura da
concessionária vem no nome do condomínio, e o valor precisa ser dividido
entre apartamentos, lojas e vagas seguindo a convenção — por consumo
medido, por fração ideal ou em partes iguais. Fazer isso em planilha
manual gera diferença de centavos, unidade esquecida e retrabalho na
hora de lançar a cobrança. Este projeto resolve essa conta de forma
simples, auditável e gratuita.

## O que ele faz

- **Rateio por consumo**: divide a fatura pelo consumo total medido
  (m³ de água/gás, kWh) e gera o fator em R$ por unidade de consumo.
- **Unidades excluídas**: lojas ou unidades com contrato direto com a
  concessionária saem do denominador e o valor é redistribuído.
- **Conta mínima**: quando a concessionária cobra valor mínimo por
  ligação, quem ficar abaixo paga o mínimo e o restante é rateado
  entre as demais unidades.
- **Rateio igualitário e por fração ideal**, para despesas gerais.
- **Fechamento em centavos**: a soma por unidade fecha exatamente com
  o total da fatura; a diferença de arredondamento é ajustada de forma
  transparente.
- **Entrada e saída em CSV**, pronta para importar no sistema de
  cobrança da administradora.

## Instalação

```bash
pip install .
```

Requer Python 3.10 ou mais novo. Sem dependências externas.

## Uso pela linha de comando

Monte um CSV com as leituras do mês:

```csv
unidade;consumo;excluida
1101;14;
1102;56;
Loja 1;10;
1103;0;sim
```

Rode o rateio informando o total da fatura:

```bash
rateio-condominio exemplos/leituras-agua.csv --total 2632.80
```

Saída:

```
Fator: R$ 32.9100 por unidade de consumo
        1101  consumo         14  R$     460.74
        1102  consumo         56  R$    1842.96
      Loja 1  consumo         10  R$     329.10
        1103  consumo          0  R$       0.00  (excluída do rateio)
       TOTAL                    R$    2632.80
Confere com a fatura.
```

Outros modos:

```bash
# Conta mínima de R$ 65 por ligação
rateio-condominio leituras.csv --total 1030.00 --minimo 65.00

# Despesas gerais em partes iguais
rateio-condominio unidades.csv --total 5000.00 --modo igualitario

# Pela fração ideal da convenção (coluna fracao_ideal no CSV)
rateio-condominio unidades.csv --total 5000.00 --modo fracao

# Gravar o resultado em CSV para importar no sistema de cobrança
rateio-condominio leituras.csv --total 2632.80 --saida rateio.csv
```

Valores aceitam formato brasileiro (`1.234,56`) e internacional
(`1234.56`).

## Uso como biblioteca

```python
from rateio_condominio import Unidade, rateio_por_consumo

unidades = [
    Unidade("1101", consumo=14),
    Unidade("1102", consumo=56),
    Unidade("Loja 1", consumo=10, excluida=True),
]
resultado = rateio_por_consumo(unidades, total_fatura="22482.52")
for item in resultado.itens:
    print(item.unidade, item.valor)
print("Fecha com a fatura?", resultado.confere())
```

## Testes

```bash
pip install pytest
PYTHONPATH=src pytest
```

## Contribuindo

Issues e pull requests são bem-vindos, principalmente de quem trabalha
com administração de condomínios e conhece as particularidades de cada
concessionária e convenção. Ideias no radar:

- Rateio de gás com leitura em m³ e conversão para kg;
- Importação direta das planilhas de leitura das empresas de medição;
- Geração de relatório em PDF para anexar à prestação de contas;
- Modelos de notificação e advertência conforme o regimento interno.

## Licença

MIT — use, copie e adapte livremente, inclusive comercialmente.
