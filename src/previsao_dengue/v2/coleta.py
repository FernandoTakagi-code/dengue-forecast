"""Coletas datadas em horário de São Paulo."""

import json
from datetime import datetime, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pandas as pd

from previsao_dengue.dominio.semanas import inicio_semana
from previsao_dengue.infraestrutura.fonte_infodengue import ENDERECO_FONTE

FUSO = ZoneInfo("America/Sao_Paulo")
CIDADES = {
    3530607: "Mogi das Cruzes",
    3503901: "Arujá",
    3506607: "Biritiba Mirim",
    3518305: "Guararema",
    3523107: "Itaquaquecetuba",
    3539806: "Poá",
    3545001: "Salesópolis",
    3552502: "Suzano",
}
BASE = Path("data/v2")


def conferir(conteudo, codigo):
    tabela = pd.read_csv(BytesIO(conteudo), dtype={"id": str})
    if (
        tabela.empty
        or not (
            tabela.municipio_nome.str.replace("-", " ").eq(CIDADES[codigo])
            & tabela.Localidade_id.eq(0)
            & tabela.id.str.startswith(str(codigo))
        ).all()
    ):
        raise ValueError(f"Município inválido para {codigo}")
    tabela.index = pd.to_datetime(tabela.data_iniSE)
    tabela = tabela.sort_index()
    if (
        not tabela.index.equals(pd.date_range(tabela.index.min(), tabela.index.max(), freq="W-SUN"))
        or tabela.index.min().weekday() != 6
    ):
        raise ValueError("Série semanal irregular")
    if not ((tabela.casos >= 0) & (tabela.casos % 1 == 0) & (tabela["pop"] > 0)).all():
        raise ValueError("Casos ou população inválidos")
    return tabela


def coletar():
    agora = datetime.now(FUSO)
    pasta = BASE / agora.strftime("%Y%m%d-%H%M%S%f")
    pasta.mkdir(parents=True)
    fontes = {}
    with httpx.Client(timeout=60, follow_redirects=True) as cliente:

        def baixar(nome, url, **parametros):
            resposta = cliente.get(url, params=parametros)
            resposta.raise_for_status()
            (pasta / nome).write_bytes(resposta.content)
            fontes[nome] = {
                "url": str(resposta.url),
                "sha256": sha256(resposta.content).hexdigest(),
            }
            return resposta.content

        for codigo, cidade in CIDADES.items():
            dados = conferir(
                baixar(
                    f"{codigo}.csv",
                    ENDERECO_FONTE,
                    geocode=codigo,
                    disease="dengue",
                    format="csv",
                    ew_start=1,
                    ew_end=53,
                    ey_start=2010,
                    ey_end=agora.year,
                ),
                codigo,
            )
            print(cidade, len(dados), dados.index.max(), flush=True)
        fim = inicio_semana(agora.date()) - timedelta(days=8)
        baixar(
            "chuva.json",
            "https://archive-api.open-meteo.com/v1/archive",
            latitude=-23.52,
            longitude=-46.19,
            start_date="2010-01-03",
            end_date=str(fim),
            daily="precipitation_sum",
            timezone="America/Sao_Paulo",
        )
    (pasta / "origem.json").write_text(
        json.dumps(
            {"coleta": datetime.now(FUSO).isoformat(), "fontes": fontes},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    coletar()
