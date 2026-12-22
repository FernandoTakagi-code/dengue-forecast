# dengue-forecast

Previsões semanais de **casos notificados** de dengue para Mogi das Cruzes
(IBGE **3530607**). Serviço Python/FastAPI independente da API Node.

## Preparação

Python 3.12 e Git. No PowerShell, dentro do repositório:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e '.[dev]'
```

Com [uv](https://docs.astral.sh/uv/), alternativa reproduzível:

```powershell
uv sync --extra dev --locked
```

## Plano e critérios

1. Estrutura e documentação.
2. Coleta do InfoDengue, inspeção dos campos e histórico datado.
3. Referência ingênua: repetir o último valor conhecido.
4. Comparar Ridge, Random Forest, SVR e XGBoost com Grid Search temporal,
   separadamente em 2, 3 e 4 semanas.
5. Salvar modelos e expor `POST /predict`.
6. Testar dados, limites temporais e contrato HTTP.
7. Integração com Node em branch separada, com tempo limite e erro controlado.

MAE é a média do tamanho do erro em casos; menor é melhor. Treino ajusta os
parâmetros; validação escolhe o modelo; teste mede o resultado uma única vez.
Nenhum embaralhamento temporal. Pré-processamento ajustado apenas no treino.

## Atenção à disponibilidade histórica

Uma série baixada hoje contém revisões que podem não existir na data histórica
da previsão. Atrasar as entradas e excluir semanas recentes **não elimina**
essa limitação. Comparações com essa série serão identificadas como
retrospectivas e exploratórias, sem alegar validação histórica em tempo real.
Snapshots (cópias datadas) permitem auditoria e avaliação prospectiva futura.

O serviço não substitui avaliação epidemiológica nem gera alertas médicos.
Não será declarada superioridade ao ingênuo sem evidência por horizonte.

## Coleta e exploração

```powershell
.venv/Scripts/python -m previsao_dengue coletar
.venv/Scripts/python -m pytest -q
```

O comando cria uma cópia datada em `data/raw/` e um relatório publicável em
`relatorios/exploracao.json`. A coleta de 22/12/2026 contém 885 semanas, de
03/01/2010 a 13/12/2026. A regra de atraso utiliza contagens até 15/11/2026.
Esses valores descrevem essa coleta; novas consultas podem conter revisões.

Veja [arquitetura](docs/arquitetura.md) e [metodologia dos dados](docs/dados.md).

## Referência ingênua

```powershell
$copia = (Get-ChildItem data/raw -Directory | Sort-Object Name | Select-Object -Last 1).FullName
.venv/Scripts/python -m previsao_dengue referencia --copia $copia
```

O resultado fica em `relatorios/referencia.json`. Os horizontes são contados a
partir da semana da emissão. A contagem repetida respeita o atraso de quatro
semanas, além do encerramento da semana. As entradas usam contagens defasadas,
médias móveis anteriores ao corte e sazonalidade conhecida pelo calendário.

## Treinamento e comparação

```powershell
.venv/Scripts/python -m previsao_dengue treinar --copia $copia
# Ou, no terminal do VS Code, usar a coleta mais recente:
.venv/Scripts/python scripts/treinar_modelos.py
```

Veja [os resultados reais](relatorios/comparacao.md) e o
[protocolo de avaliação](docs/avaliacao.md). `relatorios/comparacao.json` inclui
auditoria das janelas e métricas por ano; `previsoes_teste.csv` permite conferir
cada erro. `artifacts/previsao.joblib` guarda o modelo selecionado por horizonte,
o histórico da coleta e a versão das bibliotecas. É gerado localmente e não é
enviado ao GitHub.

### Executar no VS Code

Abra esta pasta, selecione o interpretador `.venv/Scripts/python.exe` e use
**Terminal → Executar Tarefa**. As tarefas de coleta, treino com Grid Search,
testes e API estão em `.vscode/tasks.json`. Não há notebook: o experimento
executa os mesmos módulos Python utilizados pelo serviço.

O ajuste dos parâmetros está em `aplicacao/ajuste_modelos.py`; a comparação e
o salvamento estão em `aplicacao/treinamento.py`. Um `Pipeline` mantém a
normalização junto ao modelo, evitando ajustar a escala com a validação.

As versões exatas estão em `uv.lock`. NumPy fica abaixo de 2.4 por compatibilidade
com as operações temporais de pandas 2.x; os testes tratam avisos de descontinuação
como falhas para detectar mudanças de comportamento.

## API de previsão

Após coletar e treinar:

```powershell
.venv/Scripts/python -m uvicorn previsao_dengue.api.servidor:aplicacao --reload --port 8000
```

- `GET /health`: processo ativo, mesmo sem modelo.
- `GET /ready`: verifica artefato, atualização e histórico; 503 se indisponível.
- `POST /predict`: previsão das próximas 2, 3 e 4 semanas.
- `GET /modelos`: relatório completo da avaliação.
- `GET /docs`: documentação interativa do contrato HTTP.

```powershell
$pedido = @{ codigo_ibge = 3530607; horizontes = @(2, 3, 4); modo = 'referencia' } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/predict -Method Post -ContentType application/json -Body $pedido
```

`referencia` é o padrão, pois os modelos selecionados ainda não comprovaram
superioridade. `exploratorio` usa a seleção da validação e identifica essa
limitação na resposta. O serviço informa semana de emissão, semana-alvo, coleta,
última semana de entrada e versão do modelo. Não fornece intervalos de confiança
não calculados. Entrada inválida retorna 422; modelo ausente, dados insuficientes
ou coleta com mais de 14 dias retornam 503, sem previsão fictícia.

`CAMINHO_MODELO` pode definir o artefato local. Nenhum caminho é recebido via HTTP.

## Segurança e Git

Dados brutos, modelos binários, `.env` e dependências locais ficam fora do Git.
Somente agregados municipais públicos; nenhuma chave é necessária para a API
pública do InfoDengue. Use exclusivamente artefatos de modelo produzidos por
este projeto: carregar arquivos joblib de terceiros pode executar código.

Commits pequenos em Conventional Commits (`feat`, `test`, `docs`, `fix`).
Integração Node nunca deve ser mesclada na `main` sem aprovação.
