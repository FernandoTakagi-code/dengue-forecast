"""Alinha indicadores históricos ao último domingo elegível."""

import json
from hashlib import sha256

import numpy as np
import pandas as pd

from .coleta import BASE, CIDADES, conferir


def carregar():
    arquivos = sorted(BASE.glob("*/origem.json"))
    if not arquivos:
        raise ValueError("Execute a coleta V2 primeiro")
    arquivo = arquivos[-1]
    origem = json.loads(arquivo.read_text(encoding="utf8"))

    def ler(nome):
        conteudo = (arquivo.parent / nome).read_bytes()
        if sha256(conteudo).hexdigest() != origem["fontes"][nome]["sha256"]:
            raise ValueError("Cópia alterada")
        return conteudo

    cidades = {c: conferir(ler(f"{c}.csv"), c) for c in CIDADES}
    mogi = cidades.pop(3530607)
    dados = mogi[["casos", "tempmed", "umidmed"]].copy()
    dados["incidencia"] = 100000 * mogi.casos / mogi["pop"]
    dados["regional"] = (
        100000 * sum(t.casos for t in cidades.values()) / sum(t["pop"] for t in cidades.values())
    )
    chuva = json.loads(ler("chuva.json"))
    if chuva["daily_units"]["precipitation_sum"] != "mm":
        raise ValueError("Unidade de precipitação inesperada")
    diario = chuva["daily"]
    serie = pd.Series(diario["precipitation_sum"], index=pd.to_datetime(diario["time"]))
    if not serie.index.is_unique or (serie < 0).any():
        raise ValueError("Precipitação inválida")
    dados["chuva"] = serie.resample("W-SAT").sum(min_count=7).shift(-6, freq="D")
    return dados, origem


def preparar(dados, horizonte, atraso, grupo="regional"):
    casos = dados.casos
    x = pd.DataFrame({"ultimo": casos}, index=casos.index)
    for semanas in (1, 2, 3, 7, 12, 25, 51, 52, 104):
        x[f"anterior_{semanas}"] = casos.shift(semanas)
    for janela in (4, 8, 12):
        x[f"media_{janela}"] = casos.rolling(janela).mean()
    x["crescimento"] = (casos + 1) / (casos.shift(4) + 1) - 1
    x["desvio"] = casos.rolling(4).std()
    x["exponencial"] = casos.ewm(span=6, adjust=False).mean()
    x["incidencia"] = dados.incidencia
    if grupo in ("clima", "regional"):
        for campo in ("tempmed", "umidmed", "chuva"):
            x[campo + "_faltante"] = dados[campo].isna().rolling(4).sum()
            janela = dados[campo].ffill().rolling(4)
            x[campo] = janela.mean() if campo != "chuva" else janela.sum()
    if grupo == "regional":
        x["regional"] = dados.regional
        x["regional_4"] = dados.regional.rolling(4).mean()
    x.index = x.index + pd.Timedelta(weeks=1 + atraso)
    alvo = x.index + pd.Timedelta(weeks=horizonte)
    x["seno"] = np.sin(alvo.dayofyear * 2 * np.pi / 365.2425)
    x["cosseno"] = np.cos(alvo.dayofyear * 2 * np.pi / 365.2425)
    x["sazonal"] = casos.reindex(alvo - pd.Timedelta(weeks=52)).to_numpy()
    x = x.iloc[104:]
    if not np.isfinite(x.to_numpy()).all():
        print(x.isna().sum())
        raise ValueError("Entradas incompletas")
    return x
