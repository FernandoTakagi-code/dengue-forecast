"""Ajuste antes da validação externa."""

import json
from pathlib import Path

import pandas as pd

from .dados import carregar, preparar
from .modelos import buscar

PASTA = Path("relatorios/v2")
INICIO = pd.Timestamp("2023-01-01")
TESTE = pd.Timestamp("2025-01-05")


def alvo(dados, x, h):
    return pd.Series(dados.casos.reindex(x.index + pd.Timedelta(weeks=h)).to_numpy(), index=x.index)


def treino(x, h, data):
    return x.loc[x.index + pd.Timedelta(weeks=h + 5) <= data]


def executar():
    dados, origem = carregar()
    PASTA.mkdir(parents=True, exist_ok=True)
    ajustes = {}
    for h in [2, 3, 4]:
        x = treino(preparar(dados, h, 4), h, INICIO)
        ajustes[h] = {}
        for nome, _, resultado in buscar(x, alvo(dados, x, h), h):
            print(h, nome, resultado, flush=True)
            ajustes[h][nome] = resultado
    (PASTA / "grade.json").write_text(
        json.dumps({"origem": origem, "ajustes": ajustes}, indent=2, ensure_ascii=False),
        encoding="utf8",
    )


if __name__ == "__main__":
    executar()
