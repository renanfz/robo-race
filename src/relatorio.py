import csv


def _nome(nome, jogador):
    return f"{nome} (VOCÊ)" if nome == jogador else nome


def _efeito_do_beneficio(relatorio, turno):
    if relatorio.beneficio == "Turbo":
        if turno.movimento_basico is None:
            return f"+{turno.bonus_turbo} posições extras, mesmo com a pane (sem movimento básico)."
        return (f"+{turno.bonus_turbo} posições extras, "
                f"além do movimento básico de {turno.movimento_basico}.")
    if turno.escudo.startswith("bloqueou"):
        return (f"Escudo {turno.escudo}: o evento virou movimento normal "
                f"de {turno.movimento_basico}.")
    return "Escudo consumido sem necessidade: não havia obstáculo."


def relatorio_em_texto(relatorio, jogador):
    linhas = [f"RELATÓRIO DA RODADA {relatorio.rodada:02d}",
              f"Desafio: {relatorio.desafio.lower()}. "
              f"Crédito recebido: +{relatorio.creditos_ganhos}."]
    for t in relatorio.turnos:
        linhas.append(f"{_nome(t.nome, jogador)}: {t.evento} — "
                      f"posição {t.antes} → {t.depois} ({t.variacao:+d}).")
    if relatorio.beneficio:
        turno = next(t for t in relatorio.turnos if t.nome == relatorio.robo_beneficiado)
        linhas.append(f"Destino: {relatorio.custo} crédito(s) usados em {relatorio.beneficio} "
                      f"para o robô {relatorio.robo_beneficiado}.")
        linhas.append(f"Efeito do benefício: {_efeito_do_beneficio(relatorio, turno)}")
    else:
        linhas.append("Destino: nenhum crédito usado (sem benefício nesta rodada).")
    linhas.append(f"Saldo: {relatorio.saldo_inicial} inicial + {relatorio.creditos_ganhos} ganho "
                  f"- {relatorio.custo} gastos = {relatorio.saldo_final} créditos guardados.")
    linhas.append("Créditos não utilizados ficam guardados para as próximas rodadas.")
    if relatorio.resultado:
        linhas.append(f"RESULTADO FINAL: {relatorio.resultado}. {relatorio.descricao_resultado}")
    return "\n".join(linhas)


def historico_em_texto(partida):
    cabecalho = ["HISTÓRICO DA PARTIDA — ROBORACE",
                 f"Jogador: robô {partida.jogador}",
                 f"Semente: {partida.semente}",
                 f"Rodadas jogadas: {partida.rodada}"]
    if partida.finalizada:
        cabecalho.append(f"Resultado final: {partida.resultado}. {partida.descricao_resultado}")
    else:
        cabecalho.append("Resultado final: corrida em andamento.")
    if not partida.relatorios:
        return "\n".join(cabecalho) + "\n\nNenhuma rodada jogada ainda."
    corpo = [relatorio_em_texto(r, partida.jogador) for r in partida.relatorios]
    return "\n".join(cabecalho) + "\n\n" + "\n\n".join(corpo)


def exportar_txt(partida, caminho):
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(historico_em_texto(partida) + "\n")


CABECALHO_CSV = ["rodada", "robo", "eh_jogador", "evento", "evento_aplicado", "movimento_basico",
                 "posicao_anterior", "posicao_atual", "variacao", "beneficio_aplicado"]


def exportar_csv(partida, caminho):
    """Uma linha por robô em cada rodada. Separador ';' e BOM para abrir direto no Excel em português."""
    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(CABECALHO_CSV)
        for r in partida.relatorios:
            for t in r.turnos:
                eh_jogador = t.nome == partida.jogador
                beneficio = (r.beneficio or "Nenhum") if eh_jogador else "Nenhum"
                escritor.writerow([r.rodada, t.nome, "sim" if eh_jogador else "não", t.evento,
                                   t.evento_efetivo,
                                   "" if t.movimento_basico is None else t.movimento_basico,
                                   t.antes, t.depois, t.variacao, beneficio])


class EstatisticasGerais:
    def __init__(self):
        self.zerar()

    def zerar(self):
        self.partidas = 0
        self.vitorias = 0
        self.derrotas = 0
        self.empates = 0
        self.total_rodadas = 0

    def registrar(self, resultado, rodadas):
        """Chamar uma única vez por partida concluída."""
        self.partidas += 1
        self.total_rodadas += rodadas
        if resultado == "Vitória":
            self.vitorias += 1
        elif resultado == "Empate":
            self.empates += 1
        else:
            self.derrotas += 1

    @property
    def media_rodadas(self):
        return self.total_rodadas / self.partidas if self.partidas else 0.0
