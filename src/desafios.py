"""Estrutura planejada para os desafios de programação."""
"""Desafios, créditos e benefícios do jogador (sem nada de corrida ou interface)."""
from dataclasses import dataclass
from typing import Optional

from regras import AcaoInvalida, CUSTO_BENEFICIO


class Baralho:
    """Entrega as perguntas sem repetir até o banco acabar.

    Estratégia ao esgotar o banco: as perguntas são embaralhadas de novo, cuidando
    para que a primeira do novo ciclo não seja igual à última do ciclo anterior.
    """

    def __init__(self, perguntas, rng):
        self._perguntas = tuple(perguntas)
        self._rng = rng
        self._fila = []
        self._ultima = None

    def proxima(self):
        if not self._fila:
            self._fila = list(range(len(self._perguntas)))
            self._rng.shuffle(self._fila)
            if len(self._fila) > 1 and self._fila[-1] == self._ultima:
                self._fila[0], self._fila[-1] = self._fila[-1], self._fila[0]
        self._ultima = self._fila.pop()
        return self._perguntas[self._ultima]


@dataclass
class Desafio:
    """A pergunta oferecida em uma rodada. Só aceita uma resposta."""
    pergunta: object
    resposta: Optional[int] = None

    @property
    def respondido(self):
        return self.resposta is not None

    @property
    def acertou(self):
        return self.respondido and self.resposta == self.pergunta.correta

    @property
    def resultado(self):
        if not self.respondido:
            return "Não respondido"
        return "Acerto" if self.acertou else "Erro"


class Carteira:
    """Créditos, acertos e benefício equipado para a próxima rodada."""

    def __init__(self):
        self.creditos = 0
        self.acertos = 0
        self.equipado = None

    def registrar_acerto(self):
        self.acertos += 1
        self.creditos += 1

    def faltam_para(self, beneficio):
        return max(0, CUSTO_BENEFICIO[beneficio] - self.creditos)

    def comprar(self, beneficio):
        """Desconta o custo na hora. Devolve o custo pago."""
        if beneficio not in CUSTO_BENEFICIO:
            raise AcaoInvalida("Benefício desconhecido.")
        if self.equipado:
            raise AcaoInvalida(f"Já existe um benefício equipado ({self.equipado}). "
                               "Só é permitido um por rodada.")
        custo = CUSTO_BENEFICIO[beneficio]
        if self.creditos < custo:
            raise AcaoInvalida(f"Saldo insuficiente: {beneficio} custa {custo} e você tem "
                               f"{self.creditos} (faltam {custo - self.creditos}).")
        self.creditos -= custo
        self.equipado = beneficio
        return custo

    def consumir(self):
        """Usa o benefício equipado (válido só para uma rodada) e o devolve."""
        beneficio, self.equipado = self.equipado, None
        return beneficio
