"""Lógica da partida: robôs, rodadas, eventos, benefícios, chegada e relatórios.

Ordem de aplicação em cada rodada (justificativa em docs/1_modelagem_e_regras.md):
  1. o benefício equipado é retirado da carteira (vale só para esta rodada);
  2. cada robô, na ordem de ROBOS, sorteia o evento e, exceto na pane, o movimento;
  3. o Escudo (só do jogador) troca pane, óleo ou buraco por movimento normal;
  4. o evento age sobre a posição, com piso em zero;
  5. o Turbo comprado (só do jogador) soma +3, mesmo depois de uma pane;
  6. só depois de todos os robôs é que se verifica quem alcançou a chegada.
"""
import random
from dataclasses import dataclass, field
from typing import Optional

from beneficios import Carteira
from desafios import Baralho, Desafio
from perguntas import PERGUNTAS
from config import (ACRESCIMO_TURBO_COMPRADO, CUSTO_BENEFICIO, LINHA_DE_CHEGADA,
                    OBSTACULOS, ROBOS, AcaoInvalida, aplicar_evento, sortear_evento,
                    sortear_movimento)


def gerar_semente():
    return random.SystemRandom().randrange(1, 1_000_000)


@dataclass
class Robo:
    nome: str
    posicao: int = 0


@dataclass
class TurnoRobo:
    """O que aconteceu com um robô em uma rodada."""
    nome: str
    evento: str                      # evento sorteado
    movimento_basico: Optional[int]  # None quando a pane impediu o sorteio
    evento_efetivo: str              # evento aplicado (difere do sorteado se o Escudo agiu)
    antes: int
    depois: int
    bonus_turbo: int = 0
    escudo: Optional[str] = None     # texto sobre o Escudo, só para o robô beneficiado
    impedido: bool = False

    @property
    def variacao(self):
        return self.depois - self.antes


@dataclass
class Relatorio:
    rodada: int
    desafio: str                     # Acerto, Erro ou Não respondido
    creditos_ganhos: int
    beneficio: Optional[str]
    custo: int
    robo_beneficiado: Optional[str]
    saldo_inicial: int
    saldo_final: int
    turnos: list = field(default_factory=list)
    resultado: Optional[str] = None  # Vitória, Derrota ou Empate (só na última rodada)
    descricao_resultado: str = ""
    efeito_beneficio: str = ""
    robo_afetado: Optional[str] = None

    @property
    def saldo_confere(self):
        return self.saldo_inicial + self.creditos_ganhos - self.custo == self.saldo_final


