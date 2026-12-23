"""Guarda a primeira emissão da semana e a primeira observação madura disponível."""

import json
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from .coleta import FUSO
from .dados import carregar

DIARIO = Path("relatorios/v2/prospectivo")


def gravar(caminho, conteudo):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("x", encoding="utf8") as arquivo:
        json.dump(conteudo, arquivo, ensure_ascii=False, indent=2, allow_nan=False)


def conferir_resultados(pasta, agora, dados, origem):
    resultados = []
    for arquivo in sorted(pasta.glob("emissao-*.json")):
        registro = json.loads(arquivo.read_text(encoding="utf8"))
        for item in registro["previsoes"]:
            alvo = pd.Timestamp(item["alvo"])
            vencimento = alvo + pd.Timedelta(weeks=5)
            caminho = pasta / f"resultado-{registro['semana']}-{item['horizonte']}.json"
            if (
                not caminho.exists()
                and vencimento.date() <= agora.date()
                and vencimento.date() <= datetime.fromisoformat(origem["coleta"]).date()
                and alvo in dados.index
            ):
                real = int(dados.at[alvo, "casos"])
                gravar(
                    caminho,
                    {
                        **item,
                        "real": real,
                        "coleta_resultado": origem["coleta"],
                        "erro_modelo": abs(item["previsto"] - real),
                        "erro_ingenuo": abs(item["ingenuo"] - real),
                    },
                )
            if caminho.exists():
                resultados.append(json.loads(caminho.read_text(encoding="utf8")))
    if resultados:
        print(
            pd.DataFrame(resultados)
            .groupby("horizonte")[["erro_modelo", "erro_ingenuo"]]
            .agg(["mean", "count"])
        )
    else:
        print("Ainda não há alvos maduros para medir o erro prospectivo.")


def executar():
    from .busca import PASTA
    from .experimento import candidatos, prever

    dados, origem = carregar()
    agora = datetime.now(FUSO)
    semana = pd.Timestamp(agora.date()).to_period("W-SAT").start_time
    coleta = datetime.fromisoformat(origem["coleta"])
    if coleta > agora or coleta.date() < semana.date():
        raise ValueError("Colete e treine com os dados desta semana.")
    caminho = DIARIO / f"emissao-{semana.date()}.json"
    if not caminho.exists():
        fonte, modelos = joblib.load("artifacts/v2/selecionados.joblib")
        grade = json.loads((PASTA / "grade.json").read_text(encoding="utf8"))
        if origem != fonte or origem != grade["origem"]:
            raise ValueError("A coleta mudou. Repita a busca e o treinamento.")
        previsoes = []
        for h, (nome, modelo) in modelos.items():
            x = next(
                x for chave, x, _ in candidatos(dados, h, grade["ajustes"][str(h)]) if chave == nome
            )
            valor = float(prever(nome, modelo, x.loc[[semana]], h)[0])
            previsoes.append(
                {
                    "horizonte": h,
                    "alvo": str((semana + pd.Timedelta(weeks=h)).date()),
                    "modelo": nome,
                    "previsto": valor,
                    "ingenuo": int(dados.at[semana - pd.Timedelta(weeks=5), "casos"]),
                }
            )
        gravar(
            caminho,
            {
                "semana": str(semana.date()),
                "emitida_em": agora.isoformat(),
                "origem": origem,
                "previsoes": previsoes,
            },
        )
    print(caminho)
    conferir_resultados(DIARIO, agora, dados, origem)


if __name__ == "__main__":
    executar()
