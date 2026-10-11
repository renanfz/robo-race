# 👾 RoboRace

Projeto acadêmico de simulação de corrida desenvolvido em Python. Nesta etapa,
o repositório contém somente a estrutura inicial: as regras, a interface e os
testes ainda não foram implementados.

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

Por enquanto, `main.py` é apenas um ponto de entrada vazio: o comando deve
terminar sem erro e sem iniciar um jogo.

## Organização

- `main.py`: ponto de entrada planejado.
- `src/`: pacote com os módulos planejados para configuração, corrida, desafios,
  benefícios, relatórios, simulação e interface.
- `dados/perguntas.json`: arquivo inicial vazio para dados de perguntas.
- `docs/`: registros da equipe e das decisões do projeto, a serem preenchidos
  pelos integrantes.
- `testes/test_corrida.py`: espaço reservado para testes; ainda não há testes
  implementados.
