"""Perguntas e desafios da rodada (sem nada de corrida, créditos ou interface)."""
from dataclasses import dataclass
from typing import Optional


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
