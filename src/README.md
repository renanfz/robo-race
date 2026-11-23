# SpeedPulse

SpeedPulse é um jogo de corrida com desafios de programação, desenvolvido em **Python**, utilizando **Tkinter** para a interface gráfica. Originalmente chamado RoboRace, o projeto evoluiu para um jogo com personagens personalizados, pistas temáticas, efeitos sonoros, vídeo cinematográfico e sistema de progressão.

Escolha entre **Garpet, Strange e Donks**, personalize o nome do personagem e dispute uma corrida contra dois adversários controlados pelo computador. Responda a desafios de programação para ganhar créditos, compre benefícios e utilize estratégias para alcançar a linha de chegada.

Projeto desenvolvido para a disciplina de **Algoritmos e Programação**, do curso de Análise e Desenvolvimento de Sistemas.

## Recursos

- Corridas com três competidores, eventos aleatórios, obstáculos e linha de chegada com 30 posições.
- Seleção de personagens com imagens personalizadas e possibilidade de definir um nome.
- Interface gráfica em tema escuro, com menus, cartões, ícones e janelas personalizadas.
- Menu inicial com vídeo MP4 da Lamborghini reproduzido como plano de fundo.
- Pistas com diferentes temas visuais, incluindo opções inspiradas em universos de jogos e filmes.
- Perguntas de programação que concedem créditos para utilizar benefícios durante a corrida.
- Loja de benefícios com **Nitro (Turbo), Escudo, Foguete, Rebobinar e Pulso Eletromagnético**.
- Sistema de moedas permanentes por colocação: 30 moedas para o primeiro lugar, 20 para o segundo e 10 para o terceiro.
- Separação entre moedas permanentes e créditos obtidos nas perguntas.
- Personalização visual, incluindo temas de pista e elementos cosméticos.
- Código de corrida (semente) para reproduzir partidas com as mesmas condições.
- Relatórios por rodada, histórico de resultados e estatísticas de várias partidas.
- Exportação de relatórios e dados nos formatos TXT e CSV.
- Ajuste do tamanho do texto e configurações de áudio.
- Efeitos sonoros para vitória, derrota, acertos, compras, benefícios e interações.
- Música de fundo durante as corridas.
- Simulações automatizadas e testes para validação das regras do jogo.

## Requisitos

- **Python 3.14.7** — versão utilizada no ambiente atual de desenvolvimento e execução.
- **Tkinter** — biblioteca responsável pela interface gráfica, normalmente incluída na instalação oficial do Python para Windows.
- **Pillow** — carregamento e processamento de imagens e ícones.
- **imageio-ffmpeg** — leitura e decodificação do vídeo MP4 do menu inicial.
- **pygame-ce** — reprodução de músicas e efeitos sonoros.
- **Windows** — ambiente utilizado no desenvolvimento atual.

O projeto teve registros anteriores de desenvolvimento e testes com Python 3.12. A compatibilidade completa com outras versões e sistemas operacionais não foi validada nesta documentação.

## Instalação e execução

Baixe ou clone o repositório do SpeedPulse e abra um terminal na pasta principal do projeto.

A estrutura utilizada é:

```text
SpeedPulse/
├── src/
│   ├── main.py
│   ├── interface.py
│   ├── corrida.py
│   ├── config.py
│   └── ...
├── assets/
│   ├── beneficios/
│   ├── configuracoes/
│   ├── menu_inicio/
│   ├── personagens/
│   └── pista/
├── sons/
└── ...
```

### 1. Criar um ambiente virtual (opcional)

No Windows, execute:

```powershell
py -m venv .venv
```

Ative o ambiente virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Caso prefira, também é possível utilizar diretamente o Python instalado no computador.

### 2. Instalar as dependências

Com o ambiente virtual ativado, execute o comando abaixo, considerando que `requirements.txt` esteja dentro de `src/`:

```powershell
python -m pip install -r src/requirements.txt
```

Se não estiver utilizando um ambiente virtual, execute:

```powershell
py -m pip install -r src/requirements.txt
```

O arquivo `requirements.txt` deve conter as dependências externas:

```text
pygame-ce
Pillow
imageio-ffmpeg
```

Caso o arquivo `requirements.txt` esteja na raiz do repositório, utilize `requirements.txt` no lugar de `src/requirements.txt`.

### 3. Executar o jogo

Com o terminal aberto na raiz do projeto:

```powershell
py src/main.py
```

Se estiver utilizando o ambiente virtual ativado:

```powershell
python src/main.py
```

A janela do SpeedPulse deverá abrir com o menu inicial e suas opções de navegação.

### 4. Verificar o Tkinter

Para verificar se a biblioteca gráfica está disponível:

```powershell
py -m tkinter
```

Uma pequena janela de teste deverá aparecer.

Se o vídeo ou os efeitos sonoros não funcionarem, confira se todas as dependências foram instaladas no mesmo interpretador Python utilizado para executar o jogo.

## Como jogar

Ao iniciar o SpeedPulse, selecione **Jogar** no menu principal.

Escolha um dos três personagens disponíveis: Garpet, Strange ou Donks. Você poderá personalizar o nome do personagem e informar uma semente opcional para a corrida.

Após confirmar a seleção, a interface principal apresentará a pista, os competidores, o resumo da partida, os desafios e a loja de benefícios.

Durante a corrida:

- Clique em **Responder desafio** para responder a uma pergunta de programação.
- Cada resposta correta concede um crédito para a compra de benefícios.
- Utilize a loja para adquirir recursos, respeitando o saldo disponível.
- Avance a corrida pelo botão **Avançar rodada** ou pela tecla Enter.
- Acompanhe as posições dos competidores e os eventos de cada rodada.
- Utilize os benefícios estrategicamente para melhorar suas chances de vitória.

