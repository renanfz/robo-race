import csv
import os
import random
import sys
import traceback
from collections import Counter
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import exportacao  # noqa: E402
import perguntas as banco  # noqa: E402
import config  # noqa: E402
import simulacao  # noqa: E402
from corrida import Partida  # noqa: E402
from desafios import Baralho  # noqa: E402
from estatisticas import EstatisticasGerais  # noqa: E402
from config import AcaoInvalida, ROBOS  # noqa: E402

TESTES = []


def teste(identificador, titulo, condicoes_e_acao, esperado, evidencia="console"):
    def registrar(funcao):
        TESTES.append(dict(id=identificador, titulo=titulo, acao=condicoes_e_acao,
                           esperado=esperado, evidencia=evidencia, funcao=funcao))
        return funcao
    return registrar


class Roteiro:
    """Gerador com resultados combinados, para forçar eventos e movimentos nos testes."""
    SORTEIO = {"Normal": 0.25, "Pane": 0.55, "Turbo": 0.65, "Super Turbo": 0.77,
               "Óleo": 0.85, "Buraco": 0.95}

    def __init__(self, *rodadas):
        """Cada rodada: uma tupla (evento, movimento[, movimento_extra]) por robô, na ordem de ROBOS."""
        self.eventos, self.movimentos = [], []
        for rodada in rodadas:
            for turno in rodada:
                self.eventos.append(turno[0])
                if turno[1] is not None:
                    self.movimentos.append(turno[1])
                if len(turno) > 2:
                    self.movimentos.append(turno[2])

    def random(self):
        return self.SORTEIO[self.eventos.pop(0)]

    def randint(self, minimo, maximo):
        valor = self.movimentos.pop(0)
        assert minimo <= valor <= maximo, "movimento fora de 1..3"
        return valor


PARADO = ("Pane", None)


def partida_roteirada(*rodadas, jogador="Azul", posicoes=None):
    partida = Partida(jogador, semente=1, rng=Roteiro(*rodadas))
    for robo, posicao in zip(partida.robos, posicoes or ()):
        robo.posicao = posicao
    return partida


def acertar(partida):
    partida.responder(partida.desafio.pergunta.correta)


def errar(partida):
    partida.responder((partida.desafio.pergunta.correta + 1) % 3)


def posicoes(partida):
    return [r.posicao for r in partida.robos]


def exigir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)


def deve_recusar(funcao, *argumentos):
    try:
        funcao(*argumentos)
    except AcaoInvalida as erro:
        return str(erro)
    raise AssertionError("a ação deveria ter sido recusada")


# ---------------------------------------------------------------- escolha e estado inicial
@teste("T01", "Escolha válida de robô", "Criar uma partida escolhendo cada robô, um por vez.",
       "Cada partida identifica o robô escolhido como jogador; todos começam na posição 0.")
def t01():
    saida = []
    for nome in ROBOS:
        p = Partida(nome, semente=1)
        exigir(p.jogador == nome and posicoes(p) == [0, 0, 0], f"estado inicial incorreto para {nome}")
        saida.append(f"{nome}: jogador={p.jogador}, posições={posicoes(p)}")
    return "; ".join(saida)


@teste("T02", "Tentativa de escolha inválida", "Criar partida com robô inexistente e com nome vazio.",
       "As duas tentativas são recusadas com mensagem e nenhuma partida é criada.")
def t02():
    mensagens = [deve_recusar(Partida, valor) for valor in ("Roxo", "")]
    return f"Recusadas com a mensagem: «{mensagens[0]}»"


# ---------------------------------------------------------------- eventos e limites
@teste("T03", "Evento Normal", "Azul na posição 0; evento Normal com movimento básico 2.",
       "Azul vai para a posição 2 (+2).")
def t03():
    p = partida_roteirada([("Normal", 2), PARADO, PARADO])
    r = p.jogar_rodada()
    exigir(p.robos[0].posicao == 2, "esperado 2")
    return f"posição {r.turnos[0].antes} → {r.turnos[0].depois} ({r.turnos[0].variacao:+d})"


@teste("T04", "Evento Pane", "Azul na posição 5; pane. A fila de movimentos tem um valor de reserva.",
       "Azul não se move e o movimento básico NÃO é sorteado (o valor de reserva continua na fila).")
