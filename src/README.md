# SpeedPulse

SpeedPulse é um jogo de corrida com robôs e desafios de programação, desenvolvido em Python. Escolha Azul, Vermelho ou Verde, corra contra os outros dois robôs e use respostas corretas para ganhar créditos e adquirir benefícios durante a partida.

## Recursos

- Corridas com eventos aleatórios, obstáculos, turbo, escudo e linha de chegada.
- Perguntas de programação que concedem créditos de benefícios.
- Loja de benefícios com Turbo, Escudo, Foguete, Rebobinar e Pulso Eletromagnético.
- Nick personalizado, semente para partidas reproduzíveis e histórico de resultados.
- Relatórios, estatísticas gerais e exportação de dados em TXT e CSV.
- Moedas permanentes por colocação, independentes dos créditos usados durante a corrida.
- Interface gráfica em Tkinter, ícones PNG e efeitos sonoros/música em MP3.

## Requisitos

- Python 3.10 ou superior.
- Tkinter, incluído nas instalações oficiais de Python para Windows e macOS. Em algumas distribuições Linux, instale o pacote `python3-tk`.
- `pygame-ce` para áudio. O jogo também inicia sem essa dependência, mas sem música e efeitos sonoros.

## Instalação e execução

Na pasta do projeto, crie e ative um ambiente virtual (opcional, mas recomendado) e instale as dependências:

```bash
python -m venv .venv
```

Ative o ambiente virtual e então execute:

```bash
python -m pip install -r requirements.txt
python main.py
```

No Windows, a ativação do ambiente virtual no PowerShell é:

```powershell
.venv\Scripts\Activate.ps1
```

No macOS ou Linux:

```bash
source .venv/bin/activate
```

Para verificar se Tkinter está disponível, execute `python -m tkinter`. Se também houver o pacote `pygame` comum instalado, remova-o antes de instalar `pygame-ce`, pois ambos usam o mesmo nome de importação.

## Como jogar

Escolha um robô e, se desejar, defina um nick e uma semente. Inicie a corrida, responda aos desafios para obter créditos e compre benefícios na loja. Avance as rodadas pelo botão da interface ou com Enter. A corrida termina quando um robô alcança a linha de chegada.

## Testes

Execute a suíte do projeto com:

```bash
python testes/executar_testes.py
```

Os testes de interface precisam de uma sessão gráfica. Em Linux sem monitor, use `xvfb-run -a python testes/executar_testes.py` se o Xvfb estiver instalado. Alguns testes de áudio usam o mixer do pygame e podem utilizar o dispositivo de som fictício (`dummy`).

## Estrutura

- `main.py`: ponto de entrada do jogo.
- `interface.py`, `widgets.py`, `dialogos.py` e `janelas.py`: interface e janelas.
- `corrida.py`, `config.py`, `beneficios.py` e `desafios.py`: regras e estado da corrida.
- `perguntas.py`: banco e validação de perguntas.
- `relatorio.py`, `persistencia.py` e `simulacao.py`: relatórios, estatísticas, salvamento e simulações.
- `assets/beneficios/`: ícones PNG dos benefícios.
- `sons/`: música e efeitos sonoros em MP3.
- `testes/`: testes do motor, interface e áudio.
- `docs/`: documentação, capturas e exemplos do projeto.

## Licença

Nenhum arquivo de licença foi fornecido com o projeto. Consulte os autores antes de reutilizar ou redistribuir o código e os recursos fora dos termos aplicáveis ao seu trabalho.
