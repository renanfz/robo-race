# SpeedPulse — relatório de desenvolvimento e instruções

Jogo SpeedPulse em Python com interface gráfica em que a pessoa escolhe um robô (Azul, Vermelho ou Verde), corre contra os outros dois, responde a desafios de programação para ganhar créditos e compra benefícios para a corrida. Trabalho de Algoritmos e Programação (enunciado: `roborace_exercicioPython.pdf`).

## Como executar
Requisitos: **Python 3.10 ou superior** (desenvolvido e testado em 3.12) com **Tkinter**. Para o som, o **pygame-ce** (sem ele o jogo roda mudo). Nenhuma conexão com a internet.

```bash
pip install -r requirements.txt
python main.py
```
Se o `pygame` comum já estiver instalado, rode antes `pip uninstall pygame`: os dois usam o mesmo nome de módulo e convivem mal.
Para checar o Tkinter: `python -m tkinter` (abre uma janela de teste). No Linux, se faltar, instale `python3-tk`.

Como jogar: escolha o robô; se quiser um nome personalizado, digite-o e clique em **CONFIRMAR NOME**. Você também pode definir um código para a corrida. Clique em **Iniciar corrida**. A cada rodada, abra **Responder desafio** (opcional, cada acerto vale 1 crédito), compre um benefício na **LOJA** se houver saldo e clique em **Avançar rodada** (ou tecle Enter). O relatório da rodada aparece na aba «Último relatório» (a aba só muda sozinha na 1ª rodada e no fim). O botão **Como jogar (F1)** mostra regras e atalhos: D abre o desafio, T e E compram Turbo e Escudo, N inicia nova partida, setas ← → trocam o robô antes da largada. A corrida termina quando alguém chega a 30 ou mais.

## Áudio
Os arquivos ficam em `sons/` e todo o controle está em `sons.py`.

| Som | Arquivo | Quando toca |
|---|---|---|
| Vitória | `you_win.mp3` | só quando o jogador vence a corrida |
| Derrota | `game_over.mp3` | só quando um robô do computador vence (inclui dois deles chegando juntos sem o jogador, que o jogo já trata como derrota) |
| Acerto | `correct_question.mp3` | só ao acertar o desafio que vale crédito |
| Clique | `click.mp3` | só ao clicar em **Avançar rodada** (o atalho Enter não faz o clique) |
| Compra | `cash.mp3` | uma vez após cada compra concluída com sucesso |
| Escudo | `Rinnetensei_audio.mp3` | uma vez quando o Escudo bloqueia Pane, Óleo ou Buraco |
| Música | `musica_corrida.mp3` | em loop, volume baixo, só enquanto a corrida está em andamento |

Empate não tem som. O botão **Som / Mudo**, ao lado de «Tamanho do texto», liga e desliga tudo: ao desligar a música para na hora e nada toca; ao ligar de novo só os próximos eventos soam (nada atrasado). Ligar no meio da corrida traz a música de volta. O estado fica salvo entre uma execução e outra. Em janelas muito estreitas com texto grande o botão mostra só o ícone. Se um arquivo faltar ou não houver placa de som, o jogo abre normalmente e o terminal mostra um aviso.

Para ouvir (os testes automáticos não conseguem avaliar como o som *soa*): jogue uma partida com som e confira o volume da música em relação aos efeitos e se a emenda do loop incomoda. O volume da música é `VOLUME_MUSICA` em `sons.py` (hoje 0,15).

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| `main.py` | ponto de entrada |
| `config.py` | regras e valores (eventos, probabilidades, custos, robôs) e as funções de sorteio e movimento |
| `perguntas.py` | banco de 30 perguntas e o validador |
| `desafios.py` | baralho de perguntas, desafio da rodada, carteira de créditos e benefícios |
| `corrida.py` | a partida: rodadas, eventos, Escudo, Turbo, chegada, empate e relatórios |
| `relatorio.py` | texto dos relatórios, exportação TXT e CSV (desafios 07 e 08) e estatísticas de várias partidas (desafio 09) |
| `simulacao.py` | simulações automáticas sem benefícios |
| `interface.py` | janela principal Tkinter/ttk (inclui o ajuste de texto, desafio 05) |
| `tema.py` | cores (com contraste conferido por teste), tamanhos de texto, escolha da fonte |
| `widgets.py` | botões, cartões, rótulos e campos desenhados à mão |
| `dialogos.py` | desafio da rodada e janela «Como jogar» |
| `sons.py` | carrega os sons uma vez, toca os efeitos, controla a música de fundo e o liga/desliga |
| `sons/` | arquivos de música e efeitos `.mp3` |
| `persistencia.py` | salva estatísticas, tamanho do texto e estado do áudio em `~/.roborace/config.json` |
| `testes/` | `executar_testes.py` (testes do motor, da interface e do áudio), `testes_interface.py` e `testes_audio.py` (`python testes/testes_audio.py A03` roda só um) |
| `docs/` | (veja também `7_correcoes_aplicadas.md`) entregáveis: modelagem e regras, algoritmo e pseudocódigo, fluxograma, registro de testes, análise das simulações, desafios escolhidos, auditoria, capturas e exemplos de exportação |