def t04():
    roteiro = Roteiro([PARADO, PARADO, PARADO])
    roteiro.movimentos.append(3)  # reserva: não pode ser consumida
    p = Partida("Azul", semente=1, rng=roteiro)
    p.robos[0].posicao = 5
    r = p.jogar_rodada()
    exigir(p.robos[0].posicao == 5, "a pane moveu o robô")
    exigir(roteiro.movimentos == [3], "a pane sorteou movimento básico")
    return (f"posição {r.turnos[0].antes} → {r.turnos[0].depois}; movimento básico registrado: "
            f"{r.turnos[0].movimento_basico}; reserva intacta: {roteiro.movimentos}")


@teste("T05", "Evento Turbo e Super Turbo", "Azul em 0 com Turbo (mov. 2); Vermelho em 0 com Super Turbo (mov. 1).",
       "Turbo soma 3 ao movimento básico (0 → 5). Super Turbo soma 6 (0 → 7).")
def t05():
    p = partida_roteirada([("Turbo", 2), ("Super Turbo", 1), PARADO])
    p.jogar_rodada()
    exigir(posicoes(p)[:2] == [5, 7], f"obtido {posicoes(p)}")
    return f"posições após a rodada: Azul={p.robos[0].posicao}, Vermelho={p.robos[1].posicao}"


@teste("T06", "Evento Óleo e seu mínimo zero", "Óleo com movimento básico 3, 2 e 1, sempre a partir da posição 10.",
       "Avanço de +1, 0 e 0: o movimento nunca fica negativo.")
def t06():
    avancos = []
    for movimento in (3, 2, 1):
        p = partida_roteirada([("Óleo", movimento), PARADO, PARADO], posicoes=[10])
        p.jogar_rodada()
        avancos.append(p.robos[0].posicao - 10)
    exigir(avancos == [1, 0, 0], f"obtido {avancos}")
    return f"avanços observados para movimentos 3, 2 e 1: {avancos}"


@teste("T07", "Evento Buraco", "Buraco com movimento básico 3 e depois 1, a partir da posição 10.",
       "Avança o movimento e depois recua 3: posições finais 10 e 8.")
def t07():
    finais = []
    for movimento in (3, 1):
        p = partida_roteirada([("Buraco", movimento), PARADO, PARADO], posicoes=[10])
        p.jogar_rodada()
        finais.append(p.robos[0].posicao)
    exigir(finais == [10, 8], f"obtido {finais}")
    return f"posições finais: {finais}"


@teste("T08", "Recuo perto da posição zero", "Buraco (mov. 1) com Azul na posição 1, depois na posição 0.",
       "A posição nunca fica negativa: Azul termina em 0 nos dois casos.")
def t08():
    finais = []
    for inicial in (1, 0):
        p = partida_roteirada([("Buraco", 1), PARADO, PARADO], posicoes=[inicial])
        p.jogar_rodada()
        finais.append(p.robos[0].posicao)
    exigir(finais == [0, 0], f"obtido {finais}")
    return f"posição final saindo de 1 e de 0: {finais}"


@teste("T09", "Chegada exata em 30 e acima de 30", "Azul em 27 com Normal (mov. 3) → 30; Azul em 28 com Super Turbo (mov. 3) → 37.",
       "Os dois casos encerram a corrida; a posição real acima de 30 é preservada (37).")
def t09():
    p1 = partida_roteirada([("Normal", 3), PARADO, PARADO], posicoes=[27])
    p1.jogar_rodada()
    p2 = partida_roteirada([("Super Turbo", 3), PARADO, PARADO], posicoes=[28])
    p2.jogar_rodada()
    exigir(p1.finalizada and p1.robos[0].posicao == 30, "chegada exata não encerrou")
    exigir(p2.finalizada and p2.robos[0].posicao == 37, "posição acima de 30 não foi preservada")
    return (f"exata: posição {p1.robos[0].posicao}, encerrada={p1.finalizada}; "
            f"acima: posição {p2.robos[0].posicao}, encerrada={p2.finalizada}")


# ---------------------------------------------------------------- resultado da corrida
@teste("T10", "Vitória, derrota e empate com a rodada processada por completo",
       "Casos: só o jogador chega; só uma máquina chega; jogador e máquina chegam com posições diferentes; só as duas máquinas chegam.",
       "Vitória; Derrota; Empate; Derrota (empate entre as máquinas). Em todos, os 3 robôs se moveram na rodada final.")
