import pandas as pd

from previsao_dengue.aplicacao.treinamento import separar_treino


def test_treino_expurga_alvos_que_ainda_nao_teriam_maturado():
    exemplos = pd.DataFrame({
        "alvo_disponivel_em": pd.to_datetime(["2023-01-01", "2023-01-08", "2023-01-15"]),
    }, index=pd.to_datetime(["2022-11-06", "2022-11-13", "2022-11-20"]))
    treino = separar_treino(exemplos, pd.Timestamp("2023-01-01"))
    assert len(treino) == 1
    assert treino["alvo_disponivel_em"].max() <= pd.Timestamp("2023-01-01")
