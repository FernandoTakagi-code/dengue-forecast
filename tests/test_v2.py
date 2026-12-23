import numpy as np
import pandas as pd
import pytest

from previsao_dengue.v2.dados import preparar
from previsao_dengue.v2.metricas import medir


@pytest.mark.parametrize("atraso", [2, 4, 6])
@pytest.mark.parametrize("h", [2, 3, 4])
def test_corte_inclui_clima_regiao_e_sazonalidade(atraso, h):
    datas = pd.date_range("2010-01-03", periods=300, freq="W-SUN")
    dados = pd.DataFrame(
        {
            campo: np.arange(300, dtype=float)
            for campo in ["casos", "tempmed", "umidmed", "chuva", "regional", "incidencia"]
        },
        index=datas,
    )
    dados.loc[datas[200], "tempmed"] = np.nan
    emissao = datas[201 + atraso]
    linha = preparar(dados, h, atraso).loc[emissao]
    assert linha.ultimo == 200
    assert linha.sazonal == 201 + atraso + h - 52
    assert linha.tempmed_faltante == 1
    dados.loc[datas[201] :, :] = 99999
    pd.testing.assert_series_equal(linha, preparar(dados, h, atraso).loc[emissao])


def test_metricas_com_zeros_e_vies():
    medidas = medir(np.array([0, 0]), np.array([2, 4]), 0)
    assert medidas["mae"] == medidas["vies"] == 3
    assert medidas["wape"] is medidas["r2"] is medidas["mase"] is None
    assert medir(np.array([10, 20]), np.array([8, 22]), 2)["mase"] == 1


def test_primeira_emissao_preservada_e_resultado_so_apos_maturacao(tmp_path):
    from previsao_dengue.v2.registro import conferir_resultados, gravar

    arquivo = tmp_path / "emissao-2025-01-05.json"
    gravar(
        arquivo,
        {
            "semana": "2025-01-05",
            "previsoes": [{"horizonte": 2, "alvo": "2025-01-19", "previsto": 4, "ingenuo": 9}],
        },
    )
    with pytest.raises(FileExistsError):
        gravar(arquivo, {})
    dados = pd.DataFrame({"casos": [6]}, index=pd.to_datetime(["2025-01-19"]))

    def avaliar(data):
        conferir_resultados(tmp_path, pd.Timestamp(data), dados, {"coleta": data})

    avaliar("2025-02-22")
    assert not list(tmp_path.glob("resultado-*"))
    avaliar("2025-02-23")
    resultado = next(tmp_path.glob("resultado-*"))
    original = resultado.read_bytes()
    dados["casos"] = 90
    avaliar("2025-03-02")
    assert resultado.read_bytes() == original