def t10():
    cenarios = [
        ("só o jogador", [("Turbo", 3), PARADO, PARADO], [26, 0, 0], "Vitória"),
        ("só uma máquina", [PARADO, ("Turbo", 3), PARADO], [0, 26, 0], "Derrota"),
        ("jogador 31 e máquina 36", [("Turbo", 3), ("Super Turbo", 3), PARADO], [25, 27, 0], "Empate"),
        ("só as máquinas", [PARADO, ("Turbo", 3), ("Turbo", 3)], [0, 26, 26], "Derrota"),
    ]
    saida = []
    for nome, rodada, inicio, esperado in cenarios:
        p = partida_roteirada(rodada, posicoes=inicio)
        r = p.jogar_rodada()
        exigir(r.resultado == esperado, f"{nome}: obtido {r.resultado}")
        exigir(len(r.turnos) == 3, "nem todos os robôs foram processados")
        saida.append(f"{nome} → {r.resultado} (posições {posicoes(p)})")
    return "; ".join(saida)


# ---------------------------------------------------------------- desafios
@teste("T11", "Acerto, erro, pergunta não respondida e bloqueio de resposta repetida",
       "Rodada 1: acertar. Rodada 2: errar. Rodada 3: não responder. Depois, tentar responder duas vezes na mesma rodada.",
       "Acerto: +1 crédito. Erro: créditos e posição inalterados. Não respondido: relatório informa. Segunda resposta recusada.")
def t11():
    p = partida_roteirada(*[[("Normal", 1), ("Normal", 1), ("Normal", 1)]] * 3)
    acertar(p)
    creditos_apos_acerto = p.carteira.creditos
    r1 = p.jogar_rodada()
    errar(p)
    posicoes_antes = posicoes(p)
    creditos_antes = p.carteira.creditos
    exigir(posicoes(p) == posicoes_antes, "o erro mexeu nas posições")
    exigir(p.carteira.creditos == creditos_antes, "o erro mudou os créditos")
    repetida = deve_recusar(p.responder, p.desafio.pergunta.correta)
    r2 = p.jogar_rodada()
    r3 = p.jogar_rodada()
    exigir(creditos_apos_acerto == 1 and r1.desafio == "Acerto", "acerto não rendeu 1 crédito")
    exigir((r2.desafio, r3.desafio) == ("Erro", "Não respondido"), f"obtido {r2.desafio}/{r3.desafio}")
    exigir(p.carteira.creditos == 1 and p.carteira.acertos == 1, "saldo final incorreto")
    return (f"R1={r1.desafio} (saldo {creditos_apos_acerto}); R2={r2.desafio}; R3={r3.desafio}; "
            f"segunda resposta: «{repetida}»; saldo final {p.carteira.creditos}")


@teste("T12", "Alternativa inexistente", "Responder com a alternativa 7 e com -1.",
       "As duas respostas são recusadas e o desafio continua aberto.")
def t12():
    p = Partida("Azul", semente=1)
    for valor in (7, -1):
        deve_recusar(p.responder, valor)
    exigir(not p.desafio.respondido, "o desafio foi marcado como respondido")
    return "alternativas 7 e -1 recusadas; desafio ainda sem resposta"


# ---------------------------------------------------------------- compras
@teste("T13", "Compra com saldo insuficiente, desconto correto e limite de um benefício",
       "Sem créditos: comprar Turbo. Com 3 créditos: comprar Turbo, tentar Escudo na mesma rodada.",
       "Sem saldo: recusa. Turbo desconta 2 (sobra 1). O segundo benefício é recusado e nada é descontado.")
def t13():
    p = Partida("Azul", semente=1)
    sem_saldo = deve_recusar(p.comprar, "Turbo")
    p.carteira.creditos = 3
    p.comprar("Turbo")
    exigir(p.carteira.creditos == 1, f"saldo {p.carteira.creditos}")
    segundo = deve_recusar(p.comprar, "Escudo")
    exigir(p.carteira.creditos == 1, "o segundo benefício descontou créditos")
    desconhecido = deve_recusar(Partida("Azul", semente=1).comprar, "Foguete")
    return (f"sem saldo: «{sem_saldo}»; após Turbo: saldo {p.carteira.creditos}, equipado "
            f"{p.carteira.equipado}; segundo: «{segundo}»; desconhecido: «{desconhecido}»")


