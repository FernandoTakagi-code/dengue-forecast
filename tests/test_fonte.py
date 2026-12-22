import json
from datetime import UTC, datetime

import httpx
import pytest

from previsao_dengue.infraestrutura import fonte_infodengue

CSV_VALIDO = (
    "data_iniSE,SE,casos,municipio_nome,Localidade_id\n"
    "2024-01-14,202403,20,Mogi das Cruzes,0\n"
    "2024-01-07,202402,10,Mogi das Cruzes,0\n"
)


def preparar_fonte_simulada(monkeypatch, conteudo=CSV_VALIDO, situacao=200):
    cliente_original = httpx.Client

    def responder(requisicao):
        assert requisicao.url.params["geocode"] == "3530607"
        assert requisicao.url.params["disease"] == "dengue"
        assert "X-UID-Key" not in requisicao.headers
        return httpx.Response(situacao, text=conteudo)

    monkeypatch.setattr(fonte_infodengue.httpx, "Client", lambda **opcoes: cliente_original(
        **opcoes, transport=httpx.MockTransport(responder)
    ))


def test_coleta_preserva_original_e_detecta_adulteracao(tmp_path, monkeypatch):
    preparar_fonte_simulada(monkeypatch)
    pasta = fonte_infodengue.coletar_historico(tmp_path)
    dados, metadados = fonte_infodengue.carregar_copia(pasta)
    assert dados["casos"].tolist() == [10, 20]
    assert metadados["registros"] == 2
    assert (pasta / "historico.csv").read_text(encoding="utf-8") == CSV_VALIDO
    with (pasta / "historico.csv").open("a", encoding="utf-8") as arquivo:
        arquivo.write("alteracao")
    with pytest.raises(ValueError, match="alterado"):
        fonte_infodengue.carregar_copia(pasta)


@pytest.mark.parametrize("situacao,conteudo", [(503, "fora do ar"), (200, "campo_novo\n1\n")])
def test_fonte_invalida_nao_grava_copia_incompleta(tmp_path, monkeypatch, situacao, conteudo):
    preparar_fonte_simulada(monkeypatch, conteudo, situacao)
    with pytest.raises((ValueError, httpx.HTTPStatusError)):
        fonte_infodengue.coletar_historico(tmp_path)
    assert not list(tmp_path.glob("raw/*"))


def test_selecao_historica_ignora_revisao_coletada_no_futuro(tmp_path):
    for nome, coleta in [("antiga", "2024-01-01T00:00:00+00:00"),
                         ("nova", "2024-02-01T00:00:00+00:00")]:
        pasta = tmp_path / "raw" / nome
        pasta.mkdir(parents=True)
        (pasta / "metadados.json").write_text(json.dumps({"coletado_em": coleta}), encoding="utf-8")
    escolhida = fonte_infodengue.selecionar_copia_disponivel(
        tmp_path, datetime(2024, 1, 15, tzinfo=UTC)
    )
    assert escolhida.name == "antiga"
