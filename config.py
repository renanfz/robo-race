class AcaoInvalida(Exception):
    pass


LINHA_DE_CHEGADA = 30
MOVIMENTO_MINIMO = 1
MOVIMENTO_MAXIMO = 3

# Para incluir um robô novo basta acrescentar uma linha aqui (nome -> cor).
ROBOS = {"Azul": "#2563EB", "Vermelho": "#DC2626", "Verde": "#16A34A"}

# Evento e probabilidade em %. A soma precisa ser 100.
EVENTOS = (
    ("Normal", 50),
    ("Pane", 10),
    ("Turbo", 15),
    ("Super Turbo", 5),
    ("Óleo", 10),
    ("Buraco", 10),
)
assert sum(peso for _, peso in EVENTOS) == 100

OBSTACULOS = ("Pane", "Óleo", "Buraco")
ACRESCIMO_DO_EVENTO = {"Turbo": 3, "Super Turbo": 6}
REDUCAO_OLEO = 2
RECUO_BURACO = 3

# Benefícios comprados com créditos (diferentes do evento Turbo, que é sorteado).
CUSTO_BENEFICIO = {"Turbo": 2, "Escudo": 1, "Foguete": 3, "Rebobinar": 4, "Pulso": 3}
ACRESCIMO_TURBO_COMPRADO = 3


def plural(n, singular, plural_):
    """«1 crédito», «2 créditos», «0 créditos»."""
    return f"{n} {singular if n == 1 else plural_}"


def creditos(n):
    return plural(n, "crédito", "créditos")


def sortear_evento(rng):
    sorteio = rng.random() * 100
    acumulado = 0
    for nome, peso in EVENTOS:
        acumulado += peso
        if sorteio < acumulado:
            return nome
    return EVENTOS[-1][0]


def sortear_movimento(rng):
    return rng.randint(MOVIMENTO_MINIMO, MOVIMENTO_MAXIMO)


def aplicar_evento(posicao, evento, movimento):
    # Na pane o movimento básico não foi sorteado (None).
    if evento == "Pane":
        return posicao
    if evento == "Óleo":
        movimento = max(0, movimento - REDUCAO_OLEO)
    else:
        movimento += ACRESCIMO_DO_EVENTO.get(evento, 0)
    nova = posicao + movimento
    if evento == "Buraco":
        nova -= RECUO_BURACO
    return max(0, nova)  # a posição nunca é negativa


def jogada_basica(rng, posicao):
    # A pane não sorteia o movimento: mantém a ordem dos sorteios igual em todo o
    # programa, o que permite reproduzir uma partida pela semente.
    evento = sortear_evento(rng)
    movimento = None if evento == "Pane" else sortear_movimento(rng)
    return evento, movimento, aplicar_evento(posicao, evento, movimento)