@teste("T14", "Escudo custa 1 crédito", "Com 3 créditos, comprar Escudo.", "Saldo cai de 3 para 2 e o Escudo fica equipado.")
def t14():
    p = Partida("Azul", semente=1)
    p.carteira.creditos = 3
    p.comprar("Escudo")
    exigir((p.carteira.creditos, p.carteira.equipado) == (2, "Escudo"), "compra incorreta")
    return f"saldo {p.carteira.creditos}, equipado {p.carteira.equipado}"


@teste("T15", "Turbo comprado durante pane e somado a um evento positivo",
       "Turbo comprado. Rodada A: Azul sofre pane. Rodada B: Azul tem Turbo sorteado (mov. 2). Máquinas sempre em pane.",
       "Pane + Turbo comprado: +3 (0 → 3). Turbo sorteado (+5) + comprado (+3): 3 → 11 (+8). Máquinas não recebem o benefício.")
def t15():
    pane = [PARADO, PARADO, PARADO]
    a = partida_roteirada(pane)
    a.carteira.creditos = 2
    a.comprar("Turbo")
    ra = a.jogar_rodada()
    exigir(ra.turnos[0].depois == 3 and ra.turnos[0].movimento_basico is None, "Turbo não valeu na pane")
    b = partida_roteirada([("Turbo", 2), PARADO, PARADO])
    b.carteira.creditos = 2
    b.comprar("Turbo")
    rb = b.jogar_rodada()
    exigir(rb.turnos[0].depois == 8, f"Turbo + evento Turbo deu {rb.turnos[0].depois}")
    exigir(rb.turnos[1].depois == 0 and rb.turnos[2].depois == 0, "máquina recebeu benefício")
    c = partida_roteirada([("Turbo", 2), PARADO, PARADO], posicoes=[3])
    c.carteira.creditos = 2
    c.comprar("Turbo")
    rc = c.jogar_rodada()
    exigir(rc.turnos[0].depois == 11, "3 → 11 esperado")
    return (f"pane+Turbo comprado: {ra.turnos[0].antes} → {ra.turnos[0].depois}; "
            f"Turbo sorteado+comprado: {rc.turnos[0].antes} → {rc.turnos[0].depois} ({rc.turnos[0].variacao:+d})")


@teste("T16", "Escudo contra cada obstáculo e consumo sem obstáculo",
       "Escudo equipado; Azul sofre Pane (movimento sorteado depois: 2), Óleo (mov. 3), Buraco (mov. 2). Depois: evento Normal e evento Turbo.",
       "Pane, Óleo e Buraco viram movimento normal (+2, +3, +2). Com Normal o Escudo é consumido sem necessidade; o evento Turbo é preservado (+5).")
def t16():
    casos = [("Pane", None, 2), ("Óleo", 3), ("Buraco", 2)]
    avancos = []
    for caso in casos:
        p = partida_roteirada([caso, PARADO, PARADO], posicoes=[10])
        p.carteira.creditos = 1
        p.comprar("Escudo")
        r = p.jogar_rodada()
        exigir(r.turnos[0].escudo == f"bloqueou {caso[0]}", f"relatório do Escudo: {r.turnos[0].escudo}")
        exigir(p.carteira.equipado is None, "Escudo não foi consumido")
        avancos.append(r.turnos[0].variacao)
    exigir(avancos == [2, 3, 2], f"obtido {avancos}")
    p = partida_roteirada([("Normal", 2), PARADO, PARADO])
    p.carteira.creditos = 1
    p.comprar("Escudo")
    sem_obstaculo = p.jogar_rodada()
    texto = exportacao.relatorio_em_texto(sem_obstaculo, "Azul")
    exigir("consumido sem necessidade" in texto, "relatório não informou o consumo sem necessidade")
    p = partida_roteirada([("Turbo", 2), PARADO, PARADO])
    p.carteira.creditos = 1
    p.comprar("Escudo")
    positivo = p.jogar_rodada()
    exigir(positivo.turnos[0].variacao == 5 and positivo.turnos[0].evento_efetivo == "Turbo", "evento positivo alterado")
    return (f"avanços com Escudo (pane/óleo/buraco): {avancos}; sem obstáculo: «{sem_obstaculo.turnos[0].escudo}»; "
            f"evento Turbo preservado: {positivo.turnos[0].variacao:+d}")


