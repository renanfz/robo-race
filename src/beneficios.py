from .config import AcaoInvalida, CUSTO_BENEFICIO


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
