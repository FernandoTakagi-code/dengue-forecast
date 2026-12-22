from datetime import UTC, datetime, timedelta

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from previsao_dengue.api.servidor import criar_aplicacao
from previsao_dengue.aplicacao.previsao import PrevisaoIndisponivel, gerar_previsao
from previsao_dengue.dominio.modelo_ingenuo import ModeloIngenuo


@pytest.fixture
def artefato_valido():
    agora = datetime.now(UTC)
    semanas = pd.date_range("2020-01-05", agora.date(), freq="W-SUN")
    return {
        "versao": 1, "criado_em": agora.isoformat(),
        "metadados_fonte": {"coletado_em": (agora - timedelta(hours=1)).isoformat()},
        "historico": pd.DataFrame({"semana": semanas, "casos": [12] * len(semanas)}),
        "modelos": {
            horizonte: {"nome": "ingenuo", "modelo": ModeloIngenuo()} for horizonte in (2, 3, 4)
        },
        "relatorio": {"natureza": "Dados artificiais exclusivos deste teste"},
    }


@pytest.fixture
def cliente(tmp_path, artefato_valido):
    caminho = tmp_path / "modelo.joblib"
    joblib.dump(artefato_valido, caminho)
    with TestClient(criar_aplicacao(caminho)) as cliente:
        yield cliente


def test_previsao_retorna_tres_horizontes_futuros_e_metadados(cliente):
    resposta = cliente.post("/predict", json={})
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["modo"] == "referencia"
    assert dados["disponibilidade_historica_comprovada"] is False
    assert [item["horizonte_semanas"] for item in dados["previsoes"]] == [2, 3, 4]
    for previsao in dados["previsoes"]:
        assert previsao["casos_previstos"] == 12
        assert previsao["semana_inicio"] > dados["semana_emissao"]
        assert previsao["modelo"] == "ingenuo"


def test_modo_exploratorio_e_subconjunto_de_horizontes(cliente):
    resposta = cliente.post("/predict", json={"modo": "exploratorio", "horizontes": [4]})
    assert resposta.status_code == 200
    assert resposta.json()["modo"] == "exploratorio"
    assert len(resposta.json()["previsoes"]) == 1


@pytest.mark.parametrize("entrada", [
    {"codigo_ibge": 3550308}, {"horizontes": [1]}, {"horizontes": [5]},
    {"horizontes": []}, {"horizontes": [2, 2]}, {"horizontes": ["2"]},
    {"horizontes": [2.0]}, {"horizontes": [True]}, {"modo": "producao"},
    {"data_referencia": "2099-01-01"},
])
def test_entrada_invalida_recebe_422_em_portugues(cliente, entrada):
    resposta = cliente.post("/predict", json=entrada)
    assert resposta.status_code == 422
    assert "Entrada inválida" in resposta.json()["erro"]


def test_ausencia_de_modelo_nao_derruba_processo(tmp_path):
    with TestClient(criar_aplicacao(tmp_path / "ausente.joblib")) as cliente:
        assert cliente.get("/health").status_code == 200
        assert cliente.get("/ready").status_code == 503
        resposta = cliente.post("/predict", json={})
        assert resposta.status_code == 503
        assert resposta.headers["Retry-After"] == "60"


def test_artefato_corrompido_retorna_erro_controlado(tmp_path):
    caminho = tmp_path / "invalido.joblib"
    caminho.write_text("conteudo inválido", encoding="utf-8")
    with TestClient(criar_aplicacao(caminho)) as cliente:
        assert cliente.post("/predict", json={}).status_code == 503


def test_coleta_antiga_nao_produz_previsao(artefato_valido):
    coleta = datetime.now(UTC) - timedelta(days=15)
    artefato_valido["metadados_fonte"]["coletado_em"] = coleta.isoformat()
    with pytest.raises(PrevisaoIndisponivel, match="mais de 14 dias"):
        gerar_previsao(artefato_valido, [2], "referencia")


def test_historico_atrasado_nao_repete_semana_errada(artefato_valido):
    artefato_valido["historico"] = artefato_valido["historico"].iloc[:-12]
    with pytest.raises(PrevisaoIndisponivel, match="Histórico insuficiente"):
        gerar_previsao(artefato_valido, [2], "referencia")


def test_coleta_futura_nao_e_usada_em_previsao_historica(artefato_valido):
    passado = datetime(2024, 1, 1, tzinfo=UTC)
    with pytest.raises(PrevisaoIndisponivel, match="futuro"):
        gerar_previsao(artefato_valido, [2], "referencia", instante=passado)