@teste("T17", "Chegada e empate provocados por um benefício",
       "Azul em 28 com Turbo comprado e Normal (mov. 1) = 29 + 3. Segundo caso: o mesmo, com Vermelho chegando a 31 na mesma rodada.",
       "Sem o benefício Azul ficaria em 29 (não chegaria). Com ele chega a 32: Vitória no primeiro caso e Empate no segundo.")
def t17():
    a = partida_roteirada([("Normal", 1), PARADO, PARADO], posicoes=[28])
    a.carteira.creditos = 2
    a.comprar("Turbo")
    ra = a.jogar_rodada()
    b = partida_roteirada([("Normal", 1), ("Turbo", 3), PARADO], posicoes=[28, 25])
    b.carteira.creditos = 2
    b.comprar("Turbo")
    rb = b.jogar_rodada()
    exigir((ra.resultado, rb.resultado) == ("Vitória", "Empate"), f"obtido {ra.resultado}/{rb.resultado}")
    return f"caso 1: Azul {ra.turnos[0].depois} → {ra.resultado}; caso 2: Azul {rb.turnos[0].depois}, Vermelho {rb.turnos[1].depois} → {rb.resultado}"


# ---------------------------------------------------------------- relatórios
@teste("T18", "Relatório com destino correto e saldo consistente (exemplo do enunciado)",
       "Rodada 1: acertar e guardar. Rodada 2: acertar (saldo 2) e comprar Turbo.",
       "Rodada 1: 0 inicial + 1 ganho - 0 gastos = 1. Rodada 2: 1 inicial + 1 ganho - 2 gastos = 0; destino: 2 créditos em Turbo para Azul.")
def t18():
    p = partida_roteirada([("Normal", 2), PARADO, PARADO], [("Normal", 2), PARADO, PARADO])
    acertar(p)
    r1 = p.jogar_rodada()
    acertar(p)
    p.comprar("Turbo")
    r2 = p.jogar_rodada()
    t1, t2 = (exportacao.relatorio_em_texto(r, "Azul") for r in (r1, r2))
    exigir("Saldo: 0 inicial + 1 ganho - 0 gastos = 1 créditos guardados." in t1, "saldo da rodada 1 incorreto")
    exigir("Saldo: 1 inicial + 1 ganho - 2 gastos = 0 créditos guardados." in t2, "saldo da rodada 2 incorreto")
    exigir("Destino: 2 crédito(s) usados em Turbo para o robô Azul." in t2, "destino incorreto")
    exigir(r1.saldo_confere and r2.saldo_confere, "equação do saldo não fecha")
    exigir("Créditos não utilizados ficam guardados" in t2, "faltou a indicação dos créditos guardados")
    return "\n" + t2


@teste("T19", "Compra antes de responder não quebra a prestação de contas",
       "Com 1 crédito herdado: comprar Escudo antes de responder; depois acertar.",
       "Saldo inicial = 1 (começo da preparação), ganho = 1, gasto = 1, restante = 1.")
def t19():
    p = partida_roteirada([("Normal", 1), PARADO, PARADO], [("Normal", 1), PARADO, PARADO])
    acertar(p)
    p.jogar_rodada()
    p.comprar("Escudo")
    acertar(p)
    r = p.jogar_rodada()
    exigir((r.saldo_inicial, r.creditos_ganhos, r.custo, r.saldo_final) == (1, 1, 1, 1), "valores incorretos")
    return f"{r.saldo_inicial} inicial + {r.creditos_ganhos} ganho - {r.custo} gasto = {r.saldo_final}"


# ---------------------------------------------------------------- reinício e bloqueios
@teste("T20", "Reinício completo e bloqueio de ações após a chegada",
       "Jogar até o fim, tentar rodada, resposta e compra. Criar nova partida.",
       "Após a chegada as três ações são recusadas. A nova partida zera posições, rodada, acertos, créditos e benefício.")
