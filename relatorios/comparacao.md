# Comparação de modelos

Exploratório retrospectivo em dados revisados; não valida desempenho em tempo real.

Seleção feita pela validação, sem escolher novamente depois de ver o teste.

| Semanas | Modelo | MAE validação | MAE teste | Superou ingênuo no teste? | Selecionado? |
|---|---|---:|---:|---|---|
| 2 | ingenuo | 337.89 | 27.34 | Não | Não |
| 2 | ridge | 300.64 | 34.65 | Não | Sim |
| 2 | floresta_aleatoria | 307.45 | 36.11 | Não | Não |
| 2 | svr | 331.38 | 21.53 | Sim | Não |
| 3 | ingenuo | 380.88 | 30.00 | Não | Não |
| 3 | ridge | 316.89 | 35.59 | Não | Não |
| 3 | floresta_aleatoria | 311.93 | 37.52 | Não | Sim |
| 3 | svr | 330.27 | 23.80 | Sim | Não |
| 4 | ingenuo | 425.78 | 31.35 | Não | Não |
| 4 | ridge | 342.08 | 35.96 | Não | Não |
| 4 | floresta_aleatoria | 319.33 | 45.55 | Não | Sim |
| 4 | svr | 330.73 | 25.32 | Sim | Não |

O padrão do serviço continua ingênuo até avaliação prospectiva suficiente.
