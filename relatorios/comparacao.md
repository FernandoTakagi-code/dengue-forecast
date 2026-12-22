# Comparação de modelos

Exploratório retrospectivo em dados revisados; não valida desempenho em tempo real.

Experimento v2 com Grid Search e XGBoost. O período de teste já foi consultado
no experimento inicial: esta comparação não é uma confirmação final independente.

Seleção feita pela validação, sem escolher novamente depois de ver o teste.

| Semanas | Modelo | MAE validação | MAE teste | Superou ingênuo no teste? | Selecionado? |
|---|---|---:|---:|---|---|
| 2 | ingenuo | 337.89 | 27.34 | Não | Não |
| 2 | ridge | 265.45 | 32.29 | Não | Sim |
| 2 | floresta_aleatoria | 304.95 | 35.88 | Não | Não |
| 2 | svr | 313.77 | 28.09 | Não | Não |
| 2 | xgboost | 310.33 | 19.52 | Sim | Não |
| 3 | ingenuo | 380.88 | 30.00 | Não | Não |
| 3 | ridge | 283.05 | 33.39 | Não | Sim |
| 3 | floresta_aleatoria | 309.67 | 37.07 | Não | Não |
| 3 | svr | 316.91 | 29.11 | Sim | Não |
| 3 | xgboost | 313.03 | 34.89 | Não | Não |
| 4 | ingenuo | 425.78 | 31.35 | Não | Não |
| 4 | ridge | 297.07 | 34.34 | Não | Sim |
| 4 | floresta_aleatoria | 316.63 | 50.45 | Não | Não |
| 4 | svr | 320.89 | 29.38 | Sim | Não |
| 4 | xgboost | 319.63 | 44.13 | Não | Não |

O padrão do serviço continua ingênuo até avaliação prospectiva suficiente.
