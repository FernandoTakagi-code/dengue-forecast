"""Seleção temporal em quatro janelas, teste separado e treino final rastreável."""

import json
import os
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error

from previsao_dengue import HORIZONTES
from previsao_dengue.aplicacao.ajuste_modelos import ajustar_modelos
from previsao_dengue.aplicacao.preparacao import COLUNAS_ENTRADA, preparar_exemplos
from previsao_dengue.aplicacao.referencia import INICIO_TESTE
from previsao_dengue.dominio.semanas import ultima_semana_utilizavel
from previsao_dengue.infraestrutura.fonte_infodengue import carregar_copia

JANELAS_VALIDACAO = pd.to_datetime([
    "2023-01-01", "2023-07-02", "2024-01-07", "2024-07-07", "2025-01-05"
])


def separar_treino(exemplos: pd.DataFrame, inicio_avaliacao: pd.Timestamp) -> pd.DataFrame:
    """Expurgo: um alvo só entra quando já teria maturado pelo atraso assumido."""
    return exemplos.loc[
        (exemplos.index < inicio_avaliacao)
        & (exemplos["alvo_disponivel_em"] <= inicio_avaliacao)
    ]


def limitar_previsoes(modelo, exemplos: pd.DataFrame) -> np.ndarray:
    return np.maximum(0.0, modelo.predict(exemplos[COLUNAS_ENTRADA]))


