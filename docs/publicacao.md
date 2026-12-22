# Executar localmente e publicar o backend

O serviço está no GitHub. Estar no GitHub não significa estar publicado como
uma API na internet. Para uma URL pública, é necessário um provedor de execução,
uma conta autorizada nele e sua configuração de domínio/HTTPS.

## VS Code, sem Docker

```powershell
uv sync --locked --extra dev
.venv/Scripts/python -m previsao_dengue atualizar
.venv/Scripts/python -m uvicorn previsao_dengue.api.servidor:aplicacao --port 8000
```

Abra `http://localhost:8000/docs`. A atualização consulta a fonte, explora,
compara a referência, faz Grid Search e salva o modelo. A previsão HTTP não
treina novamente nem consulta a fonte em cada requisição.

## Docker Compose

Instale Docker com suporte a contêineres Linux e execute:

```powershell
docker compose up --build -d
docker compose logs -f previsao
```

A primeira inicialização coleta os dados oficiais e treina antes de abrir a
porta. `ATUALIZAR_AO_INICIAR=1` controla esse comportamento. A API fica em
`http://localhost:8000/docs`. Volumes nomeados preservam dados e modelos.

Para atualizar sem remover os volumes:

```powershell
docker compose run --rm previsao python -m previsao_dengue atualizar
```

O novo artefato substitui o anterior de forma atômica; a API o recarrega na
próxima requisição. Se a coleta ou o treino falhar antes de salvar, o artefato
anterior permanece. Não execute dois treinamentos simultâneos no mesmo volume.

## Em um provedor que aceite Docker

1. Conecte `FernandoTakagi-code/dengue-forecast` e construa pelo `Dockerfile`.
2. Configure `ATUALIZAR_AO_INICIAR=1` e a porta `PORT` exigida pelo provedor.
3. Garanta saída HTTPS para o InfoDengue, armazenamento persistente em
   `/aplicacao/data` e `/aplicacao/artifacts` e permissão de escrita ao usuário 10001.
4. Configure verificação de prontidão em `/ready` e tempo de inicialização
   suficiente para a coleta e o Grid Search. `/health` verifica apenas o processo.
5. Ative HTTPS. Na API Node, aponte `PREVISAO_SERVICO_URL` para a origem do Python.
6. Agende uma atualização diária ou semanal, sem sobreposição, usando o mesmo
   volume. Supervisione falhas de coleta e disponibilidade. Não deixe dados
   envelhecerem além dos 14 dias aceitos pelo serviço.

Medir memória e tempo de inicialização no provedor antes de dimensionar o plano.
Não há dependência de PostgreSQL neste serviço Python. O Node mantém seus
requisitos atuais de banco, e-mail e Mosqlimate; configure-os no ambiente do
provedor. Nunca coloque esses segredos em código ou em commit.

Sem armazenamento persistente, o serviço pode reconstituir o modelo ao iniciar,
mas perde as cópias datadas: isso prejudica a auditoria e a avaliação prospectiva.
O painel visual está fora desta etapa por escolha do autor.

## Verificação da publicação

- `/health` responde 200.
- `/ready` responde 200 com a data da coleta.
- `/predict` responde com município 3530607, semanas futuras e metadados.
- Desligar o Python produz 503 na rota Node dentro do tempo limite.
- Histórico e alertas existentes continuam com suas verificações próprias.

A imagem é construída e verificada pelo GitHub Actions; o ambiente local desta
implementação não possui Docker. A verificação de imagem sem artefato não
substitui testar a coleta, o treino e o volume persistente na hospedagem escolhida.