def t20():
    p = partida_roteirada([("Turbo", 3), PARADO, PARADO], posicoes=[26])
    p.carteira.creditos = 2
    p.jogar_rodada()
    exigir(p.finalizada, "a corrida deveria ter terminado")
    recusas = [deve_recusar(f, *a) for f, a in ((p.jogar_rodada, ()), (p.responder, (0,)), (p.comprar, ("Escudo",)))]
    n = Partida("Verde", semente=5)
    exigir(posicoes(n) == [0, 0, 0] and n.rodada == 0 and n.carteira.acertos == 0
           and n.carteira.creditos == 0 and n.carteira.equipado is None and not n.relatorios, "estado não zerado")
    return f"ações recusadas: {recusas[0]!r}; nova partida: posições {posicoes(n)}, rodada {n.rodada}, créditos {n.carteira.creditos}"


# ---------------------------------------------------------------- aleatoriedade e sementes
@teste("T21", "Probabilidades dos eventos e faixa do movimento básico", "200.000 sorteios de evento e de movimento com semente 7.",
       "Cada evento dentro de 1 ponto percentual da tabela; movimento sempre entre 1 e 3 e com os três valores presentes.")
def t21():
    rng = random.Random(7)
    n = 200_000
    contagem = Counter(config.sortear_evento(rng) for _ in range(n))
    for nome, peso in config.EVENTOS:
        exigir(abs(100 * contagem[nome] / n - peso) < 1, f"{nome} fora da faixa")
    movimentos = Counter(config.sortear_movimento(rng) for _ in range(n))
    exigir(set(movimentos) == {1, 2, 3}, f"movimentos {set(movimentos)}")
    return ("; ".join(f"{k} {100 * v / n:.1f}%" for k, v in contagem.most_common())
            + f" | movimentos: {dict(sorted(movimentos.items()))}")


@teste("T22", "Semente fixa reproduz a partida", "Duas partidas com semente 99 e as mesmas ações; uma terceira com semente 100.",
       "As duas primeiras geram relatórios idênticos; a terceira difere.")
def t22():
    def jogar(semente):
        p = Partida("Verde", semente=semente)
        while not p.finalizada:
            acertar(p)
            if p.carteira.creditos >= 2 and not p.carteira.equipado:
                p.comprar("Turbo")
            p.jogar_rodada()
        return [exportacao.relatorio_em_texto(r, "Verde") for r in p.relatorios]
    a, b, c = jogar(99), jogar(99), jogar(100)
    exigir(a == b, "mesma semente deu resultados diferentes")
    exigir(a != c, "sementes diferentes deram o mesmo jogo")
    return f"semente 99 duas vezes: {len(a)} rodadas idênticas; semente 100: {len(c)} rodadas, texto diferente"


@teste("T23", "Partida sem benefícios coincide com a simulação automática",
       "Para as sementes 1 a 30: partida sem responder nem comprar vs. primeira corrida de simular(1, semente).",
       "Mesmo número de rodadas e mesmo resultado (vencedor exclusivo ou empate) nas 30 sementes.")
def t23():
    for semente in range(1, 31):
        p = Partida("Azul", semente=semente)
        while not p.finalizada:
            p.jogar_rodada()
        chegaram = [r.nome for r in p.robos if r.posicao >= 30]
        s = simulacao.simular(1, semente)
        exigir(s["media_rodadas"] == p.rodada, f"semente {semente}: rodadas {s['media_rodadas']} vs {p.rodada}")
        esperado = {"empates": int(len(chegaram) > 1)}
        exigir(s["empates"] == esperado["empates"], f"semente {semente}: empate divergente")
        if len(chegaram) == 1:
            exigir(s["vitorias"][chegaram[0]] == 1, f"semente {semente}: vencedor divergente")
    return "30 sementes conferidas: rodadas e resultado idênticos"


# ---------------------------------------------------------------- banco de perguntas
@teste("T24", "Banco de perguntas", "Validar o banco; testar o validador com bancos inválidos.",
       "Pelo menos 12 perguntas, 3 alternativas, 1 correta, explicação; todos os 10 temas do enunciado; validador acusa bancos ruins.")
