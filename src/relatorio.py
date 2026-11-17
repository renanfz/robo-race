"""Relatórios, exportações (desafios 07 e 08) e estatísticas (desafio 09).

O mesmo texto é usado na tela e no arquivo TXT, para que os dois sempre coincidam.
As estatísticas são preservadas entre partidas na sessão.
"""
import csv

from config import (ACRESCIMO_DO_EVENTO, ACRESCIMO_TURBO_COMPRADO, CUSTO_BENEFICIO, EVENTOS, LINHA_DE_CHEGADA,
                    MOVIMENTO_MAXIMO, MOVIMENTO_MINIMO, RECUO_BURACO, REDUCAO_OLEO, creditos)


def recompensa_moedas_vitoria(colocacao):
    """Moedas permanentes concedidas pela colocação final do jogador."""
    return {1: 30, 2: 20, 3: 10}.get(colocacao, 0)


def colocacao_final(posicoes, jogador):
    """Classificação final por posição, com empates compartilhando a mesma colocação."""
    posicao_jogador = posicoes[jogador]
    return 1 + sum(posicao > posicao_jogador for nome, posicao in posicoes.items() if nome != jogador)


def _nome(nome, jogador, apelido=None):
    if nome == jogador:
        return f"{apelido or nome} (VOCÊ)"
    return nome


def _efeito_do_beneficio(relatorio, turno):
    if relatorio.efeito_beneficio and relatorio.beneficio != "Escudo":
        return f"{relatorio.efeito_beneficio}; robô afetado: {relatorio.robo_afetado}."
    if relatorio.beneficio == "Turbo":
        if turno.movimento_basico is None:
            return f"+{turno.bonus_turbo} posições extras, mesmo com a pane (sem movimento básico)."
        return (f"+{turno.bonus_turbo} posições extras, "
                f"além do movimento básico de {turno.movimento_basico}.")
    if turno.escudo and turno.escudo.startswith("bloqueou"):
        return (f"Escudo {turno.escudo}: o evento virou movimento normal "
                f"de {turno.movimento_basico}.")
    return "Escudo consumido sem necessidade: não havia obstáculo."


def relatorio_em_texto(relatorio, jogador, apelido=None):
    linhas = [f"RELATÓRIO DA RODADA {relatorio.rodada:02d}",
              f"Desafio: {relatorio.desafio.lower()}. "
              f"Crédito recebido: +{relatorio.creditos_ganhos}."]
    for t in relatorio.turnos:
        if t.impedido:
            linhas.append(f"{_nome(t.nome, jogador, apelido)}: movimento impedido pelo Pulso — posição {t.antes}. ")
            continue
        linhas.append(f"{_nome(t.nome, jogador, apelido)}: {t.evento} — "
                      f"posição {t.antes} → {t.depois} ({t.variacao:+d}).")
    if relatorio.beneficio:
        turno = next(t for t in relatorio.turnos if t.nome == relatorio.robo_beneficiado)
        usados = "usado" if relatorio.custo == 1 else "usados"
        linhas.append(f"Destino: {creditos(relatorio.custo)} {usados} em {relatorio.beneficio} "
                      f"para o robô {relatorio.robo_beneficiado}.")
        linhas.append(f"Efeito do benefício: {_efeito_do_beneficio(relatorio, turno)}")
    else:
        linhas.append("Destino: nenhum crédito usado (sem benefício nesta rodada).")
    guardados = "guardado" if relatorio.saldo_final == 1 else "guardados"
    linhas.append(f"Saldo: {relatorio.saldo_inicial} inicial + {relatorio.creditos_ganhos} ganho "
                  f"- {relatorio.custo} gastos = {creditos(relatorio.saldo_final)} {guardados}.")
    linhas.append("Créditos não utilizados ficam guardados para as próximas rodadas.")
    if relatorio.resultado:
        linhas.append(f"RESULTADO FINAL: {relatorio.resultado}. {relatorio.descricao_resultado}")
    return "\n".join(linhas)


def historico_em_texto(partida):
    cabecalho = ["HISTÓRICO DA PARTIDA — SPEEDPULSE",
                 f"Jogador: robô {partida.jogador}"
                 + (f" (chamado de {partida.apelido})" if getattr(partida, "apelido", None) else ""),
                 f"Semente: {partida.semente}",
                 f"Rodadas jogadas: {partida.rodada}"]
    if partida.finalizada:
        cabecalho.append(f"Resultado final: {partida.resultado}. {partida.descricao_resultado}")
    else:
        cabecalho.append("Resultado final: corrida em andamento.")
    if not partida.relatorios:
        return "\n".join(cabecalho) + "\n\nNenhuma rodada jogada ainda."
    corpo = [relatorio_em_texto(r, partida.jogador, getattr(partida, "apelido", None))
             for r in partida.relatorios]
    return "\n".join(cabecalho) + "\n\n" + "\n\n".join(corpo)


def exportar_txt(partida, caminho):
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(historico_em_texto(partida) + "\n")


CABECALHO_CSV = ["rodada", "robo", "nome_exibicao", "eh_jogador", "evento", "evento_aplicado", "movimento_basico",
                 "posicao_anterior", "posicao_atual", "variacao", "custo_beneficio",
                 "robo_afetado", "efeito_beneficio", "beneficio_aplicado"]


