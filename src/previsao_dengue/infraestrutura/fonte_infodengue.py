"""Coleta pública, sem chave, com cópias imutáveis e proveniência."""

import hashlib
import io
import json
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pandas as pd

from previsao_dengue import CODIGO_IBGE
from previsao_dengue.dominio.semanas import ultima_semana_utilizavel, validar_historico

ENDERECO_FONTE = "https://info.dengue.mat.br/api/alertcity"


def coletar_historico(pasta_dados: Path, ano_inicial: int = 2010) -> Path:
    parametros = {
        "geocode": CODIGO_IBGE, "disease": "dengue", "format": "csv",
        "ew_start": 1, "ew_end": 53, "ey_start": ano_inicial, "ey_end": date.today().year,
    }
    with httpx.Client(timeout=90, follow_redirects=True) as cliente:
        resposta = cliente.get(ENDERECO_FONTE, params=parametros)
        resposta.raise_for_status()
    dados = validar_historico(pd.read_csv(io.BytesIO(resposta.content)))
    coleta = datetime.now(UTC)
    if (dados["semana"].dt.date > coleta.date()).any():
        raise ValueError("A fonte contém semanas futuras.")
    pasta = pasta_dados / "raw" / coleta.strftime("%Y%m%dT%H%M%S%fZ")
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "historico.csv").write_bytes(resposta.content)
    metadados = {
        "codigo_ibge": CODIGO_IBGE, "municipio": "Mogi das Cruzes", "coletado_em": coleta.isoformat(),
        "endereco": str(resposta.url), "sha256": hashlib.sha256(resposta.content).hexdigest(),
        "campos_originais": list(pd.read_csv(io.BytesIO(resposta.content), nrows=0).columns),
        "registros": len(dados), "semana_inicial": str(dados["semana"].iloc[0].date()),
        "semana_final": str(dados["semana"].iloc[-1].date()),
        "disponibilidade_historica": "Não fornecida: valores revisados na data da coleta.",
    }
    (pasta / "metadados.json").write_text(
        json.dumps(metadados, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return pasta


def carregar_copia(pasta: Path) -> tuple[pd.DataFrame, dict]:
    metadados = json.loads((pasta / "metadados.json").read_text(encoding="utf-8"))
    conteudo = (pasta / "historico.csv").read_bytes()
    if hashlib.sha256(conteudo).hexdigest() != metadados["sha256"]:
        raise ValueError("O histórico foi alterado após a coleta.")
    if metadados["codigo_ibge"] != CODIGO_IBGE:
        raise ValueError("Código IBGE diferente do município atendido.")
    return validar_historico(pd.read_csv(io.BytesIO(conteudo))), metadados


def selecionar_copia_disponivel(pasta_dados: Path, instante_previsao: datetime) -> Path:
    """Nunca disponibiliza uma revisão coletada depois da emissão histórica."""
    if instante_previsao.tzinfo is None:
        raise ValueError("Informe o fuso horário do instante da previsão.")
    candidatas = []
    for caminho in (pasta_dados / "raw").glob("*/metadados.json"):
        metadados = json.loads(caminho.read_text(encoding="utf-8"))
        instante = datetime.fromisoformat(metadados["coletado_em"])
        if instante <= instante_previsao:
            candidatas.append((instante, caminho.parent))
    if not candidatas:
        raise ValueError("Não existe cópia coletada até esse instante; avaliação estrita indisponível.")
    return max(candidatas, key=lambda candidata: candidata[0])[1]


def explorar_historico(pasta: Path, pasta_relatorios: Path) -> dict:
    dados, metadados = carregar_copia(pasta)
    referencia = datetime.fromisoformat(metadados["coletado_em"]).date()
    corte = ultima_semana_utilizavel(referencia)
    resumo = {
        **metadados,
        "alvo": "casos: notificações por semana de início dos sintomas; não casos confirmados",
        "atraso_semanas": 4, "ultima_semana_utilizavel": corte.isoformat(),
        "semanas_recentes_excluidas": int((dados["semana"].dt.date > corte).sum()),
        "total_casos": int(dados["casos"].sum()), "maior_contagem_semanal": int(dados["casos"].max()),
        "semana_do_pico": str(dados.loc[dados["casos"].idxmax(), "semana"].date()),
        "casos_ausentes": int(dados["casos"].isna().sum()),
        "nulos_por_campo": dados.drop(columns="semana").isna().sum().astype(int).to_dict(),
        "casos_por_ano": {
            str(ano): int(total) for ano, total in
            dados.groupby(dados["semana"].dt.year)["casos"].sum().items()
        },
        "interpretacao": "Exploração de série revisada; não reconstrói disponibilidade histórica.",
    }
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    (pasta_relatorios / "exploracao.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return resumo
