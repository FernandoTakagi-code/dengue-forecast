"""Entrada simples para executar o experimento no terminal do VS Code."""

import os
from pathlib import Path

from previsao_dengue.aplicacao.treinamento import treinar_e_comparar


def executar() -> None:
    raiz = Path(__file__).resolve().parents[1]
    os.chdir(raiz)
    copias = sorted((raiz / "data" / "raw").glob("*/metadados.json"))
    if not copias:
        raise SystemExit("Colete os dados primeiro: python -m previsao_dengue coletar")
    print("Iniciando Grid Search temporal para Ridge, Random Forest, SVR e XGBoost.", flush=True)
    print("A referência ingênua participa da comparação, sem parâmetros para ajustar.", flush=True)
    resultado = treinar_e_comparar(copias[-1].parent, raiz / "relatorios", raiz / "artifacts")
    for linha in resultado["resultados"]:
        print(f"{linha['horizonte_semanas']} semanas | {linha['modelo']:<20} | "
              f"MAE validação: {linha['mae_validacao']:.2f} | teste: {linha['mae_teste']:.2f}")
    print("Relatórios: relatorios/comparacao.md e relatorios/comparacao.json")
    print("A comparação é exploratória: o histórico contém revisões retrospectivas.")


if __name__ == "__main__":
    executar()