## Documentos (itens da seção 11 do enunciado)
1. Problema, objetivos e estado: `docs/1_modelagem_e_regras.md`
2. Regras, valores e justificativa da ordem: `docs/1_modelagem_e_regras.md`
3. Algoritmo em linguagem natural e 4. pseudocódigo: `docs/2_algoritmo_e_pseudocodigo.md`
5. Fluxograma: `docs/3_fluxograma.png` (fonte `3_fluxograma.dot`)
6. Código-fonte e banco de perguntas: arquivos `.py` (perguntas em `perguntas.py`)
7. Registro de testes e capturas: `docs/4_registro_de_testes.md` e `docs/capturas/`
8. Análise das simulações: `docs/5_analise_das_simulacoes.md`, `docs/resultados_simulacoes.txt`
9. Este arquivo
Também: `docs/6_desafios_escolhidos.md` (os cinco desafios) e `docs/AUDITORIA_E_CORRECOES.md`.

## Desafios escolhidos
05 Ajuste do tamanho do texto · 07 Exportação do histórico em texto · 08 Exportação de dados em CSV · 09 Estatísticas de várias partidas · 12 Modo de execução reproduzível. Justificativas, implementação, testes e evidências em `docs/6_desafios_escolhidos.md`.

## Testes e simulações
```bash
python testes/executar_testes.py          # 36 testes do motor; os 19 da interface precisam de tela
xvfb-run -a python testes/executar_testes.py   # Linux sem tela (precisa de xvfb); roda os 55
python simulacao.py --semente 2026 --saida docs/resultados_simulacoes.txt
```
A execução completa reescreve `docs/4_registro_de_testes.md` e as capturas em `docs/capturas/`. Sem display, os testes de interface aparecem como «NÃO EXECUTADO», nunca como aprovados. A semente fixa das simulações é **2026**.

## Decisões de projeto
- As regras ficam em `config.py` e `corrida.py`; a interface só mostra o estado e repassa ações. A simulação usa as mesmas funções de regra do jogo.
- Para incluir um robô, acrescente uma linha em `ROBOS` (`config.py`): a lógica e a pista se ajustam (teste T26).
- Uma resposta por rodada vale no motor, não só na tela. Fechar o desafio sem responder e reabri-lo mostra a mesma pergunta.
- Sem semente informada, o jogo gera uma e a exibe no painel; informá-la repete a partida (com as mesmas ações).
- Quando o banco de perguntas acaba, ele é embaralhado de novo, sem repetir logo de cara a última pergunta.

## Fonte e persistência
A fonte é a primeira instalada entre Segoe UI, Roboto, SF Pro Text, Helvetica Neue, Ubuntu e DejaVu Sans. As estatísticas e o tamanho do texto são guardados em `~/.roborace/config.json` (a variável de ambiente `ROBORACE_CONFIG` troca o caminho); se o arquivo não existir ou estiver corrompido, o jogo abre normalmente.

## Limites conhecidos
As correções de `docs/7_correcoes_aplicadas.md` foram feitas num ambiente sem Tkinter: o código foi verificado por compilação, checagem de nomes e pelos 36 testes do motor, mas **os testes de interface (G01–G19) ainda precisam ser executados numa máquina com tela**. Verificado em Linux (Python 3.12, Tk 8.6). Não testado em Windows/macOS nem em Python 3.10/3.11. O CSV foi relido por programa, não aberto numa planilha. A lista completa está no fim de `docs/AUDITORIA_E_CORRECOES.md`.