class Partida:
    def __init__(self, jogador, semente=None, perguntas=PERGUNTAS, rng=None, apelido=None):
        if jogador not in ROBOS:
            raise AcaoInvalida("Escolha um dos robôs disponíveis antes da largada.")
        self.jogador = jogador
        # Nome de exibição do robô do jogador (opcional).
        self.apelido = (apelido or "").strip() or None
        self.temas_errados = []
        self.semente = semente if semente is not None else gerar_semente()
        # Fluxos separados: as perguntas não mexem na sequência dos sorteios da corrida.
        self._rng = rng or random.Random(self.semente)
        self._baralho = Baralho(perguntas, random.Random(f"perguntas-{self.semente}"))
        self.robos = [Robo(nome) for nome in ROBOS]
        self.carteira = Carteira()
        self.rodada = 0
        self.relatorios = []
        self.finalizada = False
        self.resultado = None
        self.descricao_resultado = ""
        self._pulso_alvo = None
        self._efeito_rebobinar = None
        self._rebobinar_pendente = False
        self._preparar_rodada()

    # ----- preparação da rodada (desafio, saldo inicial) -----
    def _preparar_rodada(self):
        self.desafio = Desafio(self._baralho.proxima())
        self._saldo_inicial = self.carteira.creditos
        self._ganhos = 0
        self._custo = 0

    def _exigir_em_andamento(self):
        if self.finalizada:
            raise AcaoInvalida("A corrida já terminou. Inicie uma nova partida.")

    def responder(self, alternativa):
        """Registra a resposta do jogador (uma por rodada). Devolve True se acertou."""
        self._exigir_em_andamento()
        if self.desafio.respondido:
            raise AcaoInvalida("O desafio desta rodada já foi respondido.")
        if alternativa not in range(len(self.desafio.pergunta.alternativas)):
            raise AcaoInvalida("Escolha uma das alternativas.")
        self.desafio.resposta = alternativa
        if self.desafio.acertou:
            self.carteira.registrar_acerto()
            self._ganhos += 1
        else:
            self.temas_errados.append(self.desafio.pergunta.tema)
        return self.desafio.acertou

    def comprar(self, beneficio, alvo=None):
        self._exigir_em_andamento()
        if beneficio == "Rebobinar":
            if self.carteira.equipado or self._rebobinar_pendente:
                atual = self.carteira.equipado or "Rebobinar"
                raise AcaoInvalida(f"Já existe um benefício utilizado ou equipado ({atual}). Só é permitido um por rodada.")
            if not self.relatorios or not self.relatorios[-1].turnos:
                raise AcaoInvalida("Ainda não existe uma rodada válida para rebobinar.")
            turno = next(t for t in self.relatorios[-1].turnos if t.nome == self.jogador)
            antes, restaurada = turno.depois, turno.antes
            custo = self.carteira.comprar(beneficio)
            self._custo += custo
            self._efeito_rebobinar = (antes, restaurada)
            self._robo_rebobinado = self.jogador
            self._rebobinar_pendente = True
            self.robos[[r.nome for r in self.robos].index(self.jogador)].posicao = restaurada
            return
        if beneficio == "Pulso":
            adversarios = [r.nome for r in self.robos if r.nome != self.jogador]
            if alvo not in adversarios:
                raise AcaoInvalida("Escolha um dos dois adversários para o Pulso.")
        custo = self.carteira.comprar(beneficio)
        if beneficio == "Pulso":
            self.carteira.alvo_pulso = alvo
        self._custo += custo

    # ----- rodada -----
    def _mover(self, robo, beneficio, pulso_alvo=None):
        antes = robo.posicao
        if beneficio == "Pulso" and robo.nome == pulso_alvo:
            return TurnoRobo(robo.nome, "Não sorteado (Pulso)", None, "Não aplicado", antes, antes,
                             impedido=True)
        evento = sortear_evento(self._rng)
        movimento = None if evento == "Pane" else sortear_movimento(self._rng)
        efetivo, escudo = evento, None
        if beneficio == "Escudo":
            if evento in OBSTACULOS:
                efetivo, escudo = "Normal", f"bloqueou {evento}"
                if movimento is None:  # a pane não tinha sorteado o movimento básico
                    movimento = sortear_movimento(self._rng)
            else:
                escudo = "consumido sem obstáculo"
        depois = aplicar_evento(antes, efetivo, movimento)
        bonus = (ACRESCIMO_TURBO_COMPRADO if beneficio == "Turbo" else 5 if beneficio == "Foguete" else 0)
        robo.posicao = depois + bonus
        return TurnoRobo(robo.nome, evento, movimento, efetivo, antes, robo.posicao, bonus, escudo)

    def jogar_rodada(self):
        self._exigir_em_andamento()
        beneficio = self.carteira.consumir()
        pulso_alvo = self.carteira.alvo_pulso if beneficio == "Pulso" else None
        self.carteira.alvo_pulso = None
        self.rodada += 1
        turnos = [self._mover(robo, beneficio if robo.nome == self.jogador else
                              "Pulso" if robo.nome == pulso_alvo else None, pulso_alvo)
                  for robo in self.robos]
        chegaram = [r.nome for r in self.robos if r.posicao >= LINHA_DE_CHEGADA]
        if chegaram:
            self.finalizada = True
            self._definir_resultado(chegaram)
        efeito = ""
        afetado = self.jogador if beneficio else None
        if beneficio is None and self._efeito_rebobinar:
            a, b = self._efeito_rebobinar
            efeito = f"posição {a} restaurada para {b}"
            afetado = self._robo_rebobinado
            self._efeito_rebobinar = None
        if beneficio == "Rebobinar" and self._efeito_rebobinar:
            a, b = self._efeito_rebobinar
            efeito = f"posição {a} restaurada para {b}"
            afetado = self._robo_rebobinado
            self._efeito_rebobinar = None
        elif beneficio == "Pulso":
            efeito, afetado = "movimento impedido na próxima rodada", pulso_alvo
        elif beneficio in ("Turbo", "Foguete"):
            efeito = f"+{3 if beneficio == 'Turbo' else 5} posições após o evento"
        elif beneficio == "Escudo":
            efeito = "eventos Pane, Óleo e Buraco convertidos em movimento normal"
        beneficio_relatorio = beneficio or ("Rebobinar" if self._rebobinar_pendente else None)
        if self._rebobinar_pendente:
            self._rebobinar_pendente = False
        relatorio = Relatorio(
            rodada=self.rodada, desafio=self.desafio.resultado, creditos_ganhos=self._ganhos,
            beneficio=beneficio_relatorio, custo=self._custo,
            robo_beneficiado=(afetado if beneficio == "Pulso" else self.jogador if beneficio_relatorio else None),
            saldo_inicial=self._saldo_inicial, saldo_final=self.carteira.creditos,
            turnos=turnos, resultado=self.resultado, descricao_resultado=self.descricao_resultado,
            efeito_beneficio=efeito, robo_afetado=afetado)
        self.relatorios.append(relatorio)
        if not self.finalizada:
            self._preparar_rodada()
        return relatorio

    def nome_de(self, nome):
        """Nome para mostrar: o apelido, se o jogador deu um ao seu robô."""
        return self.apelido if (nome == self.jogador and self.apelido) else nome

    def _definir_resultado(self, chegaram):
        exibidos = [self.nome_de(n) for n in chegaram]
        nomes = " e ".join(exibidos) if len(exibidos) < 3 else ", ".join(exibidos[:-1]) + " e " + exibidos[-1]
        if self.jogador in chegaram:
            if len(chegaram) > 1:
                self.resultado = "Empate"
                self.descricao_resultado = f"Empate entre {nomes}: chegaram na mesma rodada."
            else:
                self.resultado = "Vitória"
                self.descricao_resultado = f"{self.nome_de(self.jogador)} foi o único a chegar."
        else:
            self.resultado = "Derrota"
            if len(chegaram) > 1:
                self.descricao_resultado = f"{nomes} empataram na chegada; seu robô não chegou."
            else:
                self.descricao_resultado = f"{nomes} chegou primeiro."

    # ----- consultas para a interface -----
    def lideres(self):
        """Robôs com a maior posição (vários em caso de igualdade)."""
        maior = max(r.posicao for r in self.robos)
        return [r for r in self.robos if r.posicao == maior]

    def posicao_de(self, nome):
        return next(r.posicao for r in self.robos if r.nome == nome)
