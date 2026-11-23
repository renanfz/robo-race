Atualizei o **LEIA-ME.md** para a versão atual do SpeedPulse, mantendo o estilo do documento original: descrição técnica, instruções, tabelas, comandos e histórico de desenvolvimento.

Corrigi as referências antigas ao RoboRace, incluí o Python 3.14.7, o vídeo da Lamborghini, os novos personagens, os cinco benefícios, os temas visuais, as moedas permanentes e os recursos de áudio. Também atualizei os caminhos para a estrutura `src/`, `assets/` e `sons/`.

# SpeedPulse — Relatório de desenvolvimento e instruções

O **SpeedPulse** é um jogo de corrida com desafios de programação, desenvolvido em Python com interface gráfica Tkinter. Originalmente chamado **RoboRace**, o projeto evoluiu de uma corrida básica entre três robôs para um jogo com interface personalizada, personagens, pistas temáticas, vídeo cinematográfico, efeitos sonoros, benefícios e sistemas de progressão.

O jogador escolhe entre **Garpet, Strange e Donks**, personaliza o nome do personagem e compete contra dois adversários controlados pelo computador. Durante a corrida, pode responder a perguntas de programação para ganhar créditos e comprar benefícios.

Projeto acadêmico da disciplina de **Algoritmos e Programação**, do curso de Análise e Desenvolvimento de Sistemas.

**Integrantes:** Felipe, Renan e Kainã.

**Período:** 2º de 5 períodos.

## Como executar

### Requisitos

- **Python 3.14.7:** versão utilizada atualmente no ambiente de desenvolvimento e execução.
- **Tkinter:** biblioteca da interface gráfica.
- **Pillow:** carregamento e processamento de imagens.
- **imageio-ffmpeg:** decodificação do vídeo MP4 do menu inicial.
- **pygame-ce:** reprodução dos efeitos sonoros e músicas.
- **Windows:** ambiente utilizado na execução atual.

O projeto possui registros anteriores de desenvolvimento e testes com Python 3.12. A compatibilidade com outras versões e sistemas operacionais não foi integralmente validada.

### Instalação

Abra o terminal na raiz do projeto, onde estão as pastas `src/`, `assets/` e `sons/`.

Se o arquivo `requirements.txt` estiver dentro de `src/`, instale as dependências com:

```
py -m pip install -r src/requirements.txt
```

Caso esteja na raiz do projeto, utilize:

```
py -m pip install -r requirements.txt
```

As dependências externas utilizadas são:

```
pygame-ce
Pillow
imageio-ffmpeg
```

Para executar o jogo:

```
py src/main.py
```

Para verificar o Tkinter:

```
py -m tkinter
```

O jogo não exige conexão com a internet durante uma partida normal, desde que todos os arquivos e dependências estejam disponíveis localmente.

## Como jogar

Ao iniciar o SpeedPulse, o jogador encontra um menu principal com vídeo da Lamborghini como plano de fundo.

Selecione **Jogar** para acessar a tela de personagens. Escolha Garpet, Strange ou Donks e personalize o nome, se desejar.

Também é possível informar uma semente para reproduzir as condições de uma corrida.

Após confirmar o personagem, a interface principal apresenta a pista, os competidores, o resumo da partida, os desafios e a loja de benefícios.

Durante cada rodada, o jogador pode:

1. Responder a um desafio de programação para ganhar créditos.
2. Comprar benefícios utilizando os créditos disponíveis.
3. Utilizar os recursos adquiridos conforme suas regras.
4. Avançar a rodada pelo botão correspondente ou pela tecla Enter.
5. Acompanhar os eventos, as posições e o progresso dos competidores.

Cada resposta correta concede **1 crédito**.

A corrida termina quando um competidor alcança ou ultrapassa a posição **30**.

O resultado final registra a colocação do jogador e as recompensas correspondentes.

## Benefícios da corrida

O SpeedPulse possui cinco benefícios principais.

| Benefício             | Funcionamento                                                      |
| --------------------- | ------------------------------------------------------------------ |
| Nitro (Turbo)         | Recurso que proporciona vantagem de movimentação.                  |
| Escudo                | Protege o jogador contra determinados eventos negativos.           |
| Foguete               | Recurso especial utilizado para obter vantagem na corrida.         |
| Rebobinar             | Recurso relacionado ao retorno de uma condição da corrida.         |
| Pulso Eletromagnético | Permite selecionar um adversário para receber um efeito de ataque. |

Os benefícios são adquiridos com créditos obtidos ao responder corretamente aos desafios.

Esses créditos são utilizados exclusivamente durante a corrida e não se misturam às moedas permanentes do jogador.

## Sistema de moedas

O SpeedPulse possui um sistema de recompensas baseado na colocação final.

| Colocação | Recompensa |
| --------- | ---------- |
| 1º lugar  | 40 moedas  |
| 2º lugar  | 25 moedas  |
| 3º lugar  | 15 moedas  |

