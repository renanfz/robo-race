CHEGADA = 30
MOVIMENTO_MIN = 1
MOVIMENTO_MAX = 3

ROBOS = ["Azul", "Vermelho", "Verde"]

BONUS_EVENTO_TURBO = 3
BONUS_EVENTO_SUPER_TURBO = 6
PENALIDADE_OLEO = 2
RECUO_BURACO = 3

BONUS_BENEFICIO_TURBO = 3
CUSTO_TURBO = 2
CUSTO_ESCUDO = 1

EVENTOS = [
    {"nome": "Normal", "probabilidade": 50, "efeito": "normal"},
    {"nome": "Pane", "probabilidade": 10, "efeito": "pane"},
    {"nome": "Turbo", "probabilidade": 15, "efeito": "turbo"},
    {"nome": "Super Turbo", "probabilidade": 5, "efeito": "super_turbo"},
    {"nome": "Óleo", "probabilidade": 10, "efeito": "oleo"},
    {"nome": "Buraco", "probabilidade": 10, "efeito": "buraco"},
]

total_probabilidades = 0
for evento in EVENTOS:
    total_probabilidades += evento["probabilidade"]

if total_probabilidades != 100:
    raise ValueError("As probabilidades dos eventos devem somar 100.")
