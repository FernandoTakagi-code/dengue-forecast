import pandas as pd

from previsao_dengue.aplicacao.ajuste_modelos import criar_divisoes_temporais
from previsao_dengue.aplicacao.treinamento import separar_treino


def test_treino_expurga_alvos_que_ainda_nao_teriam_maturado():
    exemplos = pd.DataFrame({
        "alvo_disponivel_em": pd.to_datetime(["2023-01-01", "2023-01-08", "2023-01-15"]),
    }, index=pd.to_datetime(["2022-11-06", "2022-11-13", "2022-11-20"]))
    treino = separar_treino(exemplos, pd.Timestamp("2023-01-01"))
    assert len(treino) == 1
    assert treino["alvo_disponivel_em"].max() <= pd.Timestamp("2023-01-01")


def test_busca_de_parametros_respeita_maturacao_em_todas_as_divisoes():
    emissoes = pd.date_range("2010-01-03", periods=500, freq="W-SUN")
    exemplos = pd.DataFrame({"alvo_disponivel_em": emissoes + pd.Timedelta(weeks=9)}, index=emissoes)
    for treino, validacao in criar_divisoes_temporais(exemplos, horizonte=4):
        assert exemplos.iloc[treino]["alvo_disponivel_em"].max() <= exemplos.index[validacao[0]]
