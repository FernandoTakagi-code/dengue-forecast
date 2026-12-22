"""Avaliação exploratória reproduzível da persistência."""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd
from sklearn.metrics import mean_absolute_error

from previsao_dengue import HORIZONTES
from previsao_dengue.aplicacao.preparacao import preparar_exemplos
from previsao_dengue.dominio.modelo_ingenuo import ModeloIngenuo
from previsao_dengue.dominio.semanas import ultima_semana_utilizavel
from previsao_dengue.infraestrutura.fonte_infodengue import carregar_copia

INICIO_TESTE = pd.Timestamp("2025-01-05")


def avaliar_referencia(pasta_copia: Path, pasta_relatorios: Path) -> dict:
    historico, metadados = carregar_copia(pasta_copia)
    data_coleta = datetime.fromisoformat(metadados["coletado_em"]).date()
    corte = pd.Timestamp(ultima_semana_utilizavel(data_coleta))
    fim_comum = corte - pd.Timedelta(weeks=max(HORIZONTES))
    resultado = {
        "natureza": "Exploratório em série revisada; não comprova disponibilidade histórica.",
        "inicio_teste": str(INICIO_TESTE.date()), "fim_emissoes_teste": str(fim_comum.date()),
        "resultados": [],
    }
    for horizonte in HORIZONTES:
        exemplos = preparar_exemplos(historico, horizonte)
        teste = exemplos.loc[(exemplos.index >= INICIO_TESTE) & (exemplos.index <= fim_comum)]
        if teste.empty:
            raise ValueError("Não há período de teste suficiente.")
        previsoes = ModeloIngenuo().predict(teste)
        resultado["resultados"].append({
            "horizonte_semanas": horizonte, "semanas_avaliadas": len(teste),
            "mae_ingenuo": float(mean_absolute_error(teste["alvo"], previsoes)),
        })
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    (pasta_relatorios / "referencia.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return resultado
