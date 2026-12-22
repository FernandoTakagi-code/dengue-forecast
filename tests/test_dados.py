"""Dados artificiais apenas nos testes; produção usa a fonte oficial."""

from datetime import UTC, date, datetime

import pandas as pd
import pytest

from previsao_dengue.dominio.semanas import ultima_semana_utilizavel, validar_historico
from previsao_dengue.infraestrutura.fonte_infodengue import selecionar_copia_disponivel


@pytest.fixture
def historico_valido():
    return pd.DataFrame({
        "data_iniSE": ["2024-01-07", "2024-01-14", "2024-01-21"],
        "SE": [202402, 202403, 202404], "casos": [10, 20, 30],
        "municipio_nome": ["Mogi das Cruzes"] * 3, "Localidade_id": [0] * 3,
    })


def test_corte_exige_semana_encerrada_e_quatro_semanas_de_atraso():
    assert ultima_semana_utilizavel(date(2026, 12, 22)) == date(2026, 11, 15)


@pytest.mark.parametrize("valor", [-1, float("nan"), float("inf"), 1.5])
def test_rejeita_contagem_invalida(historico_valido, valor):
    historico_valido["casos"] = historico_valido["casos"].astype(float)
    historico_valido.loc[0, "casos"] = valor
    with pytest.raises(ValueError):
        validar_historico(historico_valido)


def test_nao_inventa_zero_para_semana_ausente(historico_valido):
    with pytest.raises(ValueError, match="lacunas"):
        validar_historico(historico_valido.drop(index=1))


def test_rejeita_semana_duplicada(historico_valido):
    with pytest.raises(ValueError, match="duplicadas"):
        validar_historico(pd.concat([historico_valido, historico_valido.iloc[:1]]))


def test_rejeita_outro_municipio(historico_valido):
    historico_valido.loc[0, "municipio_nome"] = "São Paulo"
    with pytest.raises(ValueError, match="município"):
        validar_historico(historico_valido)


def test_avaliacao_estrita_recusa_passado_sem_copia(tmp_path):
    with pytest.raises(ValueError, match="avaliação estrita indisponível"):
        selecionar_copia_disponivel(tmp_path, datetime(2020, 1, 1, tzinfo=UTC))