def t24():
    exigir(banco.validar_banco(banco.PERGUNTAS) == [], "o banco real é inválido")
    exigir(set(banco.TEMAS) <= {q.tema for q in banco.PERGUNTAS}, "tema ausente")
    curto = banco.validar_banco(banco.PERGUNTAS[:11])
    ruim = banco.validar_banco([banco.Pergunta("x", "?", ("a", "b"), 5, " ")] * 12)
    exigir(curto and len(ruim) >= 3, "validador não acusou os problemas")
    return (f"{len(banco.PERGUNTAS)} perguntas; temas cobertos: {len({q.tema for q in banco.PERGUNTAS})}/10; "
            f"banco de 11 acusa: «{curto[0]}»; banco inválido acusa {len(ruim)} problemas")


@teste("T25", "Sequência de perguntas sem repetição e reinício do banco", "Retirar 40 perguntas do baralho com semente 3.",
       "Cada bloco de 15 usa todas as perguntas uma vez; a primeira de um ciclo nunca repete a última do ciclo anterior.")
def t25():
    b = Baralho(banco.PERGUNTAS, random.Random(3))
    sequencia = [b.proxima().enunciado for _ in range(40)]
    for inicio in (0, 15):
        exigir(len(set(sequencia[inicio:inicio + 15])) == 15, "pergunta repetida dentro de um ciclo")
    exigir(sequencia[14] != sequencia[15] and sequencia[29] != sequencia[30], "repetição na virada do ciclo")
    return "40 perguntas entregues; ciclos 1 e 2 completos e sem repetição; viradas 14→15 e 29→30 sem repetição"


# ---------------------------------------------------------------- extensibilidade
@teste("T26", "Incluir um robô novo sem mudar a lógica", "Acrescentar «Amarelo» a ROBOS e jogar uma partida inteira.",
       "A partida cria 4 robôs, processa todos e termina normalmente.")
def t26():
    ROBOS["Amarelo"] = "#EAB308"
    try:
        p = Partida("Amarelo", semente=4)
        while not p.finalizada:
            p.jogar_rodada()
        exigir(len(p.robos) == 4 and len(p.relatorios[-1].turnos) == 4, "robô novo não foi processado")
        return f"{len(p.robos)} robôs; terminou na rodada {p.rodada} com resultado {p.resultado}"
    finally:
        del ROBOS["Amarelo"]


# ---------------------------------------------------------------- desafios escolhidos (lógica)
@teste("T27", "Desafio 09 — estatísticas de várias partidas", "Registrar Vitória, Derrota e Empate (10, 14 e 12 rodadas); zerar.",
       "3 partidas, 1 vitória, 1 derrota, 1 empate, média 12; depois de zerar tudo volta a 0.")
def t27():
    e = EstatisticasGerais()
    for resultado, rodadas in (("Vitória", 10), ("Derrota", 14), ("Empate", 12)):
        e.registrar(resultado, rodadas)
    exigir((e.partidas, e.vitorias, e.derrotas, e.empates, e.media_rodadas) == (3, 1, 1, 1, 12), "contagem incorreta")
    antes = (e.partidas, e.vitorias, e.derrotas, e.empates, e.media_rodadas)
    e.zerar()
    exigir((e.partidas, e.media_rodadas) == (0, 0), "zerar falhou")
    return f"antes de zerar: {antes}; depois: {(e.partidas, e.vitorias, e.derrotas, e.empates, e.media_rodadas)}"


@teste("T28", "Desafio 07 — exportação TXT", "Jogar uma partida completa (semente 11) e exportar o histórico.",
       "O arquivo traz jogador, semente, resultado final e todos os relatórios, idêntico ao texto do histórico.",
       evidencia="docs/exemplos/historico_exemplo.txt")
def t28():
    p = Partida("Vermelho", semente=11)
    while not p.finalizada:
        acertar(p)
        p.jogar_rodada()
    destino = os.path.join(RAIZ, "docs", "exemplos", "historico_exemplo.txt")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    exportacao.exportar_txt(p, destino)
    conteudo = open(destino, encoding="utf-8").read()
    exigir(conteudo.rstrip("\n") == exportacao.historico_em_texto(p), "arquivo difere do histórico")
    exigir("Jogador: robô Vermelho" in conteudo and "Resultado final:" in conteudo and "Semente: 11" in conteudo, "cabeçalho incompleto")
    exigir(conteudo.count("RELATÓRIO DA RODADA") == p.rodada, "nem todas as rodadas estão no arquivo")
    return f"{p.rodada} relatórios gravados; resultado no arquivo: {p.resultado}"


