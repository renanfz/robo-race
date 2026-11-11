"""Tema visual do RoboRace: cores, tamanhos de texto, escolha de fonte e checagem de contraste.

Este módulo não importa o Tkinter no topo, para que o contraste possa ser testado em qualquer
máquina (inclusive sem tela).

Regra de uso das cores neste tema escuro:
  * COR_* de "texto" (COR_TEXTO, COR_MUDO, COR_ACENTO_TEXTO, CORES_RESULTADO_TEXTO...) são claras e
    servem para escrever sobre COR_PAGINA, COR_CARTAO, COR_BLOCO ou os fundos dos selos;
  * CORES_RESULTADO e ESTILOS_BOTAO são de preenchimento: o texto por cima delas é sempre branco.
"""

# Desafio 05: tamanhos de texto selecionáveis (pontos).
TAMANHOS_DE_TEXTO = {"Pequeno": 11, "Médio": 12, "Grande": 14, "Muito grande": 17}
TAMANHO_INICIAL = "Médio"

# Fontes em ordem de preferência. A primeira instalada na máquina é usada.
FAMILIAS_PREFERIDAS = ("Segoe UI", "Roboto", "SF Pro Text", "Helvetica Neue", "Ubuntu", "DejaVu Sans")

# ----- superfícies -----
COR_PAGINA = "#0B1120"
COR_CARTAO = "#111827"
COR_BLOCO = "#1F2937"
COR_BORDA = "#334155"
COR_BRANCO = "#FFFFFF"

# ----- textos -----
COR_TEXTO = "#F8FAFC"
COR_MUDO = "#CBD5E1"
COR_ACENTO = "#4F46E5"           # preenchimento e contornos (não use como texto)
COR_ACENTO_CLARO = "#211D4D"     # fundo de itens selecionados
COR_ACENTO_TEXTO = "#A5B4FC"     # texto de destaque sobre fundos escuros
COR_ACERTO_TEXTO = "#4ADE80"
COR_ERRO = "#B91C1C"

# ----- detalhes de desenho (antes espalhados como cores soltas) -----
COR_SUPERFICIE_DESABILITADA = "#273449"
COR_TRILHO = "#475569"
COR_TRILHO_BORDA = "#94A3B8"
COR_LINHA_SUAVE = "#64748B"
COR_QUADRICULA_CLARA = "#E2E8F0"
COR_BORDA_PAINEL_FINAL = "#3F3C8F"
COR_BORDA_FAIXA_FINAL = "#3B3580"

# Pares (fundo, texto) dos selos e avisos: sempre acompanhados de um rótulo em texto.
SELO_SUCESSO = ("#123D2A", "#BBF7D0")
SELO_ERRO = ("#451A1A", "#FECACA")
SELO_ALERTA = ("#422006", "#FDE68A")
SELO_NEUTRO = ("#273449", "#E2E8F0")
SELO_ACENTO = (COR_ACENTO_CLARO, "#C7D2FE")

# Resultado da corrida: fundo (texto branco por cima) e cor própria para escrever sobre fundo escuro.
CORES_RESULTADO = {"Vitória": "#15803D", "Derrota": "#B91C1C", "Empate": "#A16207"}
CORES_RESULTADO_TEXTO = {"Vitória": "#4ADE80", "Derrota": "#F87171", "Empate": "#FBBF24"}

# Botões preenchidos: (normal, ao passar o mouse, ao pressionar). O texto é sempre branco.
ESTILOS_BOTAO = {
    "principal": ("#4F46E5", "#4338CA", "#3730A3"),
    "sucesso": ("#15803D", "#166534", "#14532D"),
    "neutro": ("#334155", "#1E293B", "#0F172A"),
    "perigo": ("#B91C1C", "#991B1B", "#7F1D1D"),
}
COR_BOTAO_DESABILITADO = (COR_SUPERFICIE_DESABILITADA, COR_MUDO)  # (preenchimento, texto)
TIPOS_ROTULO = {"aviso": SELO_ACENTO, "sucesso": SELO_SUCESSO, "erro": SELO_ERRO,
                "alerta": SELO_ALERTA, "neutro": SELO_NEUTRO}


def escolher_familia(raiz):
    """Primeira família de FAMILIAS_PREFERIDAS instalada; senão a fonte padrão do Tk."""
    import tkinter.font as tkfont
    instaladas = set(tkfont.families(raiz))
    padrao = tkfont.nametofont("TkDefaultFont").actual("family")
    return next((f for f in FAMILIAS_PREFERIDAS if f in instaladas), padrao)


def clarear(cor, fator=0.45):
    """Mistura uma cor #RRGGBB com branco (para escrever com a cor de um robô sobre fundo escuro)."""
    r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(c + (255 - c) * fator) for c in (r, g, b))
    return "#{:02X}{:02X}{:02X}".format(r, g, b)


def luminancia(cor):
    r, g, b = (int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(cor_a, cor_b):
    """Razão de contraste WCAG entre duas cores #RRGGBB (de 1 a 21)."""
    mais, menos = sorted((luminancia(cor_a), luminancia(cor_b)), reverse=True)
    return (mais + 0.05) / (menos + 0.05)


CONTRASTE_MINIMO = 4.5


def pares_de_texto(robos):
    """Todos os pares (descrição, texto, fundo) usados para escrever na interface."""
    pares = [
        ("texto na página", COR_TEXTO, COR_PAGINA), ("texto no cartão", COR_TEXTO, COR_CARTAO),
        ("texto no bloco", COR_TEXTO, COR_BLOCO), ("texto mudo na página", COR_MUDO, COR_PAGINA),
        ("texto mudo no cartão", COR_MUDO, COR_CARTAO), ("texto mudo no bloco", COR_MUDO, COR_BLOCO),
        ("texto em item selecionado", COR_TEXTO, COR_ACENTO_CLARO),
        ("destaque no item selecionado", COR_ACENTO_TEXTO, COR_ACENTO_CLARO),
        ("destaque no bloco (títulos do relatório)", COR_ACENTO_TEXTO, COR_BLOCO),
        ("«Chegou» na pista", COR_ACERTO_TEXTO, COR_BLOCO),
        ("«Chegou» na pista (linha do jogador)", COR_ACERTO_TEXTO, COR_ACENTO_CLARO),
        ("botão desabilitado", COR_BOTAO_DESABILITADO[1], COR_BOTAO_DESABILITADO[0]),
    ]
    for nome, (fundo, texto) in (("sucesso", SELO_SUCESSO), ("erro", SELO_ERRO), ("alerta", SELO_ALERTA),
                                  ("neutro", SELO_NEUTRO), ("acento", SELO_ACENTO)):
        pares.append((f"selo {nome}", texto, fundo))
    for nome, cor in CORES_RESULTADO_TEXTO.items():
        pares.append((f"«{nome}» no relatório", cor, COR_BLOCO))
    for nome, cor in CORES_RESULTADO.items():
        pares.append((f"faixa de resultado «{nome}»", COR_BRANCO, cor))
    pares.append(("faixa de erro", COR_BRANCO, COR_ERRO))
    for nome, cor in robos.items():
        pares.append((f"nome do robô {nome} no relatório", clarear(cor), COR_BLOCO))
    for estilo, (normal, sobre, apertado) in ESTILOS_BOTAO.items():
        for estado, fundo in (("normal", normal), ("sobre", sobre), ("apertado", apertado)):
            pares.append((f"botão {estilo} ({estado})", COR_BRANCO, fundo))
    return pares