As moedas permanentes são separadas dos créditos utilizados na loja de benefícios.

Esse sistema permite a utilização das recompensas em recursos de personalização disponíveis no jogo.

## Interface gráfica

A interface foi desenvolvida com Tkinter e passou por diversas melhorias durante a evolução do projeto.

Entre as principais alterações estão:

- Substituição da interface inicial do RoboRace por um menu personalizado do SpeedPulse.
- Vídeo MP4 da Lamborghini no plano de fundo do menu principal.
- Remoção da barra nativa do Windows em janelas personalizadas.
- Menu lateral com opções de navegação.
- Seleção visual dos personagens Garpet, Strange e Donks.
- Personalização do nome do personagem.
- Painéis individuais com posições e progresso.
- Pista com imagens temáticas e marcadores de movimentação.
- Resumo da partida com indicadores de rodada, líder, acertos e créditos.
- Loja de benefícios integrada à interface.
- Janelas personalizadas para configurações, estatísticas e resultados.
- Ajuste do tamanho do texto.
- Ícones e elementos visuais personalizados.
- Inicialização do jogo com a janela maximizada.

O projeto utiliza predominantemente cores escuras e elementos gráficos de destaque.

## Temas e personalização

O SpeedPulse recebeu recursos de personalização visual que não existiam na versão inicial do RoboRace.

Entre eles estão:

- Diferentes temas visuais para a pista.
- Pistas inspiradas em universos de jogos e filmes.
- Elementos cosméticos para personalização.
- Seleção de personagens com imagens ilustradas.
- Nome personalizado do jogador.
- Ícone próprio do aplicativo.

As pistas temáticas alteram a aparência do cenário sem modificar as regras fundamentais da corrida.

## Áudio

Os arquivos de áudio ficam na pasta `sons/`, e o controle de reprodução é realizado pelo módulo `sons.py`, utilizando Pygame-CE.

| Som     | Arquivo ou identificação | Quando toca                                                 |
| ------- | ------------------------ | ----------------------------------------------------------- |
| Vitória | `you_win.mp3`            | Quando o jogador vence a corrida.                           |
| Derrota | `game_over.mp3`          | Quando um adversário vence.                                 |
| Acerto  | `correct_question.mp3`   | Quando o jogador responde corretamente a um desafio.        |
| Clique  | `click.mp3`              | Ao utilizar a interação correspondente de avanço de rodada. |
| Compra  | `cash.mp3`               | Após uma compra concluída na loja de benefícios.            |
| Escudo  | `Rinnetensei_audio.mp3`  | Quando o Escudo é utilizado conforme sua mecânica.          |
| Nitro   | `Nitro_sound.mp3`        | Associado à compra e à utilização do benefício.             |
| Foguete | `Rocket_sound.mp3`       | Associado à compra e à utilização do benefício.             |
| Música  | `musica_corrida.mp3`     | Reproduzida durante a corrida.                              |

Os efeitos foram implementados para acompanhar as ações correspondentes, evitando reproduções indevidas em situações não relacionadas.

O sistema de configurações permite controlar a reprodução dos sons e da música.

A ausência de uma biblioteca ou de um arquivo de áudio pode impedir a reprodução sonora. Por isso, é necessário manter a pasta `sons/` e as dependências instaladas.

## Vídeo do menu inicial

O menu principal utiliza um vídeo MP4 da Lamborghini como plano de fundo.

**Arquivo:**

```
assets/menu_inicio/lamborghini.mp4
```

A reprodução utiliza `imageio-ffmpeg` para decodificar os quadros e apresentá-los na interface Tkinter.

O vídeo deve iniciar automaticamente ao abrir o menu e reiniciar após chegar ao final.

Durante os testes do projeto, foi identificado que a ausência de dependências no interpretador Python utilizado podia impedir a reprodução visual do MP4.

A instalação de `Pillow` e `imageio-ffmpeg` no ambiente utilizado resolveu o problema observado.

## Arquivos do projeto

A versão atual utiliza uma organização com código-fonte separado dos recursos gráficos e sonoros.

| Arquivo ou pasta      | Conteúdo                                          |
| --------------------- | ------------------------------------------------- |
| `src/main.py`         | Ponto de entrada do jogo.                         |
| `src/config.py`       | Regras, valores e configurações gerais.           |
| `src/perguntas.py`    | Banco de perguntas e validação das respostas.     |
| `src/desafios.py`     | Gerenciamento dos desafios e créditos.            |
| `src/beneficios.py`   | Funcionamento dos benefícios.                     |
| `src/corrida.py`      | Rodadas, movimentação, eventos e resultados.      |
| `src/relatorio.py`    | Relatórios, estatísticas e exportação TXT/CSV.    |
| `src/simulacao.py`    | Simulações automatizadas de corridas.             |
| `src/interface.py`    | Interface gráfica principal.                      |
| `src/janelas.py`      | Gerenciamento de janelas.                         |
| `src/widgets.py`      | Componentes gráficos personalizados.              |
| `src/dialogos.py`     | Diálogos e interações com o jogador.              |
| `src/tema.py`         | Cores e configurações visuais.                    |
| `src/sons.py`         | Reprodução dos efeitos sonoros e músicas.         |
| `src/persistencia.py` | Salvamento de informações e preferências.         |
| `assets/`             | Imagens, ícones, personagens, pistas e vídeo MP4. |
| `sons/`               | Efeitos sonoros e músicas.                        |
| `requirements.txt`    | Lista das dependências Python.                    |