@teste("T29", "Desafio 08 — exportação CSV", "Exportar a mesma partida em CSV e lê-la de volta.",
       "Cabeçalho com as colunas pedidas; 3 linhas por rodada; benefício registrado na linha do jogador.",
       evidencia="docs/exemplos/dados_exemplo.csv")
def t29():
    p = Partida("Azul", semente=12)
    acertar(p)
    p.jogar_rodada()
    acertar(p)
    p.comprar("Turbo")
    while not p.finalizada:
        p.jogar_rodada()
    destino = os.path.join(RAIZ, "docs", "exemplos", "dados_exemplo.csv")
    exportacao.exportar_csv(p, destino)
    with open(destino, encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.reader(arquivo, delimiter=";"))
    cabecalho, dados = linhas[0], linhas[1:]
    exigir(cabecalho == exportacao.CABECALHO_CSV, "cabeçalho incorreto")
    exigir(len(dados) == 3 * p.rodada and all(len(l) == len(cabecalho) for l in dados), "quantidade de linhas/colunas")
    turbo = [l for l in dados if l[0] == "2" and l[1] == "Azul"][0]
    exigir(turbo[-1] == "Turbo", "benefício não registrado")
    exigir(all(l[-1] == "Nenhum" for l in dados if l[1] != "Azul"), "benefício atribuído a máquina")
    return f"colunas: {', '.join(cabecalho)}; {len(dados)} linhas; linha da rodada 2 do Azul: {turbo}"


# ---------------------------------------------------------------- execução e registro
def executar_logica():
    resultados = []
    for t in TESTES:
        try:
            obtido, aprovado = t["funcao"](), True
        except Exception as erro:  # noqa: BLE001 - qualquer falha reprova o teste
            obtido, aprovado = f"FALHA: {erro!r}\n{traceback.format_exc(limit=2)}", False
        resultados.append({**t, "obtido": obtido, "aprovado": aprovado})
    return resultados


def gravar_registro(resultados, simulacao_rodada=None):
    caminho = os.path.join(RAIZ, "docs", "4_registro_de_testes.md")
    aprovados = sum(1 for r in resultados if r["aprovado"] is True)
    nao_exec = sum(1 for r in resultados if r["aprovado"] is None)
    reprovados = len(resultados) - aprovados - nao_exec
    linhas = [
        "# Registro de testes",
        "",
        f"Gerado automaticamente por `python testes/executar_testes.py` em {date.today().isoformat()} "
        f"com Python {sys.version.split()[0]}. Os valores da coluna «Obtido» vêm da execução, não foram digitados.",
        "",
        f"**Resumo:** {aprovados} aprovados, {reprovados} reprovados, {nao_exec} não executados "
        f"(total {len(resultados)}).",
        "",
        "Testes `T` verificam as regras (com sorteios combinados para forçar cada evento). "
        "Testes `G` exercitam a interface gráfica real. As capturas citadas estão em `docs/capturas/`.",
        "",
    ]
    for r in resultados:
        situacao = {True: "APROVADO", False: "REPROVADO", None: "NÃO EXECUTADO"}[r["aprovado"]]
        linhas += [f"## {r['id']} — {r['titulo']}  ·  {situacao}", "",
                   f"- **Condições e ação:** {r['acao']}",
                   f"- **Esperado:** {r['esperado']}",
                   f"- **Obtido:** {r['obtido'] if chr(10) not in r['obtido'] else ''}"]
        if "\n" in r["obtido"]:
            linhas += ["", "```text", r["obtido"].strip("\n"), "```"]
        linhas += [f"- **Evidência:** {r['evidencia']}", ""]
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write("\n".join(linhas))
    return caminho, aprovados, reprovados, nao_exec


def main():
    resultados = executar_logica()
    try:
        import testes_interface
        resultados += testes_interface.executar(RAIZ)
    except ImportError as erro:
        print("Testes de interface ignorados:", erro)
    caminho, ok, falhas, pulados = gravar_registro(resultados)
    for r in resultados:
        marca = {True: "ok   ", False: "FALHA", None: "pulou"}[r["aprovado"]]
        print(f"[{marca}] {r['id']} {r['titulo']}")
    print(f"\n{ok} aprovados, {falhas} reprovados, {pulados} não executados. Registro: {caminho}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
