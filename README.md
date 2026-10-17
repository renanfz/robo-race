# 👾 RoboRace

Projeto acadêmico de simulação de corrida desenvolvido em Python, com interface
gráfica, regras de corrida, desafios e relatórios.

## Requisitos

- Python 3.14.3 foi usado para criar o ambiente inicial.
- Não há dependências externas nesta etapa.

## Configuração

Na raiz do repositório, crie o ambiente virtual se ele ainda não existir:

```powershell
py -3.14 -m venv .venv
```

Ative-o no PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Se a política do PowerShell impedir a ativação, os comandos podem ser executados
diretamente pelo interpretador do ambiente, sem alterar a política:

```powershell
.\.venv\Scripts\python.exe --version
```

## Execução

Com o ambiente virtual ativo, execute:

```powershell
python main.py
```

Esse comando abre a interface gráfica. Também é possível iniciar o pacote com
`python -m src`.

## Organização

- `main.py`: ponto de entrada da interface.
- `src/`: pacote com configuração, corrida, desafios, benefícios, perguntas,
  relatórios, simulação e interface.
- `testes/test_corrida.py`: testes automatizados das regras e dos relatórios.
- `docs/`: documentação e registros do projeto.
