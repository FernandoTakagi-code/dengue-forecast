# Como verificar o projeto

```powershell
.venv/Scripts/python -m pytest -q -W error::DeprecationWarning
.venv/Scripts/ruff check src tests scripts
```

No VS Code, selecione o interpretador `.venv/Scripts/python.exe`, abra
**Terminal → Executar Tarefa → Dengue: executar testes**.

- `test_dados.py`: contagens, semanas, município e atraso.
- `test_fonte.py`: contrato real da fonte simulado sem internet, integridade do
  arquivo, falha HTTP e impossibilidade de usar uma revisão futura.
- `test_preparacao.py`: alterar valores posteriores ao corte não altera entradas.
- `test_treinamento.py`: treino e Grid Search respeitam maturação dos alvos.
- `test_api.py`: previsão, validação, erro 503, dados antigos e cobertura insuficiente.

Dados artificiais aparecem somente nos testes. A coleta e os relatórios usam a
fonte oficial. Os testes não enviam e-mail, não acessam banco e não dependem da
disponibilidade do InfoDengue. Uma chamada HTTP local com o artefato real também
foi verificada separadamente, após o treinamento.

O GitHub Actions executa verificações em Linux após cada push e pull request.
Isso é integração contínua: checar automaticamente se uma mudança quebra o
comportamento esperado. A aprovação da execução deve ser conferida no GitHub;
executar localmente não equivale a confirmar a execução remota.
