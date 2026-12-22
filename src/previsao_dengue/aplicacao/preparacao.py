"""Variáveis calculadas exclusivamente a partir de semanas anteriores ao corte."""

import numpy as np
import pandas as pd

from previsao_dengue.dominio.semanas import ultima_semana_utilizavel

DEFASAGENS = (0, 1, 2, 3, 7, 12, 25, 51)
COLUNAS_ENTRADA = (
    [f"casos_atraso_{atraso}" for atraso in DEFASAGENS]
    + ["media_4", "media_8", "media_12", "variacao_4", "sazonalidade_seno", "sazonalidade_cosseno"]
)


def preparar_entradas(
    historico: pd.DataFrame, emissoes: pd.DatetimeIndex, atraso_semanas: int = 4
) -> pd.DataFrame:
    serie = historico.set_index("semana")["casos"].astype(float)
    cortes = pd.DatetimeIndex([
        ultima_semana_utilizavel(emissao.date(), atraso_semanas) for emissao in emissoes
    ]).as_unit("ns")
    entradas = pd.DataFrame(index=emissoes)
    entradas.index.name = "emissao"
    for atraso in DEFASAGENS:
        semanas_consultadas = cortes.to_numpy(dtype="datetime64[ns]") - np.timedelta64(
            atraso * 7, "D"
        )
        entradas[f"casos_atraso_{atraso}"] = serie.reindex(
            semanas_consultadas
        ).to_numpy()
    for janela in (4, 8, 12):
        entradas[f"media_{janela}"] = serie.rolling(janela, min_periods=janela).mean().reindex(
            cortes
        ).to_numpy()
    entradas["variacao_4"] = entradas["casos_atraso_0"] - entradas["casos_atraso_3"]
    fase = 2 * np.pi * emissoes.dayofyear.to_numpy() / 365.2425
    entradas["sazonalidade_seno"] = np.sin(fase)
    entradas["sazonalidade_cosseno"] = np.cos(fase)
    entradas["ultima_semana_entrada"] = cortes
    return entradas


def preparar_exemplos(historico: pd.DataFrame, horizonte: int) -> pd.DataFrame:
    emissoes = pd.date_range(historico["semana"].min(), historico["semana"].max(), freq="W-SUN")
    exemplos = preparar_entradas(historico, emissoes)
    exemplos["semana_alvo"] = exemplos.index + pd.Timedelta(weeks=horizonte)
    exemplos["alvo"] = historico.set_index("semana")["casos"].reindex(
        exemplos["semana_alvo"]
    ).to_numpy()
    exemplos["alvo_disponivel_em"] = exemplos["semana_alvo"] + pd.Timedelta(weeks=5)
    return exemplos.dropna()