def exportar_csv(partida, caminho):
    """Uma linha por robô em cada rodada. Separador ';' e BOM para abrir direto no Excel em português."""
    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(CABECALHO_CSV)
        for r in partida.relatorios:
            for t in r.turnos:
                eh_jogador = t.nome == partida.jogador
                eh_alvo = t.nome == r.robo_beneficiado
                beneficio = (r.beneficio or "Nenhum") if eh_alvo else "Nenhum"
                escritor.writerow([r.rodada, t.nome, partida.nome_de(t.nome), "sim" if eh_jogador else "não", t.evento,
                                   t.evento_efetivo,
                                   "" if t.movimento_basico is None else t.movimento_basico,
                                   t.antes, t.depois, t.variacao, r.custo if eh_alvo else 0,
                                   r.robo_afetado if eh_alvo else "", r.efeito_beneficio if eh_alvo else "",
                                   beneficio])


class EstatisticasGerais:
    def __init__(self):
        self.zerar()

    def zerar(self):
        self.partidas = 0
        self.vitorias = 0
        self.derrotas = 0
        self.empates = 0
        self.segundos = 0
        self.terceiros = 0
        self.total_rodadas = 0

    def registrar(self, resultado, rodadas, colocacao=None):
        """Chamar uma única vez por partida concluída."""
        self.partidas += 1
        self.total_rodadas += rodadas
        if resultado == "Vitória":
            self.vitorias += 1
        elif resultado == "Empate":
            self.empates += 1
        else:
            self.derrotas += 1
        if colocacao == 2:
            self.segundos += 1
        elif colocacao == 3:
            self.terceiros += 1

    CAMPOS = ("partidas", "vitorias", "derrotas", "empates", "segundos", "terceiros", "total_rodadas")

    def para_dict(self):
        return {campo: getattr(self, campo) for campo in self.CAMPOS}

    def de_dict(self, dados):
        """Carrega números salvos. Dados ausentes, corrompidos ou inconsistentes são ignorados
        (as estatísticas ficam como estão) e a função devolve False."""
        try:
            valores = {campo: int(dados.get(campo, 0) if campo in ("segundos", "terceiros") else dados[campo])
                       for campo in self.CAMPOS}
        except (AttributeError, TypeError, KeyError, ValueError):
            return False
        soma = valores["vitorias"] + valores["derrotas"] + valores["empates"]
        if (min(valores.values()) < 0 or soma != valores["partidas"]
                or valores["segundos"] + valores["terceiros"] > valores["partidas"]):
            return False
        for campo, valor in valores.items():
            setattr(self, campo, valor)
        return True

    @property
    def media_rodadas(self):
        return self.total_rodadas / self.partidas if self.partidas else 0.0


def regras_em_texto():
    """Texto da janela «Como jogar», montado com os valores reais de config.py.
    Linhas que começam com «# » são títulos."""
    efeitos = {
        "Normal": f"anda o movimento básico, de {MOVIMENTO_MINIMO} a {MOVIMENTO_MAXIMO} posições.",
        "Pane": "o robô não anda nesta rodada.",
        "Turbo": f"anda o movimento básico e mais {ACRESCIMO_DO_EVENTO['Turbo']} posições.",
        "Super Turbo": f"anda o movimento básico e mais {ACRESCIMO_DO_EVENTO['Super Turbo']} posições.",
        "Óleo": f"o movimento básico diminui {REDUCAO_OLEO} (nunca abaixo de zero).",
        "Buraco": f"anda o movimento básico e depois recua {RECUO_BURACO} (nunca abaixo de zero).",
    }
    linhas = ["# Objetivo",
              f"Seu robô corre contra os outros dois. Vence quem alcançar a posição {LINHA_DE_CHEGADA} "
              "primeiro; se mais de um chegar na mesma rodada, é empate.",
              "# Eventos de cada rodada (sorteados para cada robô)"]
    for nome, peso in EVENTOS:
        linhas.append(f"• {nome} ({peso}%): {efeitos.get(nome, '')}")
    linhas += ["# Desafios e créditos",
               "Em cada rodada há um desafio de programação, opcional e com uma única resposta. "
               "Cada acerto vale 1 crédito; errar não tira nada. Créditos não usados ficam guardados.",
              "# Benefícios (um por rodada)",
               f"• Turbo ({creditos(CUSTO_BENEFICIO['Turbo'])}): soma {ACRESCIMO_TURBO_COMPRADO} posições, "
               "mesmo depois de uma pane.",
               f"• Escudo ({creditos(CUSTO_BENEFICIO['Escudo'])}): troca pane, óleo ou buraco por movimento "
              "normal. É gasto mesmo que não haja obstáculo.",
              f"• Foguete ({creditos(CUSTO_BENEFICIO['Foguete'])}): soma 5 posições depois do evento, mesmo com pane.",
              f"• Rebobinar ({creditos(CUSTO_BENEFICIO['Rebobinar'])}): restaura imediatamente a posição anterior "
              "do seu robô após uma rodada válida.",
              f"• Pulso ({creditos(CUSTO_BENEFICIO['Pulso'])}): impede o adversário escolhido de avançar na próxima rodada.",
               "# Código da corrida",
               "Um número inteiro repete exatamente a mesma corrida (com as mesmas ações). "
               "Deixe em branco para sortear um.",
               "# Atalhos de teclado",
               "• Enter: avança a rodada (ou inicia a corrida)",
               "• D: abre o desafio · T: compra Turbo · E: compra Escudo · N: nova partida",
               "• No desafio: 1, 2, 3 ou A, B, C escolhem; Enter confirma; Esc fecha",
               "• Setas ← e →: trocam o robô antes da largada · F1: esta ajuda"]
    return linhas
