"""Créditos do jogador e o benefício equipado para a próxima rodada."""
from config import AcaoInvalida, CUSTO_BENEFICIO, creditos


class Carteira:
    """Créditos, acertos e benefício equipado para a próxima rodada."""

    def __init__(self):
        self.creditos = 0
        self.acertos = 0
        self.equipado = None
        self.alvo_pulso = None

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
            falta = custo - self.creditos
            raise AcaoInvalida(f"Saldo insuficiente: {beneficio} custa {creditos(custo)} e você tem "
                               f"{creditos(self.creditos)} ({'falta' if falta == 1 else 'faltam'} {falta}).")
        self.creditos -= custo
        self.equipado = beneficio
        return custo

    def consumir(self):
        """Usa o benefício equipado (válido só para uma rodada) e o devolve."""
        beneficio, self.equipado = self.equipado, None
        return beneficio