A corrida termina quando um competidor alcança ou ultrapassa a posição 30.

Ao final, o jogo apresenta o resultado e registra a colocação do jogador.

## Benefícios

A loja de benefícios disponibiliza cinco recursos:

| Benefício | Função |
|---|---|
| Nitro (Turbo) | Concede vantagem de movimentação durante a corrida. |
| Escudo | Protege contra determinados eventos negativos. |
| Foguete | Recurso especial de vantagem durante a partida. |
| Rebobinar | Permite utilizar uma mecânica de retorno relacionada à corrida. |
| Pulso Eletromagnético | Permite selecionar um adversário e aplicar um efeito de ataque. |

Os créditos utilizados nessa loja são obtidos por meio dos desafios de programação.

As moedas permanentes recebidas pela colocação final são independentes desses créditos e podem ser utilizadas nos sistemas de personalização disponíveis.

## Interface e personalização

O SpeedPulse possui uma interface gráfica personalizada, desenvolvida com Tkinter.

Entre os elementos visuais estão:

- Menu inicial com vídeo MP4 da Lamborghini.
- Seleção de personagens com imagens ilustradas.
- Painéis individuais dos competidores.
- Pista com marcadores de progresso.
- Resumo da partida e indicadores de créditos.
- Loja de benefícios com ícones personalizados.
- Janelas de configurações, estatísticas e resultados.
- Temas visuais para a pista.
- Ajuste do tamanho do texto.
- Ícone personalizado do aplicativo.

O jogo utiliza uma identidade visual predominantemente escura, com cores de destaque nos botões e indicadores.

## Áudio e vídeo

Os efeitos sonoros e as músicas são gerenciados pelo módulo `sons.py`, utilizando Pygame-CE.

Entre os efeitos implementados estão:

| Evento | Efeito |
|---|---|
| Vitória | Som reproduzido quando o jogador vence. |
| Derrota | Som reproduzido quando um adversário vence. |
| Resposta correta | Confirmação sonora de acerto. |
| Avançar rodada | Efeito de interação. |
| Compra na loja | Efeito de compra concluída. |
| Escudo | Efeito associado à utilização da proteção. |
| Nitro | Efeito associado à compra e utilização do recurso. |
| Foguete | Efeito associado à compra e utilização do recurso. |
| Corrida | Música de fundo durante a partida. |

Os arquivos de áudio ficam na pasta `sons/`.

O vídeo da Lamborghini fica em `assets/menu_inicio/lamborghini.mp4` e utiliza `imageio-ffmpeg` para decodificação.

O jogo precisa encontrar corretamente os arquivos de mídia para apresentar todos os recursos visuais e sonoros.

## Relatórios e estatísticas

O SpeedPulse disponibiliza recursos para acompanhar o desempenho do jogador:

- Último relatório da corrida.
- Histórico de partidas.
- Estatísticas acumuladas.
- Registro de resultados e colocações.
- Exportação de informações em TXT.
- Exportação de dados em CSV.
- Simulações automatizadas para análise do comportamento das corridas.

As estatísticas e configurações podem ser preservadas entre execuções por meio do sistema de persistência do jogo.

## Testes e simulações

Durante o desenvolvimento foram utilizados testes para verificar regras, movimentações, eventos, benefícios, condições de vitória e derrota, interface e outros comportamentos.

Também foram previstas simulações automatizadas de 100 e 1.000 corridas para análise dos resultados.

Os testes e seus resultados são documentados no relatório acadêmico da Etapa 6.

A pasta de testes e os documentos acadêmicos podem não estar incluídos na versão pública do repositório, pois não são necessários para a execução normal do jogo.

## Estrutura do projeto

| Arquivo ou pasta | Função |
|---|---|
| `src/main.py` | Inicialização do SpeedPulse. |
| `src/interface.py` | Interface gráfica principal. |
| `src/janelas.py` | Gerenciamento de janelas. |
| `src/widgets.py` | Componentes personalizados da interface. |
| `src/dialogos.py` | Diálogos e interações. |
| `src/config.py` | Configurações e regras gerais. |
| `src/corrida.py` | Lógica da corrida, rodadas e resultados. |
| `src/beneficios.py` | Funcionamento dos benefícios. |
| `src/desafios.py` | Sistema de desafios de programação. |
| `src/perguntas.py` | Perguntas e validação de respostas. |
| `src/relatorio.py` | Relatórios e exportação de dados. |
| `src/persistencia.py` | Armazenamento de informações. |
| `src/simulacao.py` | Simulações automatizadas. |
| `src/sons.py` | Reprodução e controle dos áudios. |
| `src/tema.py` | Configurações visuais e cores. |
| `assets/` | Imagens, ícones, pistas, vídeos e recursos visuais. |
| `sons/` | Efeitos sonoros e músicas. |
| `requirements.txt` | Dependências Python, localizado conforme a organização do repositório. |

## Desenvolvimento

O projeto foi desenvolvido por estudantes do curso de **Análise e Desenvolvimento de Sistemas**, como atividade acadêmica da disciplina de Algoritmos e Programação.

**Integrantes:**
- Felipe
- Renan
- Kainã

**Período acadêmico:** 2º de 5 períodos.

O desenvolvimento começou com o RoboRace, uma corrida básica com três robôs, eventos aleatórios e desafios de programação.

Ao longo do projeto, foram implementadas melhorias de interface, personalização, áudio, vídeo, novos benefícios, estatísticas e recursos de apresentação, resultando na versão atual chamada **SpeedPulse**.

## Licença

Este repositório não possui uma licença de software explicitamente definida.

O código e os recursos visuais e sonoros devem ser utilizados respeitando os direitos de seus respectivos autores e as condições de distribuição aplicáveis.