def treinar_e_comparar(pasta_copia: Path, pasta_relatorios: Path, pasta_artefatos: Path) -> dict:
    historico, metadados = carregar_copia(pasta_copia)
    coleta = datetime.fromisoformat(metadados["coletado_em"])
    corte = pd.Timestamp(ultima_semana_utilizavel(coleta.date()))
    fim_teste = corte - pd.Timedelta(weeks=max(HORIZONTES))
    resultados, auditoria, erros_detalhados, ajustes = [], [], [], []
    modelos_finais = {}
    for horizonte in HORIZONTES:
        print(f"Ajustando modelos para {horizonte} semanas...", flush=True)
        exemplos = preparar_exemplos(historico, horizonte)
        teste = exemplos.loc[(exemplos.index >= INICIO_TESTE) & (exemplos.index <= fim_teste)]
        treino_pre_teste = separar_treino(exemplos, INICIO_TESTE)
        if len(teste) < 26 or len(treino_pre_teste) < 104:
            raise ValueError("Histórico insuficiente para os períodos fixados de avaliação.")
        desenvolvimento = separar_treino(exemplos, JANELAS_VALIDACAO[0])
        prototipos, auditoria_ajuste = ajustar_modelos(desenvolvimento, horizonte)
        ajustes.extend(auditoria_ajuste)
        erros_validacao = {nome: [] for nome in prototipos}
        for inicio, fim in pairwise(JANELAS_VALIDACAO):
            treino = separar_treino(exemplos, inicio)
            validacao = exemplos.loc[
                (exemplos.index >= inicio) & (exemplos.index < fim)
                & (exemplos["alvo_disponivel_em"] <= INICIO_TESTE)
            ]
            if treino.empty or validacao.empty:
                raise ValueError("Janela temporal sem exemplos suficientes.")
            auditoria.append({
                "horizonte_semanas": horizonte, "inicio_validacao": str(inicio.date()),
                "fim_validacao": str(validacao.index.max().date()),
                "ultimo_alvo_treino": str(treino["semana_alvo"].max().date()),
                "ultimo_alvo_disponivel_em": str(treino["alvo_disponivel_em"].max().date()),
                "exemplos_treino": len(treino), "exemplos_validacao": len(validacao),
            })
            for nome, prototipo in prototipos.items():
                modelo = clone(prototipo).fit(treino[COLUNAS_ENTRADA], treino["alvo"])
                erros = np.abs(validacao["alvo"].to_numpy() - limitar_previsoes(modelo, validacao))
                erros_validacao[nome].extend(erros.tolist())
        medias_validacao = {nome: float(np.mean(erros)) for nome, erros in erros_validacao.items()}
        escolhido = min(medias_validacao, key=medias_validacao.get)
        resultados_horizonte = []
        for nome, prototipo in prototipos.items():
            modelo = clone(prototipo).fit(
                treino_pre_teste[COLUNAS_ENTRADA], treino_pre_teste["alvo"]
            )
            previsoes = limitar_previsoes(modelo, teste)
            erros = np.abs(teste["alvo"].to_numpy() - previsoes)
            limiar_pico = float(treino_pre_teste["alvo"].quantile(0.9))
            picos = teste["alvo"].to_numpy() >= limiar_pico
            linha = {
                "horizonte_semanas": horizonte, "modelo": nome,
                "mae_validacao": medias_validacao[nome],
                "mae_teste": float(mean_absolute_error(teste["alvo"], previsoes)),
                "semanas_teste": len(teste), "selecionado_na_validacao": nome == escolhido,
                "mae_semanas_altas": float(erros[picos].mean()) if picos.any() else None,
                "limiar_semanas_altas": limiar_pico, "quantidade_semanas_altas": int(picos.sum()),
                "mae_por_ano": {
                    str(ano): float(erros[teste.index.year == ano].mean())
                    for ano in sorted(set(teste.index.year))
                },
            }
            resultados_horizonte.append(linha)
            erros_detalhados.extend({
                "emissao": str(emissao.date()), "semana_alvo": str(semana_alvo.date()),
                "horizonte_semanas": horizonte, "modelo": nome,
                "casos_observados": int(alvo), "casos_previstos": round(float(previsto), 4),
            } for emissao, semana_alvo, alvo, previsto in zip(
                teste.index, teste["semana_alvo"], teste["alvo"], previsoes, strict=True
            ))
        mae_ingenuo = resultados_horizonte[0]["mae_teste"]
        for linha in resultados_horizonte:
            linha["superou_ingenuo_no_teste"] = linha["mae_teste"] < mae_ingenuo
            linha["reducao_mae_percentual"] = (
                100 * (mae_ingenuo - linha["mae_teste"]) / mae_ingenuo if mae_ingenuo else 0.0
            )
        resultados.extend(resultados_horizonte)
        # Reajuste operacional após congelar as métricas. Nunca reavalia no mesmo teste.
        treino_final = exemplos.loc[exemplos["semana_alvo"] <= corte]
        modelos_finais[horizonte] = {
            "nome": escolhido,
            "modelo": clone(prototipos[escolhido]).fit(
                treino_final[COLUNAS_ENTRADA], treino_final["alvo"]
            ),
            "ultimo_alvo_treino": str(treino_final["semana_alvo"].max().date()),
        }
    relatorio = {
        "natureza": "Exploratório retrospectivo em dados revisados; não valida desempenho em tempo real.",
        "experimento": "v2: ajuste temporal e XGBoost após inspeção do experimento inicial",
        "teste_final_intocado": False,
        "motivo": "O período 2025–2026 já foi consultado no experimento inicial preservado.",
        "disponibilidade_historica_comprovada": False,
        "coletado_em": metadados["coletado_em"], "sha256_fonte": metadados["sha256"],
        "inicio_teste": str(INICIO_TESTE.date()), "fim_emissoes_teste": str(fim_teste.date()),
        "atraso_semanas": 4, "semente": 42, "versao_sklearn": sklearn.__version__,
        "criterio_selecao": "Menor MAE agregado nas quatro janelas de validação; teste não seleciona.",
        "padrao_servico": "ingenuo; modelos selecionados disponíveis somente no modo exploratório",
        "resultados": resultados, "janelas": auditoria, "ajuste_parametros": ajustes,
    }
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    (pasta_relatorios / "comparacao.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    pd.DataFrame(erros_detalhados).to_csv(pasta_relatorios / "previsoes_teste.csv", index=False)
    tabela = [
        "# Comparação de modelos", "", relatorio["natureza"], "",
        "Experimento v2 com Grid Search e XGBoost. O período de teste já foi consultado",
        "no experimento inicial: esta comparação não é uma confirmação final independente.", "",
        "Seleção feita pela validação, sem escolher novamente depois de ver o teste.", "",
        "| Semanas | Modelo | MAE validação | MAE teste | Superou ingênuo no teste? | Selecionado? |",
        "|---|---|---:|---:|---|---|",
    ]
    for linha in resultados:
        tabela.append(
            f"| {linha['horizonte_semanas']} | {linha['modelo']} | "
            f"{linha['mae_validacao']:.2f} | {linha['mae_teste']:.2f} | "
            f"{'Sim' if linha['superou_ingenuo_no_teste'] else 'Não'} | "
            f"{'Sim' if linha['selecionado_na_validacao'] else 'Não'} |"
        )
    tabela.extend(["", "O padrão do serviço continua ingênuo até avaliação prospectiva suficiente."])
    (pasta_relatorios / "comparacao.md").write_text("\n".join(tabela) + "\n", encoding="utf-8")
    pasta_artefatos.mkdir(parents=True, exist_ok=True)
    artefato = {
        "versao": 1, "criado_em": datetime.now(UTC).isoformat(),
        "metadados_fonte": metadados, "historico": historico,
        "modelos": modelos_finais, "relatorio": relatorio,
    }
    temporario = pasta_artefatos / "previsao.temporario.joblib"
    joblib.dump(artefato, temporario, compress=3)
    os.replace(temporario, pasta_artefatos / "previsao.joblib")
    return relatorio
