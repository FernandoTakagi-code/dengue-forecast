"""Comparação com cortes fixos e reajuste para emissão prospectiva."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from statsmodels.tsa.ar_model import AutoReg

from .busca import INICIO, PASTA, TESTE, alvo, treino
from .dados import carregar, preparar
from .metricas import medir
from .modelos import grades, logaritmico
from .redes import RedeTemporal


def candidatos(dados, h, ajustes):
    x = preparar(dados, h, 4)
    yield "ingenuo", x, None
    yield "sazonal", x, None
    yield "sarima", x, None
    for nome, (modelo, _) in grades().items():
        modelo.set_params(**ajustes[nome]["parametros"])
        yield nome, x, modelo
        if nome in ("ridge", "floresta", "svr", "xgboost"):
            yield nome + "_log", x, logaritmico(modelo)
    base = grades()["ridge"][0].set_params(**ajustes["ridge"]["parametros"])
    for anos in (3, 5, 8):
        yield f"janela_{anos}", x, base
    yield "ponderado", x, base
    for grupo in ("local", "clima"):
        yield grupo, preparar(dados, h, 4, grupo), base
    for atraso in (2, 6):
        alternativo = preparar(dados, h, atraso)
        yield f"atraso_{atraso}", alternativo, base
        yield f"ingenuo_{atraso}", alternativo, None
    sequencias = pd.concat([dados.casos.shift(i) for i in reversed(range(12))], axis=1)
    sequencias.index += pd.Timedelta(weeks=5)
    yield "lstm", sequencias.loc[x.index], RedeTemporal()


def ajustar(nome, modelo, x, dados, h, inicio):
    entradas = treino(x, h, inicio)
    if nome.startswith("janela_"):
        entradas = entradas.loc[inicio - pd.DateOffset(years=int(nome[-1])) :]
    if nome == "sarima":
        # SARIMA(1,0,0)(0,1,0)[52] sem constante, por mínimos quadrados condicionais.
        historico = dados.casos.loc[: inicio - pd.Timedelta(weeks=5)]
        return AutoReg(historico.diff(52).dropna().to_numpy(), lags=1, trend="n").fit().params[0]
    if modelo is None:
        return None
    opcoes = {}
    if nome == "ponderado":
        pesos = 0.5 ** ((inicio - entradas.index).days.to_numpy() / 365.25)
        opcoes = {"ridge__sample_weight": pesos, "standardscaler__sample_weight": pesos}
    return clone(modelo).fit(entradas, alvo(dados, entradas, h), **opcoes)


def prever(nome, modelo, x, h):
    if nome.startswith("ingenuo"):
        return x.ultimo.to_numpy()
    if nome == "sazonal":
        return x.sazonal.to_numpy()
    if nome == "sarima":
        valores = x.sazonal + (x.ultimo - x.anterior_52) * modelo ** (h + 5)
    else:
        valores = modelo.predict(x)
    if not np.isfinite(valores).all():
        raise ValueError(f"Previsões inválidas em {nome}")
    return np.maximum(0, np.asarray(valores))


def executar():
    dados, origem = carregar()
    grade = json.loads((PASTA / "grade.json").read_text(encoding="utf8"))
    if grade["origem"] != origem:
        raise ValueError("Repita a busca para a nova coleta")
    emissao = pd.Timestamp(origem["coleta"][:10]).to_period("W-SAT").start_time
    fim = min(emissao - pd.Timedelta(weeks=9), dados.index.max() - pd.Timedelta(weeks=4))
    linhas = []
    artefatos = {}
    for h in (2, 3, 4):
        opcoes = {nome: (x, m) for nome, x, m in candidatos(dados, h, grade["ajustes"][str(h)])}

        def avaliar(inicio, ultimo, fase, opcoes=opcoes, h=h):
            for nome, (x, m) in opcoes.items():
                parte = x.loc[inicio:ultimo]
                if len(parte) != len(pd.date_range(inicio, ultimo, freq="W-SUN")):
                    raise ValueError("Cobertura desigual")
                modelo = ajustar(nome, m, x, dados, h, inicio)
                valores = prever(nome, modelo, parte, h)
                linhas.append(
                    pd.DataFrame(
                        {
                            "emissao": parte.index,
                            "horizonte": h,
                            "fase": fase,
                            "modelo": nome,
                            "real": alvo(dados, parte, h).values,
                            "previsto": valores,
                        }
                    )
                )

        for inicio in pd.date_range(INICIO, periods=4, freq="26W-SUN"):
            avaliar(
                inicio,
                min(inicio + pd.Timedelta(weeks=25), TESTE - pd.Timedelta(weeks=h + 5)),
                "validacao",
            )
        validacao = pd.concat(linhas).query("horizonte == @h and fase == 'validacao'").copy()
        validacao["erro"] = (validacao.real - validacao.previsto).abs()
        # Atrasos alternativos ficam apenas no diagnóstico de sensibilidade.
        elegiveis = validacao[~validacao.modelo.str.startswith(("atraso_", "ingenuo_"))]
        escolhido = elegiveis.groupby("modelo").erro.mean().idxmin()
        print(h, escolhido, flush=True)
        avaliar(TESTE, fim, "teste")
        x, m = opcoes[escolhido]
        artefatos[h] = (escolhido, ajustar(escolhido, m, x, dados, h, emissao))
    tabela = pd.concat(linhas, ignore_index=True)
    resumo = []
    passado = dados.casos.loc[: TESTE - pd.Timedelta(weeks=5)]
    escala = passado.diff().abs().mean()
    limiar = passado.quantile(0.9)
    for (h, nome), parte in tabela.groupby(["horizonte", "modelo"]):
        teste = parte[parte.fase == "teste"]
        for periodo, grupo in [
            ("validacao", parte[parte.fase == "validacao"]),
            ("teste", teste),
            ("altas", teste[teste.real >= limiar]),
            ("demais", teste[teste.real < limiar]),
            *teste.groupby(teste.emissao.dt.year),
        ]:
            if not grupo.empty:
                denominador = (
                    dados.casos.loc[: INICIO - pd.Timedelta(weeks=5)].diff().abs().mean()
                    if periodo == "validacao"
                    else escala
                )
                resumo.append(
                    dict(
                        horizonte=h,
                        modelo=nome,
                        periodo=periodo,
                        selecionado=nome == artefatos[h][0],
                        **medir(grupo.real.values, grupo.previsto.values, denominador),
                    )
                )
    tabela.to_csv(PASTA / "previsoes.csv", index=False, float_format="%.6f")
    pd.DataFrame(resumo).to_csv(PASTA / "metricas.csv", index=False, float_format="%.5f")
    pasta = Path("artifacts/v2")
    pasta.mkdir(exist_ok=True, parents=True)
    joblib.dump((origem, artefatos), pasta / "selecionados.joblib")


if __name__ == "__main__":
    executar()
