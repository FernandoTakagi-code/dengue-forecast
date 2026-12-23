# Dengue Forecast · Mogi das Cruzes

## V2 em avaliação

**[Abra o guia da V2 no VS Code](docs/v2.md)** para executar as quatro tarefas, conferir os 27 candidatos e acompanhar a primeira emissão prospectiva. O Ridge da V2 teve erro menor que o ingênuo em dois dos três horizontes no agregado de 2025–2026. Perdeu nos três em 2026 isoladamente. A API continua com o padrão da [V1 preservada](https://github.com/FernandoTakagi-code/dengue-forecast/tree/v1.0.0).

As seções seguintes descrevem a V1. Para trabalhar na V2, mantenha os extras de pesquisa e redes instalados com `uv sync --locked --extra dev --extra pesquisa --extra redes`.

## Serviço V1

[![Testes e qualidade](https://github.com/FernandoTakagi-code/dengue-forecast/actions/workflows/verificacoes.yml/badge.svg)](https://github.com/FernandoTakagi-code/dengue-forecast/actions/workflows/verificacoes.yml)

Serviço de previsão de **casos notificados de dengue** para Mogi das Cruzes,
IBGE **3530607**, nos horizontes de **2, 3 e 4 semanas**. Dados oficiais do
InfoDengue, modelos em Python, FastAPI e integração com a API Node existente.

O projeto usa arquivos `.py`, com código próprio e documentação em português,
para executar no VS Code. Identificadores de bibliotecas e campos oficiais
preservam seus contratos. Não há notebook nem painel visual nesta etapa.

## Resultado principal

**Os modelos selecionados pela validação não superaram o ingênuo no período de
teste.** Por isso, repetir a última contagem elegível é o padrão do serviço.
Os modelos treinados estão disponíveis no modo identificado como exploratório.

| Horizonte | Selecionado com Grid Search | MAE selecionado | MAE ingênuo |
|---|---|---:|---:|
| 2 semanas | Ridge | 32,29 | 27,34 |
| 3 semanas | Ridge | 33,39 | 30,00 |
| 4 semanas | Ridge | 34,34 | 31,35 |

MAE é a média do tamanho do erro, em casos: menor é melhor. Alguns outros
candidatos tiveram erros menores em determinados horizontes, mas não foram
escolhidos pela validação. Selecioná-los depois de ver o teste comprometeria
a independência da avaliação.

Os [resultados completos](relatorios/comparacao.md) incluem todos os candidatos.
O [JSON de auditoria](relatorios/comparacao.json) registra parâmetros, janelas,
métricas por ano e em semanas altas. As previsões individuais estão em
`relatorios/previsoes_teste.csv`. O experimento inicial com parâmetros fixos
foi preservado em `relatorios/experimento_inicial/`.

## Dados reais e limitações

Fonte: [API pública do InfoDengue](https://info.dengue.mat.br/services/api), sem
chave. A coleta de 22/12/2026 contém **885 semanas**, de 03/01/2010 a 13/12/2026.
O alvo é `casos`, notificações por semana de início dos sintomas; não são
necessariamente casos confirmados. Não usamos `casos_est` como alvo.

Contagens inválidas, duplicatas, municípios diferentes e lacunas semanais são
recusados. Cada coleta preserva CSV original, URL, instante UTC e integridade
SHA-256. O [relatório de exploração](relatorios/exploracao.json) publica cobertura,
campos reais, nulos, pico e totais anuais. Dados brutos ficam fora do Git.

Por padrão, usamos apenas semanas encerradas há pelo menos quatro semanas.
Na emissão da semana iniciada em 20/12/2026, as entradas vão até 15/11/2026.
Os horizontes são relativos à **semana da emissão**, e não à última contagem.

**A fonte revisa o passado.** Sem versões históricas, não podemos provar quais
valores estavam disponíveis na época. Esta avaliação é retrospectiva e
exploratória; excluir semanas recentes não resolve as revisões antigas.
A seleção de cópias por instante recusa revisões coletadas depois da emissão.

O teste de 2025–2026 já havia sido consultado antes da ampliação com Grid Search
e XGBoost. O relatório marca `teste_final_intocado=false`: a nova comparação
não é uma confirmação final independente. O próximo passo científico é acumular
previsões prospectivas e avaliar resultados ainda não vistos.

## Executar no VS Code

Pré-requisitos: Git e [uv](https://docs.astral.sh/uv/getting-started/installation/)
ou Python 3.12. O uv pode gerenciar o Python e fixa as dependências com `uv.lock`.
No terminal, dentro deste repositório:

```powershell
uv sync --locked --extra dev
.venv/Scripts/python -m previsao_dengue atualizar
.venv/Scripts/python -m uvicorn previsao_dengue.api.servidor:aplicacao --reload --port 8000
```

Em Linux/macOS, use `.venv/bin/python`. Sem uv, crie um ambiente com
`python -m venv .venv` e instale com `.venv/Scripts/python -m pip install -e '.[dev]'`;
essa alternativa respeita os intervalos do pacote, mas não aplica o lock exato.

No VS Code, selecione o interpretador `.venv/Scripts/python.exe` para análise do
código. **Terminal → Executar Tarefa** oferece coleta, treinamento, testes e API.
As tarefas usam o Python local do projeto; nenhuma skill extra é necessária.

### Executar cada etapa separadamente

```powershell
.venv/Scripts/python -m previsao_dengue coletar
$copia = (Get-ChildItem data/raw -Directory | Sort-Object Name | Select-Object -Last 1).FullName
.venv/Scripts/python -m previsao_dengue referencia --copia $copia
.venv/Scripts/python scripts/treinar_modelos.py
.venv/Scripts/python -m pytest -q -W error::DeprecationWarning
.venv/Scripts/ruff check src tests scripts
```

`atualizar` reúne coleta, exploração, referência e treinamento. O treinamento
salva `artifacts/previsao.joblib`, contendo a seleção por horizonte, histórico,
metadados e relatório. O binário não vai ao Git; é gerado localmente.

## Modelagem e avaliação

- **Ingênuo:** repete a última contagem elegível, referência mínima.
- **Ridge:** regressão linear regularizada com normalização.
- **Random Forest:** combinação de árvores para regressão.
- **SVR RBF:** versão da SVM para prever números.
- **XGBoost:** árvores construídas sucessivamente para corrigir erros.

Grid Search testa todas as combinações de uma grade definida no código.
Usa apenas desenvolvimento anterior a 2023, com três divisões temporais e
intervalo de expurgo para os alvos maturarem. Os parâmetros ajustados seguem
para quatro janelas de validação em 2023–2024; o menor MAE agregado seleciona
um modelo por horizonte. O período de teste começa em 05/01/2025.

Normalização é ajustada dentro do treino, em um `Pipeline`. Não embaralhamos
semanas e não usamos clima futuro. Após congelar métricas, reajustamos os
selecionados com alvos maturados para gerar o artefato operacional, sem
recalcular o teste com esse novo ajuste. Veja o [protocolo](docs/avaliacao.md).

## API

Documentação interativa: `http://localhost:8000/docs`.

| Rota | Finalidade |
|---|---|
| `GET /health` | Verificar se o processo está ativo |
| `GET /ready` | Verificar modelo, atualização e cobertura |
| `POST /predict` | Prever as próximas semanas |
| `GET /modelos` | Consultar métricas e limitações |

```powershell
$pedido = @{ codigo_ibge = 3530607; horizontes = @(2,3,4); modo = 'referencia' } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/predict -Method Post -ContentType application/json -Body $pedido
```

`referencia` é o padrão; `exploratorio` usa os modelos selecionados. A resposta
informa emissão, coleta, última semana de entrada, semanas previstas e versão do
artefato. São estimativas pontuais, sem intervalos de confiança não calculados.
Entrada inválida retorna 422. Artefato ausente, cobertura insuficiente ou coleta
com mais de 14 dias retornam 503. Nenhuma previsão fictícia é devolvida.

`CAMINHO_MODELO` configura o artefato local; caminhos não são recebidos via HTTP.
Carregue somente artefatos produzidos por código confiável: joblib pode executar
código durante a leitura de arquivos maliciosos.

## Arquitetura

```text
src/previsao_dengue/
├── dominio/          regras de semanas e referência ingênua
├── aplicacao/        preparação, Grid Search, treinamento e previsão
├── infraestrutura/  fonte oficial e carregamento do artefato
└── api/              contrato e rotas FastAPI
scripts/              entradas para treino e hospedagem
tests/                verificações sem internet nem banco
relatorios/           evidências dos experimentos reais
docs/                 decisões, metodologia e operação
.vscode/              tarefas e configuração do editor
```

Arquitetura em camadas: regras temporais independentes do HTTP, aplicação
organizando os casos de uso e adaptadores para a fonte e os arquivos.
A [API Node](https://github.com/FernandoTakagi-code/dengue-alert-api/tree/feat/integracao-previsao-dengue)
continua com banco, histórico e alertas. Sua integração usa tempo limite,
validação da resposta e erro 503 controlado. A branch não foi mesclada na `main`.

## Testes, publicação e continuidade

Há 34 testes Python e 10 na integração Node. Os testes cobrem dados inválidos,
integridade, limite temporal, contratos HTTP, dados antigos e indisponibilidade.
O GitHub Actions executa as verificações e constrói a imagem Docker. A chamada
Node → FastAPI com o artefato real também foi verificada localmente.

```powershell
docker compose up --build -d
```

O Compose coleta e treina na inicialização e preserva dados e modelo em volumes.
Isso depende de Docker instalado. Consulte o [guia de publicação](docs/publicacao.md)
para atualização periódica, prontidão e integração. **Não há hospedagem pública
configurada nesta entrega.** O painel visual ficou para uma etapa posterior.

`.env`, chaves, dados brutos, dependências locais e binários de modelo são
ignorados pelo Git. NumPy fica abaixo de 2.4 por compatibilidade com pandas 2.x;
as versões exatas estão em `uv.lock`.

## Leitura complementar

- [Arquitetura e decisões](docs/arquitetura.md)
- [Dados e disponibilidade histórica](docs/dados.md)
- [Protocolo de avaliação](docs/avaliacao.md)
- [Testes](docs/testes.md)
- [Publicação e execução](docs/publicacao.md)
- [Fluxo completo e cinco perguntas de entrevista](docs/entrevista.md)

Este projeto não substitui avaliação epidemiológica. Superioridade em tempo real
e impacto sobre decisões de saúde ainda não foram demonstrados.
