import numpy as np
import pandas as pd

from previsao_dengue.aplicacao.preparacao import COLUNAS_ENTRADA, preparar_entradas
from previsao_dengue.dominio.modelo_ingenuo import ModeloIngenuo


def test_alterar_dados_posteriores_ao_corte_nao_altera_entradas():
    semanas = pd.date_range("2020-01-05", periods=200, freq="W-SUN")
    historico = pd.DataFrame({"semana": semanas, "casos": np.arange(200)})
    emissao = pd.DatetimeIndex(["2023-01-08"])
    original = preparar_entradas(historico, emissao)
    corte = original["ultima_semana_entrada"].iloc[0]
    historico.loc[historico["semana"] > corte, "casos"] = 999999
    alterada = preparar_entradas(historico, emissao)
    pd.testing.assert_frame_equal(original, alterada)
    assert corte == pd.Timestamp("2022-12-04")
    assert not original[COLUNAS_ENTRADA].isna().any().any()


def test_ingenuo_repete_ultimo_valor_elegivel():
    entradas = pd.DataFrame({"casos_atraso_0": [12.0, 0.0, 45.0]})
    assert ModeloIngenuo().predict(entradas).tolist() == [12.0, 0.0, 45.0]