A localização exata do `requirements.txt` deve ser conferida na versão publicada do repositório.

## Documentação acadêmica

O desenvolvimento foi organizado em seis etapas:

1. **Etapa 1 — Compreensão e modelagem:** levantamento do problema, objetivos, regras e estado da corrida.
2. **Etapa 2 — Planejamento da lógica:** algoritmo em linguagem natural, pseudocódigo e fluxogramas.
3. **Etapa 3 — Corrida básica:** implementação das movimentações, eventos, chegada e empate.
4. **Etapa 4 — Desafios e benefícios:** perguntas de programação, créditos, compras e utilização dos benefícios.
5. **Etapa 5 — Interface e relatórios:** desenvolvimento visual, histórico, exportações e estatísticas.
6. **Etapa 6 — Testes e validação:** testes das funcionalidades, simulações e análise dos resultados.

Os relatórios, fluxogramas, registros de testes e demais entregáveis acadêmicos podem ser mantidos separadamente do código necessário para executar o jogo.

## Desafios adicionais

O projeto contempla os seguintes desafios previstos na atividade acadêmica:

| Desafio | Implementação                              |
| ------- | ------------------------------------------ |
| 05      | Ajuste do tamanho do texto.                |
| 07      | Exportação do histórico em texto.          |
| 08      | Exportação de dados em CSV.                |
| 09      | Estatísticas de várias partidas.           |
| 12      | Modo de execução reproduzível com semente. |

O SpeedPulse também recebeu funcionalidades complementares, incluindo nomes personalizados, temas visuais para a pista, novos benefícios e personalização de personagens.

## Testes e simulações

Durante o desenvolvimento foram realizados e atualizados testes para verificar o comportamento do jogo.

Entre os pontos avaliados estão:

- Movimentação dos competidores.
- Eventos aleatórios e obstáculos.
- Condições de vitória, derrota e empate.
- Desafios e concessão de créditos.
- Compra e utilização dos benefícios.
- Funcionamento das janelas e controles.
- Exportação de dados em TXT e CSV.
- Estatísticas e persistência.
- Reprodução de áudio e vídeo.
- Simulações automatizadas de 100 e 1.000 corridas.

Os registros e resultados específicos devem ser consultados na documentação da Etapa 6.

A atualização dos testes não implica, por si só, que todos tenham sido aprovados; os resultados efetivos são os registrados no relatório correspondente.

## Decisões de projeto

- As regras da corrida são mantidas separadas da interface gráfica.
- O jogo utiliza eventos aleatórios para influenciar a movimentação.
- Os desafios de programação fornecem créditos utilizados durante a partida.
- Os benefícios permitem estratégias diferentes sem substituir a lógica principal.
- A semente possibilita reproduzir condições de corrida.
- As moedas permanentes não são misturadas aos créditos dos desafios.
- A interface foi aprimorada preservando as principais regras acadêmicas.
- Os recursos visuais e sonoros são mantidos em pastas específicas.
- Os caminhos dos arquivos devem funcionar independentemente da pasta de execução.

## Fonte e persistência

O SpeedPulse utiliza fontes compatíveis com o sistema operacional e configurações visuais definidas no projeto.

As preferências e informações persistentes podem incluir:

- Estatísticas acumuladas.
- Histórico de partidas.
- Configurações de áudio.
- Tamanho do texto.
- Informações de personalização.

O módulo `persistencia.py` é responsável pelo gerenciamento dos dados persistentes.

## Limites e observações

O SpeedPulse foi desenvolvido e aprimorado ao longo de diferentes versões do projeto.

A versão atual foi executada em ambiente Windows com Python 3.14.7.

O funcionamento do vídeo MP4 foi confirmado após a instalação das dependências necessárias no interpretador utilizado.

Para executar o jogo em outro computador, é necessário preservar a estrutura das pastas e instalar as bibliotecas listadas no `requirements.txt`.

Os testes acadêmicos e seus resultados detalhados são documentados separadamente.

## Histórico de desenvolvimento

O projeto começou como **RoboRace**, com três robôs, movimentação por rodadas, eventos aleatórios e desafios de programação.

Durante sua evolução, recebeu novas mecânicas, recursos gráficos, efeitos sonoros, personalização, estatísticas, exportações e uma interface mais elaborada.

A versão atual, **SpeedPulse**, representa a evolução funcional e visual do projeto acadêmico original.
