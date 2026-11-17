"""Interface gráfica do SpeedPulse (Tkinter com widgets ttk).

A interface só mostra o estado de Partida e repassa as ações do jogador; nenhuma regra do jogo é
decidida aqui. Organização dos módulos de interface:
  tema.py      cores, tamanhos de texto, escolha de fonte e checagem de contraste
  widgets.py   botões, cartões, rótulos e campos desenhados à mão (Canvas)
  dialogos.py  desafio da rodada e janela «Como jogar»
  interface.py a janela principal (este arquivo)
"""
import os
import random
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import persistencia
import relatorio as exportacao
import sons
from config import (ACRESCIMO_TURBO_COMPRADO, CUSTO_BENEFICIO, LINHA_DE_CHEGADA, OBSTACULOS, ROBOS,
                    AcaoInvalida, creditos)
from corrida import Partida
from dialogos import DialogoDesafio, JanelaAjuda, posicionar
from janelas import sem_bordas
from relatorio import EstatisticasGerais, colocacao_final, recompensa_moedas_vitoria
from tema import (CORES_RESULTADO, CORES_RESULTADO_TEXTO, COR_ACENTO, COR_ACENTO_CLARO,
                   COR_ACENTO_TEXTO, COR_ACERTO_TEXTO, COR_BLOCO, COR_BORDA, COR_BRANCO, COR_CARTAO,
                   COR_ERRO, COR_LINHA_SUAVE,
                   COR_MUDO, COR_PAGINA, COR_QUADRICULA_CLARA, COR_SUPERFICIE_DESABILITADA,
                   COR_TEXTO, COR_TRILHO, COR_TRILHO_BORDA, SELO_ACENTO, SELO_ALERTA, SELO_ERRO,
                   SELO_NEUTRO, SELO_SUCESSO, TAMANHOS_DE_TEXTO, TAMANHO_INICIAL, clarear,
                   escolher_familia)
from widgets import (AreaRolavel, BotaoRedondo, BotaoSom, CampoArredondado, CartaoRedondo, CartaoRobo, Icone,
                     RotuloRedondo, desenhar_robo, retangulo_arredondado)

LARGURA_MINIMA = 460        # abaixo disso a página rola na horizontal em vez de cortar controles
LIMITE_DUAS_COLUNAS = 1080  # a partir daqui o painel vai para uma segunda coluna
ESPACO_LATERAL = 76         # margens somadas dos cartões, descontadas da largura dos textos
TEMPO_AVISO_MS = 9000       # avisos comuns somem sozinhos; erros ficam
QUADROS_ANIMACAO = 14
INTERVALO_ANIMACAO_MS = 30
DURACAO_PARTICULAS_MS = 450
TURBOS = ("Turbo", "Super Turbo")
CORES_PARTICULAS = {"turbo": ("#FBBF24", "#F97316", "#FDE68A"), "pane": ("#94A3B8", "#64748B", "#F87171")}
ROTULOS_PAINEL = {"Semente usada": "Código da corrida"}
# Vitória do jogador e vitória de um robô do computador (Derrota) têm som; o Empate não tem.
SONS_DO_RESULTADO = {"Vitória": "vitoria", "Derrota": "derrota"}

DESCRICAO_BENEFICIOS = {
    "Turbo": f"Soma {ACRESCIMO_TURBO_COMPRADO} posições ao seu robô depois do evento, mesmo se houver pane.",
    "Escudo": "Troca pane, óleo ou buraco por movimento normal e é gasto mesmo sem obstáculo.",
    "Foguete": "Soma 5 posições depois do evento, mesmo se houver pane.",
    "Rebobinar": "Restaura a posição anterior do seu robô na rodada passada.",
    "Pulso": "Impede um adversário escolhido de avançar na próxima rodada.",
}

ARQUIVOS_ICONES_BENEFICIOS = {
    "Turbo": "nitro.png",
    "Escudo": "shield.png",
    "Foguete": "rocket.png",
    "Rebobinar": "time.png",
    "Pulso": "pulse.png",
}


class RoboRaceApp:
    def __init__(self, raiz, persistir=False, iniciar_maximizada=False):
        self.raiz = raiz
        self.partida = None
        self.dialogo = None
        self.botoes_beneficio, self.status_beneficio = {}, {}
        self.canvas_loja = None
        self.conteudo_loja = None
        self.barra_loja = None
        self.cartoes_beneficio = {}
        self._ultima_posicao_card_pulso = None
        self._animacao_pulso = None
        self.janela_loja = None
        self._foco_antes_loja = None
        self._partida_recompensada = None
        self._recompensa_da_partida = None
        self._imagens_beneficio = {}
        self._ajuda = None
        self.nome_personalizado = ""
        self._popups_navegacao = {}
        self._corpos_popups_navegacao = {}
        self.moedas_vitoria = 0  # separado dos créditos temporários das partidas
        self.var_moedas_vitoria = tk.StringVar(master=raiz, value="0")
        self.redimensionaveis = []
        self._rotulos_com_quebra = []
        self._quebras = {}
        self._altura_pista = None
        self._modo = None
        self._preparacao_visivel = True
        self._anim = None          # posições (decimais) mostradas durante a animação da pista
        self._id_anim = None
        self._geo = {}             # nome -> (x_ini, x_fim, meio, raio) da última pista desenhada
        self._id_aviso = None
        # Persistência (só quando pedida: o main.py liga; os testes não mexem no disco)
        self._persistir = persistir
        dados = persistencia.carregar() if persistir else {}
        try:
            saldo_vitorias = max(0, int(dados.get("moedas_vitoria", 0)))
        except (AttributeError, TypeError, ValueError):
            saldo_vitorias = 0
        self.moedas_vitoria = saldo_vitorias
        self.var_moedas_vitoria.set(str(saldo_vitorias))
        self.estatisticas = EstatisticasGerais()
        self.estatisticas.de_dict(dados.get("estatisticas"))
        tamanho = dados.get("tamanho_texto")
        audio = dados.get("audio_ativo")
        self.audio_ativo = audio if isinstance(audio, bool) else True
        sons.definir_ativo(self.audio_ativo)
        raiz.title("SpeedPulse — corrida e desafios de programação")
        if iniciar_maximizada:
            raiz.geometry(f"{raiz.winfo_screenwidth()}x{raiz.winfo_screenheight()}+0+0")
        else:
            raiz.geometry(f"1100x{min(900, raiz.winfo_screenheight() - 80)}")
        raiz.minsize(480, 360)
        raiz.configure(bg=COR_PAGINA)
        self._preparar_fontes()
        self._montar()
        sem_bordas(raiz)
        self.aplicar_tamanho(tamanho if tamanho in TAMANHOS_DE_TEXTO else TAMANHO_INICIAL)
        raiz.bind("<Return>", self.avancar)
        raiz.bind("<KP_Enter>", self.avancar)
        self._ligar_atalhos()
        if persistir:
            raiz.protocol("WM_DELETE_WINDOW", self.fechar_app)
        self.atualizar()
    def _preparar_fontes(self):
        self._fontes_do_sistema = [tkfont.nametofont(n) for n in (
            "TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont")]
        familia = escolher_familia(self.raiz)  # primeira instalada de FAMILIAS_PREFERIDAS
        for fonte in self._fontes_do_sistema:
            fonte.configure(family=familia)
        self.fonte_texto = tkfont.nametofont("TkTextFont")
        self.fonte_negrito = tkfont.Font(family=familia, weight="bold")
        self.fonte_cartao = tkfont.Font(family=familia, weight="bold")     # títulos dos cartões
        self.fonte_titulo = tkfont.Font(family=familia, weight="bold")     # nome do jogo
        self.fonte_principal = tkfont.Font(family=familia, weight="bold")  # botão principal
        self.fonte_numero = tkfont.Font(family=familia, weight="bold")     # números dos indicadores
        self.fonte_valor = tkfont.Font(family=familia, weight="bold")      # valores em texto
        self.fonte_pequena = tkfont.Font(family=familia)                   # rótulos secundários
        self.fonte_selo = tkfont.Font(family=familia, weight="bold")       # selos e etiquetas
        self._montar_estilos()
        self.seta = self._criar_seta()

    def _criar_seta(self, lado=14):
        imagem = tk.PhotoImage(master=self.raiz, width=lado, height=lado)
        meio = (lado - 1) / 2
        for y in range(lado):
            comprimento = int((lado - 5) * (1 - abs(y - meio) / (meio + 0.5)))
            if comprimento > 0:
                imagem.put(COR_BRANCO, to=(2, y, 2 + comprimento, y + 1))
        return imagem

    def _montar_estilos(self):
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        # Superfícies e textos
        estilo.configure("TFrame", background=COR_CARTAO)
        estilo.configure("Pagina.TFrame", background=COR_PAGINA)
        estilo.configure("TLabel", background=COR_CARTAO, foreground=COR_TEXTO)
        estilo.configure("Pagina.TLabel", background=COR_PAGINA, foreground=COR_MUDO)
        estilo.configure("Campo.TLabel", foreground=COR_MUDO)
        estilo.configure("Negrito.TLabel", font=self.fonte_negrito)
        estilo.configure("CartaoTitulo.TLabel", font=self.fonte_cartao, foreground=COR_TEXTO)
        # Os cartões da loja usam COR_BLOCO; estilos globais de TLabel pintavam pequenos
        # retângulos COR_CARTAO atrás de cada linha de texto.
        estilo.configure("LojaTitulo.TLabel", background=COR_BLOCO, foreground=COR_TEXTO,
                         font=self.fonte_cartao)
        estilo.configure("LojaNegrito.TLabel", background=COR_BLOCO, foreground=COR_TEXTO,
                         font=self.fonte_negrito)
        estilo.configure("LojaCampo.TLabel", background=COR_BLOCO, foreground=COR_MUDO)
        estilo.configure("Titulo.TLabel", font=self.fonte_titulo, background=COR_PAGINA,
                         foreground=COR_TEXTO)
        # Campos de entrada
        campo = dict(fieldbackground=COR_BLOCO, bordercolor=COR_BORDA, lightcolor=COR_BORDA,
                     darkcolor=COR_BORDA, foreground=COR_TEXTO, padding=6)
        estilo.configure("TEntry", **campo)
        estilo.map("TEntry", bordercolor=[("focus", COR_ACENTO)], lightcolor=[("focus", COR_ACENTO)],
                   darkcolor=[("focus", COR_ACENTO)], fieldbackground=[("disabled", COR_SUPERFICIE_DESABILITADA)],
                   foreground=[("disabled", COR_MUDO)])
        # A borda quem desenha é a moldura arredondada; o campo interno fica sem contorno próprio.
        estilo.configure("CampoInterno.TEntry", background=COR_BLOCO, fieldbackground=COR_BLOCO,
                         foreground=COR_TEXTO, borderwidth=0, bordercolor=COR_BLOCO,
                         lightcolor=COR_BLOCO, darkcolor=COR_BLOCO, relief="flat", padding=0)
        estilo.map("CampoInterno.TEntry", fieldbackground=[("disabled", COR_SUPERFICIE_DESABILITADA)],
                   foreground=[("disabled", COR_MUDO)],
                   bordercolor=[("focus", COR_BLOCO)], lightcolor=[("focus", COR_BLOCO)],
                   darkcolor=[("focus", COR_BLOCO)])
        # Bordas, brilho e fundo da seta na mesma cor do campo: a seta deixa de parecer um
        # segundo bloco e a linha vertical entre ela e o texto desaparece.
        estilo.configure("CampoInterno.TCombobox", background=COR_BLOCO, arrowcolor=COR_TEXTO,
                         fieldbackground=COR_BLOCO, foreground=COR_TEXTO, borderwidth=0,
                         bordercolor=COR_BLOCO, lightcolor=COR_BLOCO, darkcolor=COR_BLOCO,
                         relief="flat", padding=0)
        estilo.layout("CampoInterno.TCombobox", [
            ("Combobox.field", {"sticky": "nswe", "children": [
                ("Combobox.padding", {"sticky": "nswe", "children": [
                    ("Combobox.textarea", {"sticky": "nswe"})
                ]}),
                ("Combobox.downarrow", {"side": "right", "sticky": "ns"})
            ]})
        ])
        estilo.map("CampoInterno.TCombobox", fieldbackground=[("readonly", COR_BLOCO)],
                   selectbackground=[("readonly", COR_BLOCO)], selectforeground=[("readonly", COR_TEXTO)],
                   background=[("active", COR_BLOCO), ("pressed", COR_BLOCO), ("readonly", COR_BLOCO)],
                   bordercolor=[("focus", COR_BLOCO), ("active", COR_BLOCO), ("pressed", COR_BLOCO)],
                   lightcolor=[("focus", COR_BLOCO), ("active", COR_BLOCO), ("pressed", COR_BLOCO)],
                   darkcolor=[("focus", COR_BLOCO), ("active", COR_BLOCO), ("pressed", COR_BLOCO)])
        estilo.configure("TCombobox", background=COR_BLOCO, arrowcolor=COR_TEXTO,
                         selectbackground=COR_BLOCO, selectforeground=COR_TEXTO, **campo)
        estilo.map("TCombobox", fieldbackground=[("readonly", COR_BLOCO)],
                   selectbackground=[("readonly", COR_BLOCO)], selectforeground=[("readonly", COR_TEXTO)],
                   bordercolor=[("focus", COR_ACENTO)], lightcolor=[("focus", COR_ACENTO)],
                   darkcolor=[("focus", COR_ACENTO)])
        self.raiz.option_add("*TCombobox*Listbox.font", self.fonte_texto)
        self.raiz.option_add("*TCombobox*Listbox.selectBackground", COR_ACENTO)
        self.raiz.option_add("*TCombobox*Listbox.selectForeground", COR_BRANCO)
        # Abas: a aba selecionada ganha contorno e texto na cor de destaque
        estilo.configure("TNotebook", background=COR_CARTAO, borderwidth=1, bordercolor=COR_BORDA,
                         lightcolor=COR_BORDA, darkcolor=COR_BORDA, tabmargins=(10, 10, 10, 0))
        estilo.configure("TNotebook.Tab", background=COR_BLOCO, foreground=COR_TEXTO, padding=(16, 8),
                         borderwidth=1, bordercolor=COR_BORDA, lightcolor=COR_BLOCO, darkcolor=COR_BLOCO,
                         font=self.fonte_negrito)
        estilo.map("TNotebook.Tab",
                   background=[("selected", COR_CARTAO), ("active", COR_BLOCO)],
                   foreground=[("selected", COR_BRANCO)],
                   lightcolor=[("selected", COR_ACENTO)], darkcolor=[("selected", COR_ACENTO)],
                   bordercolor=[("selected", COR_ACENTO)])
        # Barras de rolagem finas e discretas
        estilo.configure("TScrollbar", background=COR_TRILHO, troughcolor=COR_PAGINA, bordercolor=COR_PAGINA,
                         lightcolor=COR_TRILHO, darkcolor=COR_TRILHO, arrowcolor=COR_MUDO, relief="flat")
        estilo.map("TScrollbar", background=[("active", COR_LINHA_SUAVE)], lightcolor=[("active", COR_LINHA_SUAVE)],
                   darkcolor=[("active", COR_LINHA_SUAVE)])

    def aplicar_tamanho(self, nome):
        """Desafio 05: muda a fonte de todo o programa (pista, painéis, relatórios, controles)."""
        tamanho = TAMANHOS_DE_TEXTO[nome]
        for fonte in self._fontes_do_sistema:
            fonte.configure(size=tamanho)
        self.fonte_negrito.configure(size=tamanho)
        self.fonte_cartao.configure(size=tamanho + 2)
        self.fonte_principal.configure(size=tamanho + 2)
        self.fonte_titulo.configure(size=tamanho + 10)
        self.fonte_numero.configure(size=tamanho + 8)
        self.fonte_valor.configure(size=tamanho + 1)
        self.fonte_pequena.configure(size=max(10, tamanho - 1))
        self.fonte_selo.configure(size=max(10, tamanho - 1))
        vivos = []  # widgets de janelas já fechadas (diálogo) saem da lista
        for icone in self.redimensionaveis:
            if icone.winfo_exists():
                icone.redimensionar()
                vivos.append(icone)
        self.redimensionaveis = vivos
        self.var_tamanho.set(nome)
        for campo in (getattr(self, "entrada_nome_robo", None),
                      getattr(self, "entrada_semente", None),
                      getattr(self, "combo_tamanho", None)):
            if campo is not None:
                campo.atualizar_medidas()
        if getattr(self, "botao_som", None) is not None:
            self.botao_som.redimensionar()
        self.raiz.after_idle(self._reajustar)

    def _reajustar(self):
        self.area.ajustar()
        self.desenhar_pista()
        self._desenhar_barra_estatisticas()

    # ----- blocos reutilizados -----
    def _cartao(self, pai, titulo, icone=None):
        """Cartão branco de cantos arredondados com título. Devolve (cartão, área interna, cabeçalho)."""
        externo = CartaoRedondo(pai, fundo=COR_PAGINA)
        cabecalho = ttk.Frame(externo.interno, padding=(14, 10, 14, 0))
        cabecalho.pack(fill="x")
        cabecalho.columnconfigure(2, weight=1)
        if icone:
            Icone(cabecalho, icone, COR_ACENTO, self).grid(row=0, column=0, padx=(0, 8))
        ttk.Label(cabecalho, text=titulo, style="CartaoTitulo.TLabel").grid(row=0, column=1, sticky="w")
        interno = ttk.Frame(externo.interno, padding=(14, 8, 14, 12))
        interno.pack(fill="both", expand=True)
        return externo, interno, cabecalho
    def _selo(self, pai, texto, fundo, cor, ao_redor=COR_CARTAO):
        return RotuloRedondo(pai, self, text=texto, fill=fundo, fg=cor, font=self.fonte_selo, padx=11,
                             pady=3, raio=20, fundo=ao_redor)

    def _rotulo_redondo(self, pai, coluna="dir", sub=1.0, extra=0, **opcoes):
        """Como _rotulo, mas com faixa arredondada (RotuloRedondo)."""
        rotulo = RotuloRedondo(pai, self, **opcoes)
        self._rotulos_com_quebra.append((rotulo, coluna, sub, extra))
        return rotulo
    def _rotulo(self, pai, coluna="dir", sub=1.0, extra=0, classe=ttk.Label, **opcoes):
        """Rótulo com quebra de linha que acompanha a largura da janela.
        coluna: coluna da página em que está; sub: fração dessa coluna que ele ocupa;
        extra: pixels (ou função) de folga além das margens padrão."""
        rotulo = classe(pai, justify="left", **opcoes)
        self._rotulos_com_quebra.append((rotulo, coluna, sub, extra))
        return rotulo

    def _fracao(self, coluna):
        return 1.0 if (self._modo == "uma" or coluna == "tudo") else {"esq": 0.6, "dir": 0.4}[coluna]

    def _ajustar_quebras(self, largura_base):
        mudou = False
        modo = "duas" if largura_base >= LIMITE_DUAS_COLUNAS else "uma"
        if modo != self._modo:
            self._modo = modo
            self._dispor(modo)
            mudou = True
        if self._ajustar_botao_som(largura_base):
            mudou = True
        for rotulo, coluna, sub, extra in self._rotulos_com_quebra:
            folga = extra() if callable(extra) else extra
            disponivel = largura_base * self._fracao(coluna) - ESPACO_LATERAL
            nova = max(90, int(disponivel * sub) - folga)
            if self._quebras.get(rotulo) != nova:
                self._quebras[rotulo] = nova
                rotulo.configure(wraplength=nova)
                mudou = True
        return mudou

    def _ajustar_botao_som(self, largura_base):
        """O botão de áudio mostra ícone e palavra; se a janela for estreita demais, só o ícone."""
        botao = getattr(self, "botao_som", None)
        if botao is None:
            return False
        if self._modo == "duas":
            return botao.definir_compacto(False)
        outros = self.ajustes.winfo_reqwidth() - botao.winfo_reqwidth()
        margens = 24  # o cabeçalho tem 12 px de cada lado
        return botao.definir_compacto(outros + botao.largura_completa() + margens > largura_base)

    # ----- montagem dos widgets -----
    def _montar(self):
        self.raiz.columnconfigure(0, weight=0, minsize=200)
        self.raiz.columnconfigure(1, weight=1)
        self.raiz.rowconfigure(0, weight=1)
        self._montar_menu_lateral()
        self.painel_principal = ttk.Frame(self.raiz, style="Pagina.TFrame")
        self.painel_principal.grid(row=0, column=1, sticky="nsew")
        self.painel_principal.columnconfigure(0, weight=1)
        self.painel_principal.rowconfigure(0, weight=1)
        self.area = AreaRolavel(self.painel_principal, LARGURA_MINIMA, self._ajustar_quebras)
        self.area.grid(row=0, column=0, sticky="nsew")
        c = self.area.conteudo
        self.cabecalho = ttk.Frame(c, style="Pagina.TFrame", padding=(12, 16, 12, 12))
        self.bloco_topo = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_topo.columnconfigure(0, weight=1)
        self.bloco_preparacao = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_preparacao.columnconfigure(0, weight=1)
        self.bloco_acoes = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_acoes.columnconfigure(0, weight=1)
        self._popup_estatisticas, corpo_estatisticas = self._criar_popup_navegacao(
            "estatisticas", "Estatísticas", 900, 650)
        self._popup_configuracoes, corpo_configuracoes = self._criar_popup_navegacao(
            "configuracoes", "Configurações", 720, 520)
        self.area_configuracoes = ttk.Frame(corpo_configuracoes, style="Pagina.TFrame")
        self.area_configuracoes.pack(fill="both", expand=True)
        self.bloco_abas = ttk.Frame(corpo_estatisticas, style="Pagina.TFrame")
        self.bloco_abas.grid(row=0, column=0, sticky="nsew")
        corpo_estatisticas.columnconfigure(0, weight=1)
        corpo_estatisticas.rowconfigure(0, weight=1)
        self._montar_cabecalho(self.cabecalho)
        self._montar_resumo_robos(self.bloco_topo)
        self._montar_pista(self.bloco_topo)
        self._montar_painel(self.bloco_acoes)
        self._montar_desafio(self.bloco_acoes)
        self._montar_beneficios(self.bloco_acoes)
        self._montar_preparacao(self.bloco_preparacao)
        self._montar_abas(self.bloco_abas)
        self._modo = "duas"
        self._dispor("duas")

    def _dispor(self, modo):
        """Duas colunas em janelas largas (pista e abas à esquerda, ações à direita);
        uma só coluna, na ordem do jogo, em janelas estreitas."""
        c = self.area.conteudo
        for bloco in (self.cabecalho, self.bloco_topo, self.bloco_preparacao, self.bloco_acoes):
            bloco.grid_forget()
        for coluna in (0, 1):
            c.columnconfigure(coluna, weight=0, uniform="", minsize=0)
        for linha in range(5):
            c.rowconfigure(linha, weight=0)
        if modo == "duas":
            self.ajustes.grid(row=0, column=3, rowspan=2, columnspan=1, sticky="e", pady=0)
        else:  # em janelas estreitas o seletor desce para uma segunda linha
            self.ajustes.grid(row=2, column=0, rowspan=1, columnspan=4, sticky="w", pady=(10, 0))
        if hasattr(self, "cards_resumo"):
            for coluna in range(3):
                self.resumo_robos.columnconfigure(coluna, weight=0, uniform="")
            if modo == "duas":
                for i, cartao in enumerate(self.cards_resumo):
                    cartao.grid(row=0, column=i, sticky="nsew",
                                padx=(0 if i == 0 else 5, 0 if i == 2 else 5), pady=0)
                    self.resumo_robos.columnconfigure(i, weight=1, uniform="resumo")
            else:
                for i, cartao in enumerate(self.cards_resumo):
                    cartao.grid(row=i, column=0, sticky="ew", padx=0, pady=(0 if i == 0 else 6, 0))
                self.resumo_robos.columnconfigure(0, weight=1)
        # A preparação (escolha do robô) fica no topo e some depois que a corrida começa.
        if modo == "duas":
            c.columnconfigure(0, weight=3, uniform="pagina")
            c.columnconfigure(1, weight=2, uniform="pagina")
            self.cabecalho.grid(row=0, column=0, columnspan=2, sticky="ew")
            if self._preparacao_visivel:
                self.bloco_preparacao.grid(row=1, column=0, sticky="ew", padx=(12, 6), pady=(0, 4))
            self.bloco_topo.grid(row=2, column=0, sticky="nsew", padx=(12, 6))
            self.bloco_acoes.grid(row=1, column=1, rowspan=3, sticky="nsew", padx=(6, 12), pady=(0, 8))
        else:
            c.columnconfigure(0, weight=1)
            self.cabecalho.grid(row=0, column=0, sticky="ew")
            if self._preparacao_visivel:
                self.bloco_preparacao.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
            self.bloco_topo.grid(row=2, column=0, sticky="nsew", padx=12)
            self.bloco_acoes.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 8))

    def _montar_menu_lateral(self):
        menu = self.menu_lateral = ttk.Frame(self.raiz, style="Pagina.TFrame", padding=(12, 18))
        menu.grid(row=0, column=0, sticky="nsew")
        menu.grid_propagate(False)
        menu.configure(width=200)
        ttk.Label(menu, text="MENU", style="Negrito.TLabel").pack(anchor="w", pady=(0, 12))
        self.botoes_menu = {}
        for texto, acao, estilo in (
                ("Jogar", self._mostrar_jogo, "principal"),
                ("Loja", self._abrir_loja_cosmeticos, "neutro"),
                ("Estatísticas", self._abrir_estatisticas, "neutro"),
                ("Configurações", self._abrir_configuracoes, "neutro")):
            botao = BotaoRedondo(menu, self, texto, acao, estilo)
            botao.pack(fill="x", pady=5)
            self.botoes_menu[texto] = botao

    def _criar_popup_navegacao(self, chave, titulo, largura, altura):
        janela = tk.Toplevel(self.raiz)
        janela.withdraw()
        janela.overrideredirect(True)
        janela.configure(bg=COR_PAGINA)
        janela.geometry(f"{largura}x{altura}")
        quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=14)
        quadro.pack(fill="both", expand=True)
        cabecalho = ttk.Frame(quadro, style="Pagina.TFrame")
        cabecalho.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cabecalho.columnconfigure(0, weight=1)
        ttk.Label(cabecalho, text=titulo, style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        BotaoRedondo(cabecalho, self, "×", lambda k=chave: self._fechar_popup_navegacao(k),
                     "neutro", compacto=True).grid(row=0, column=1, sticky="e", padx=(12, 0))
        corpo = ttk.Frame(quadro, style="Pagina.TFrame")
        corpo.grid(row=1, column=0, sticky="nsew")
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(1, weight=1)
        janela.bind("<Escape>", lambda _e, k=chave: self._fechar_popup_navegacao(k))
        janela.protocol("WM_DELETE_WINDOW", lambda k=chave: self._fechar_popup_navegacao(k))
        sem_bordas(janela)
        self._popups_navegacao[chave] = janela
        self._corpos_popups_navegacao[chave] = corpo
        return janela, corpo

    def _centralizar_popup(self, janela):
        janela.update_idletasks()
        geometria = janela.geometry().split("+")[0].split("x")
        largura = min(int(geometria[0]), max(1, janela.winfo_screenwidth() - 24))
        altura = min(int(geometria[1]), max(1, janela.winfo_screenheight() - 24))
        raiz_x, raiz_y = self.raiz.winfo_rootx(), self.raiz.winfo_rooty()
        x = raiz_x + (self.raiz.winfo_width() - largura) // 2
        y = raiz_y + (self.raiz.winfo_height() - altura) // 2
        x = max(0, min(x, janela.winfo_screenwidth() - largura))
        y = max(0, min(y, janela.winfo_screenheight() - altura))
        janela.geometry(f"{largura}x{altura}+{x}+{y}")

    def _abrir_popup_navegacao(self, chave):
        janela = self._popups_navegacao.get(chave)
        if janela is None or not janela.winfo_exists():
            return
        for outra_chave, outra in self._popups_navegacao.items():
            if outra_chave != chave and outra.winfo_exists():
                outra.withdraw()
        # main.py cria os pop-ups enquanto a raiz ainda está retirada. Associar o Toplevel
        # transitório nesse momento pode mantê-lo invisível no Windows; vincule-o ao pai
        # somente quando for realmente aberto, como ocorre com a Loja criada sob demanda.
        janela.transient(self.raiz)
        self._centralizar_popup(janela)
        janela.deiconify()
        janela.lift()
        janela.focus_force()

    def _abrir_estatisticas(self):
        self._abrir_popup_navegacao("estatisticas")

    def _abrir_configuracoes(self):
        self._abrir_popup_navegacao("configuracoes")

    def _fechar_popup_navegacao(self, chave):
        janela = self._popups_navegacao.get(chave)
        if janela is None:
            return
        try:
            janela.withdraw()
            self.raiz.lift()
            self.raiz.focus_force()
        except tk.TclError:
            pass

    def _abrir_loja_cosmeticos(self):
        chave = "loja_cosmeticos"
        if chave not in self._popups_navegacao:
            _, corpo = self._criar_popup_navegacao(chave, "Loja", 720, 520)
            saldo = ttk.Frame(corpo, style="Pagina.TFrame")
            saldo.pack(anchor="e", fill="x", pady=(0, 12))
            ttk.Label(saldo, text="Moedas de vitória:", style="Negrito.TLabel").pack(side="left")
            ttk.Label(saldo, textvariable=self.var_moedas_vitoria, style="Negrito.TLabel").pack(
                side="left", padx=(6, 0))
            ttk.Label(corpo, text="Saldo permanente, separado dos créditos das partidas.",
                      style="Campo.TLabel").pack(anchor="e", pady=(0, 10))
            self.area_cosmeticos = ttk.Frame(corpo, style="Pagina.TFrame")
            self.area_cosmeticos.pack(fill="both", expand=True)
        self._abrir_popup_navegacao(chave)

    def _mostrar_jogo(self):
        for chave in tuple(self._popups_navegacao):
            self._fechar_popup_navegacao(chave)
        self.area.tela.yview_moveto(0)
        self.raiz.lift()
        self.raiz.focus_force()

    def _montar_cabecalho(self, quadro):
        quadro.columnconfigure(2, weight=1)
        Icone(quadro, "logo", COR_ACENTO, self, fundo=COR_PAGINA).grid(row=0, column=0, rowspan=2,
                                                                          padx=(0, 10))
        ttk.Label(quadro, text="SpeedPulse", style="Titulo.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(quadro, text="Corrida e desafios de programação", style="Pagina.TLabel").grid(
            row=1, column=1, sticky="w")
        # Configuração de acessibilidade e ajuda, discretas e no canto
        self.ajustes = ajustes = ttk.Frame(quadro, style="Pagina.TFrame")
        ajustes.grid(row=0, column=3, rowspan=2, sticky="e")
        Icone(ajustes, "ajustes", COR_MUDO, self, fundo=COR_PAGINA).grid(row=0, column=0, padx=(0, 6))
        ttk.Label(ajustes, text="Tamanho do texto", style="Pagina.TLabel").grid(row=0, column=1,
                                                                               padx=(0, 8))
        self.var_tamanho = tk.StringVar()
        self.combo_tamanho = CampoArredondado(ajustes, self, tipo="seletor",
                                               textvariable=self.var_tamanho, state="readonly",
                                               values=list(TAMANHOS_DE_TEXTO), width=13)
        self.combo_tamanho.grid(row=0, column=2)
        self.combo_tamanho.bind("<<ComboboxSelected>>", lambda _e: self._ao_mudar_tamanho())
        self.botao_som = BotaoSom(ajustes, self, self.audio_ativo, self.alternar_audio, self.combo_tamanho)
        self.botao_som.grid(row=0, column=3, padx=(10, 0))
        self.botao_ajuda = BotaoRedondo(ajustes, self, "Como jogar (F1)", self.mostrar_ajuda, "neutro",
                                        compacto=True, fundo=COR_PAGINA)
        self.botao_ajuda.grid(row=1, column=0, columnspan=4, sticky="e", pady=(6, 0))
        self.botao_minimizar = BotaoRedondo(ajustes, self, "−", self.raiz.iconify, "neutro", compacto=True)
        self.botao_minimizar.grid(row=0, column=4, padx=(8, 0))
        self.botao_fechar_jogo = BotaoRedondo(ajustes, self, "×", self.fechar_app, "neutro", compacto=True)
        self.botao_fechar_jogo.grid(row=1, column=4, padx=(8, 0), pady=(6, 0))
        # Faixa de aviso: fica no topo da página, sempre à vista (antes ficava dentro de um cartão).
        self.mensagem = self._rotulo_redondo(quadro, "tudo", extra=24, tipo="aviso", padx=14, pady=10,
                                             fundo=COR_PAGINA)
        self.mensagem.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        self.mensagem.grid_remove()  # só aparece quando há o que avisar
    def _montar_preparacao(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Preparar a partida", "robo")
        cartao.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for coluna in range(len(ROBOS)):
            quadro.columnconfigure(coluna, weight=1, uniform="robos")
        ttk.Label(quadro, text="Escolha seu robô antes da largada:", style="Campo.TLabel").grid(
            row=0, column=0, columnspan=len(ROBOS), sticky="w", pady=(0, 8))
        self.var_robo = tk.StringVar(value="")
        self.radios = []
        for i, (nome, cor) in enumerate(ROBOS.items()):
            radio = CartaoRobo(quadro, self, nome, cor, self.var_robo, self.atualizar)
            radio.grid(row=1, column=i, sticky="ew", padx=(0 if i == 0 else 4, 0 if i == len(ROBOS) - 1 else 4))
            radio.bind("<Left>", lambda _e, i=i: self._mover_radio(i, -1))
            radio.bind("<Right>", lambda _e, i=i: self._mover_radio(i, 1))
            self.radios.append(radio)
        linha_nome = ttk.Frame(quadro)
        linha_nome.grid(row=2, column=0, columnspan=len(ROBOS), sticky="w", pady=(12, 0))
        ttk.Label(linha_nome, text="Nome do seu robô (opcional)", style="Negrito.TLabel").pack(side="left")
        self.var_nome_robo = tk.StringVar()
        self.entrada_nome_robo = CampoArredondado(
            linha_nome, self, textvariable=self.var_nome_robo, width=22)
        self.entrada_nome_robo.pack(side="left", padx=(10, 0))
        self.botao_confirmar_nome = BotaoRedondo(
            linha_nome, self, "CONFIRMAR NOME", self.confirmar_nome, "sucesso", compacto=True)
        self.botao_confirmar_nome.pack(side="left", padx=(8, 0))
        self.var_robo.trace_add("write", lambda *_: self._atualizar_nome_entrada())
        linha = ttk.Frame(quadro)
        linha.grid(row=3, column=0, columnspan=len(ROBOS), sticky="w", pady=(12, 0))
        ttk.Label(linha, text="Código da corrida (opcional)", style="Negrito.TLabel").pack(side="left")
        self.var_semente = tk.StringVar()
        self.entrada_semente = CampoArredondado(linha, self, textvariable=self.var_semente, width=12)
        self.entrada_semente.pack(side="left", padx=(10, 0))
        self.dica_semente = self._rotulo(quadro, "esq", style="Campo.TLabel")
        self.dica_semente.grid(row=4, column=0, columnspan=len(ROBOS), sticky="ew", pady=(4, 0))

    def _atualizar_nome_entrada(self):
        if not hasattr(self, "entrada_nome_robo"):
            return
        selecionado = self.var_robo.get()
        estado = "normal" if selecionado and self.partida is None else "disabled"
        self.entrada_nome_robo.configure(state=estado)
        self.botao_confirmar_nome.configure(state=estado)
        if selecionado:
            self.entrada_nome_robo.configure()
        for nome, variavel in getattr(self, "nomes_resumo", {}).items():
            variavel.set(self.nome_exibicao(nome))

    def confirmar_nome(self):
        if self.partida is not None or not self.var_robo.get():
            return
        nome = self.var_nome_robo.get().strip()
        if not nome:
            self.mostrar("Digite um nome antes de confirmar.", erro=True)
            return
        self.nome_personalizado = nome
        self.mostrar(f"Nome confirmado: {nome}. Iniciando a corrida.", estilo="sucesso")
        self.avancar()

    def nome_exibicao(self, nome):
        """Nome mostrado na tela: o apelido do robô do jogador, se houver."""
        if self.partida is not None:
            return self.partida.nome_de(nome)
        if hasattr(self, "var_robo") and nome == self.var_robo.get():
            return self.nome_personalizado or nome
        return nome
    def _montar_resumo_robos(self, pai):
        """Cards compactos de progresso, vinculados às posições reais da partida."""
        self.resumo_robos = ttk.Frame(pai, style="Pagina.TFrame")
        self.resumo_robos.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.resumo_robos.columnconfigure((0, 1, 2), weight=1, uniform="resumo")
        self.posicoes_resumo = {}
        self.barras_resumo = {}
        self.nomes_resumo = {}
        self.cards_resumo = []
        for i, (nome, cor) in enumerate(ROBOS.items()):
            cartao = CartaoRedondo(self.resumo_robos, fill=COR_CARTAO, raio=14, fundo=COR_PAGINA)
            cartao.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 5, 0 if i == 2 else 5))
            self.cards_resumo.append(cartao)
            interior = cartao.interno
            interior.columnconfigure(1, weight=0)
            interior.columnconfigure(2, weight=1)
            faixa = tk.Frame(interior, bg=cor, width=4)
            faixa.grid(row=0, column=0, rowspan=3, sticky="ns", padx=(0, 10), pady=1)
            Icone(interior, "robo", cor, self, fundo=COR_CARTAO).grid(row=0, column=1, sticky="w")
            nome_resumo = tk.StringVar(value=nome)
            self.nomes_resumo[nome] = nome_resumo
            ttk.Label(interior, textvariable=nome_resumo, style="CartaoTitulo.TLabel").grid(
                row=0, column=2, sticky="w")
            pos = tk.StringVar(value="Posição: 0 / 30")
            self.posicoes_resumo[nome] = pos
            ttk.Label(interior, textvariable=pos, style="Campo.TLabel").grid(row=1, column=1, columnspan=2,
                                                                             sticky="w", pady=(3, 7))
            barra = tk.Canvas(interior, width=10, height=8, bg=COR_CARTAO, highlightthickness=0)
            barra.grid(row=2, column=1, columnspan=2, sticky="ew")
            self.barras_resumo[nome] = (barra, cor)
            barra.bind("<Configure>", lambda _e, n=nome: self._desenhar_resumo_robo(n))

    def _desenhar_resumo_robo(self, nome):
        if not hasattr(self, "barras_resumo") or nome not in self.barras_resumo:
            return
        canvas, cor = self.barras_resumo[nome]
        canvas.delete("all")
        largura = max(1, canvas.winfo_width())
        altura = max(6, canvas.winfo_height())
        retangulo_arredondado(canvas, 0, 0, largura, altura, min(8, altura / 2), fill=COR_TRILHO, outline="")
        posicao = self.partida.posicao_de(nome) if self.partida else 0
        preenchido = largura * min(max(posicao, 0), LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
        if preenchido > 0:
            retangulo_arredondado(canvas, 0, 0, max(altura, preenchido), altura, min(8, altura / 2),
                                  fill=cor, outline="")

    def _montar_pista(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Pista de corrida", "bandeira")
        cartao.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        quadro.columnconfigure(0, weight=1)
        ttk.Label(quadro, text=f"{LINHA_DE_CHEGADA} posições", style="Campo.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 8))
        self.pista = tk.Canvas(quadro, bg=COR_CARTAO, highlightthickness=0, width=10)
        self.pista.grid(row=1, column=0, sticky="ew")
        self.pista.bind("<Configure>", self.desenhar_pista)
        self.botao_principal = BotaoRedondo(quadro, self, "", self._clicar_avancar, "principal",
                                            image=self.seta, grande=True)
        self.botao_principal.grid(row=2, column=0, sticky="ew", pady=(10, 5))
        self.botao_nova = BotaoRedondo(quadro, self, "Nova partida", self.nova_partida, "neutro")
        self.botao_nova.grid(row=3, column=0, sticky="ew")

    def _bloco(self, pai, titulo, variavel, sub=0.5, grande=False, icone=None, dica=None, ponto=False):
        """Bloco informativo: rótulo discreto em cima, valor em destaque embaixo."""
        cartao = CartaoRedondo(pai, fill=COR_BLOCO, raio=14, fundo=COR_CARTAO)
        quadro = cartao.interno
        quadro.columnconfigure(0, weight=1)
        topo = tk.Frame(quadro, bg=COR_BLOCO)
        topo.grid(row=0, column=0, sticky="w", padx=10, pady=(6, 0))
        if icone:
            Icone(topo, icone, COR_ACENTO, self, fundo=COR_BLOCO).pack(side="left", padx=(0, 6))
        tk.Label(topo, text=titulo, bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena).pack(side="left")
        linha = tk.Frame(quadro, bg=COR_BLOCO)
        linha.grid(row=1, column=0, sticky="ew", padx=10, pady=(2, 0 if dica else 8))
        marca = None
        if ponto:
            marca = tk.Canvas(linha, width=16, height=16, bg=COR_BLOCO, highlightthickness=0)
            marca.pack(side="left", padx=(0, 8))
        self._rotulo(linha, "dir", sub, extra=60 if ponto else 36, classe=tk.Label, textvariable=variavel,
                     bg=COR_BLOCO, fg=COR_TEXTO, anchor="w",
                     font=self.fonte_numero if grande else self.fonte_valor).pack(side="left")
        if dica is not None:
            self._rotulo(quadro, "dir", sub, extra=36, classe=tk.Label, textvariable=dica, bg=COR_BLOCO,
                         fg=COR_MUDO, anchor="w", font=self.fonte_pequena).grid(
                row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
        return cartao, marca
    def _montar_painel(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Resumo da partida", "painel")
        cartao.grid(row=0, column=0, sticky="nsew")
        quadro.columnconfigure(0, weight=1, uniform="painel")
        quadro.columnconfigure(1, weight=1, uniform="painel")
        nomes = ("Rodada", "Seu robô", "Líder", "Acertos", "Créditos", "Equipado", "Semente usada")
        self.campos = {nome: tk.StringVar() for nome in nomes}
        self.dicas = {"Rodada": tk.StringVar(), "Líder": tk.StringVar()}
        grade = {  # (linha, coluna, colunas ocupadas, opções do bloco)
            "Rodada": (0, 0, 1, dict(grande=True, dica=self.dicas["Rodada"])),
            "Líder": (0, 1, 1, dict(dica=self.dicas["Líder"], ponto=True)),
            "Seu robô": (1, 0, 2, dict(ponto=True)),
            "Acertos": (2, 0, 1, dict(grande=True)),
            "Créditos": (2, 1, 1, dict(grande=True, icone="moeda")),
            "Equipado": (3, 0, 1, dict(icone="raio")),
            "Semente usada": (3, 1, 1, dict()),
        }
        self.marcas = {}
        for titulo, (linha, coluna, largura, opcoes) in grade.items():
            bloco, marca = self._bloco(quadro, ROTULOS_PAINEL.get(titulo, titulo), self.campos[titulo],
                                       sub=0.5 * largura, **opcoes)
            bloco.grid(row=linha, column=coluna, columnspan=largura, sticky="nsew",
                       padx=(0 if coluna == 0 else 4, 0 if coluna + largura == 2 else 4), pady=(0, 8))
            self.marcas[titulo] = marca
        self.faixa_resultado = self._rotulo_redondo(quadro, "dir", extra=24, fill=COR_ERRO, fg=COR_BRANCO,
                                                    font=self.fonte_negrito, padx=14, pady=10)
        self.faixa_resultado.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.faixa_resultado.grid_remove()
    def _montar_desafio(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Desafio", "desafio")
        cartao.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        quadro.columnconfigure(0, weight=1)
        selos = ttk.Frame(quadro)
        selos.grid(row=0, column=0, sticky="w")
        self.selos_linha = ttk.Frame(selos)
        self.selos_linha.pack(anchor="w")
        self.selo_rodada = self._selo(self.selos_linha, "", *SELO_ACENTO)
        self.selo_rodada.pack(side="left", padx=(0, 6))
        self._selo(self.selos_linha, "Opcional", *SELO_NEUTRO).pack(side="left")
        self._selo(selos, "+1 crédito por acerto", *SELO_SUCESSO).pack(anchor="w", pady=(6, 0))
        self.texto_desafio = self._rotulo_redondo(quadro, "dir", extra=24, fg=COR_MUDO, padx=0, pady=0)
        self.texto_desafio.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.botao_responder = BotaoRedondo(quadro, self, "Responder desafio…", self.abrir_desafio,
                                            "principal")
        self.botao_responder.grid(row=2, column=0, sticky="ew", pady=(12, 0))
    def _montar_beneficios(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Loja de benefícios", "moeda")
        cartao.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        quadro.columnconfigure(0, weight=1)
        ttk.Label(quadro, text="Compre benefícios com os créditos da corrida.", style="Campo.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10))
        self.botao_loja = BotaoRedondo(quadro, self, "Abrir LOJA", self.abrir_loja, "sucesso")
        self.botao_loja.grid(row=1, column=0, sticky="ew")

    def _imagem_beneficio(self, nome):
        """Carrega cada PNG original uma vez e mantém sua referência para o Tkinter."""
        imagem = self._imagens_beneficio.get(nome)
        if imagem is None:
            arquivo = ARQUIVOS_ICONES_BENEFICIOS[nome]
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "assets", "beneficios", arquivo)
            imagem = tk.PhotoImage(master=self.raiz, file=caminho)
            self._imagens_beneficio[nome] = imagem
        return imagem

    def abrir_loja(self):
        janela_existente = getattr(self, "janela_loja", None)
        if janela_existente is not None and janela_existente.winfo_exists():
            janela_existente.deiconify()
            janela_existente.lift()
            janela_existente.focus_force()
            return
        try:
            self._foco_antes_loja = self.raiz.focus_get()
        except tk.TclError:
            self._foco_antes_loja = None
        janela = self.janela_loja = tk.Toplevel(self.raiz)
        sem_bordas(janela)
        janela.title("LOJA — SpeedPulse")
        janela.transient(self.raiz)
        janela.configure(bg=COR_PAGINA)
        janela.geometry("560x690")
        janela.minsize(460, 420)
        topo = ttk.Frame(janela, style="Pagina.TFrame", padding=16)
        topo.grid(row=0, column=0, sticky="ew")
        janela.grid_rowconfigure(1, weight=1)
        janela.grid_columnconfigure(0, weight=1)
        ttk.Label(topo, text="LOJA", style="Titulo.TLabel").pack(side="left")
        self.saldo_loja = ttk.Label(topo, text="Saldo: 0 créditos", style="Negrito.TLabel")
        self.saldo_loja.pack(side="right")
        corpo = ttk.Frame(janela, style="Pagina.TFrame", padding=(16, 0, 16, 12))
        corpo.grid(row=1, column=0, sticky="nsew")
        corpo.grid_rowconfigure(0, weight=1)
        corpo.grid_columnconfigure(0, weight=1)
        area_lista = ttk.Frame(corpo, style="Pagina.TFrame")
        area_lista.grid(row=0, column=0, sticky="nsew")
        area_lista.grid_rowconfigure(0, weight=1)
        area_lista.grid_columnconfigure(0, weight=1)
        self.canvas_loja = tk.Canvas(area_lista, bg=COR_PAGINA, highlightthickness=0, bd=0)
        self.barra_loja = ttk.Scrollbar(area_lista, orient="vertical", command=self.canvas_loja.yview)
        self.canvas_loja.configure(yscrollcommand=self.barra_loja.set)
        self.canvas_loja.grid(row=0, column=0, sticky="nsew")
        self.barra_loja.grid(row=0, column=1, sticky="ns")
        self.conteudo_loja = ttk.Frame(self.canvas_loja, style="Pagina.TFrame")
        self.conteudo_loja.columnconfigure(0, weight=1)
        conteudo_loja = self.conteudo_loja
        descricoes_loja = []
        janela_conteudo = self.canvas_loja.create_window((0, 0), window=conteudo_loja, anchor="nw")

        def ajustar_regiao(_evento=None):
            self.canvas_loja.configure(scrollregion=self.canvas_loja.bbox("all"))

        def ajustar_largura(evento):
            self.canvas_loja.itemconfigure(janela_conteudo, width=evento.width)
            quebra = min(290, max(145, evento.width - 215))
            for descricao in descricoes_loja:
                descricao.configure(wraplength=quebra)

        conteudo_loja.bind("<Configure>", ajustar_regiao)
        self.canvas_loja.bind("<Configure>", ajustar_largura)

        def rolar_roda(evento):
            alvo = evento.widget
            while alvo is not None and alvo is not self.canvas_loja:
                alvo = getattr(alvo, "master", None)
            if alvo is None:
                return
            if getattr(evento, "num", None) == 4:
                passos = -3
            elif getattr(evento, "num", None) == 5:
                passos = 3
            else:
                delta = getattr(evento, "delta", 0)
                passos = -3 if delta > 0 else 3 if delta < 0 else 0
            if passos:
                self.canvas_loja.yview_scroll(passos, "units")
            return "break"

        def ligar_roda(widget):
            for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                widget.bind(evento, rolar_roda, add="+")
            for filho in widget.winfo_children():
                ligar_roda(filho)

        ligar_roda(area_lista)
        self.botoes_beneficio, self.status_beneficio = {}, {}
        self.cartoes_beneficio = {}
        for i, nome in enumerate(CUSTO_BENEFICIO):
            card = CartaoRedondo(conteudo_loja, fill=COR_BLOCO, raio=14, fundo=COR_PAGINA)
            card.grid(row=i, column=0, sticky="ew", pady=(0, 9))
            self.cartoes_beneficio[nome] = card
            item = card.interno
            item.columnconfigure(1, weight=1)
            tk.Label(item, image=self._imagem_beneficio(nome), bg=COR_BLOCO, bd=0,
                     highlightthickness=0).grid(row=0, column=0, sticky="w", padx=(12, 8), pady=(9, 0))
            ttk.Label(item, text=nome, style="LojaTitulo.TLabel").grid(
                row=0, column=1, sticky="w", pady=(9, 0))
            ttk.Label(item, text=f"Preço: {CUSTO_BENEFICIO[nome]} crédito{'s' if CUSTO_BENEFICIO[nome] != 1 else ''}",
                      style="LojaNegrito.TLabel").grid(row=1, column=1, sticky="w", pady=(2, 0))
            descricao = ttk.Label(item, text=DESCRICAO_BENEFICIOS[nome], style="LojaCampo.TLabel",
                                  wraplength=290)
            descricao.grid(
                row=2, column=1, sticky="w", pady=3)
            descricoes_loja.append(descricao)
            status = self._rotulo_redondo(item, "dir", extra=18, fg=COR_MUDO, font=self.fonte_pequena,
                                          padx=8, pady=3, raio=16, fundo=COR_BLOCO)
            status.grid(row=3, column=1, sticky="w", pady=(0, 9))
            btn = BotaoRedondo(item, self, f"Comprar · {CUSTO_BENEFICIO[nome]} créditos",
                               lambda n=nome: self._iniciar_compra_loja(n), "sucesso", compacto=True,
                               fundo=COR_BLOCO)
            btn.grid(row=0, column=2, rowspan=4, padx=10, pady=10)
            self.status_beneficio[nome], self.botoes_beneficio[nome] = status, btn
        ligar_roda(conteudo_loja)
        BotaoRedondo(corpo, self, "Fechar loja", self._fechar_loja, "neutro").grid(
            row=1, column=0, sticky="ew", pady=(8, 0))
        janela.protocol("WM_DELETE_WINDOW", self._fechar_loja)
        largura, altura = 560, 690
        x = max(0, (janela.winfo_screenwidth() - largura) // 2)
        y = max(0, (janela.winfo_screenheight() - altura) // 2)
        janela.geometry(f"{largura}x{altura}+{x}+{y}")
        janela.update_idletasks()
        sem_bordas(janela)
        janela.deiconify()
        janela.lift()
        janela.focus_force()
        self._capturar_posicao_card_pulso()
        self._atualizar_desafio_e_beneficios(self.partida, self.partida is not None and not self.partida.finalizada)

    def _capturar_posicao_card_pulso(self):
        card = self.cartoes_beneficio.get("Pulso")
        if card is None:
            return self._ultima_posicao_card_pulso
        try:
            if card.winfo_exists():
                card.update_idletasks()
                self._ultima_posicao_card_pulso = (
                    card.winfo_rootx(), card.winfo_rooty(), card.winfo_width(), card.winfo_height())
        except tk.TclError:
            pass
        return self._ultima_posicao_card_pulso

    def _fechar_loja(self):
        janela = getattr(self, "janela_loja", None)
        if janela is not None:
            try:
                self._capturar_posicao_card_pulso()
                captura = janela.grab_current()
                while captura is not None:
                    if captura is janela:
                        captura.grab_release()
                        break
                    captura = captura.master
                janela.destroy()
            except tk.TclError:
                pass
        self.janela_loja = None
        self.saldo_loja = None
        self.canvas_loja = None
        self.conteudo_loja = None
        self.barra_loja = None
        self.cartoes_beneficio = {}
        self.botoes_beneficio, self.status_beneficio = {}, {}
        foco = self._foco_antes_loja
        self._foco_antes_loja = None
        try:
            self.raiz.lift()
            if foco is not None and foco.winfo_exists() and str(foco.cget("state")) != "disabled":
                foco.focus_force()
            else:
                self.raiz.focus_force()
        except (AttributeError, tk.TclError):
            try:
                self.raiz.focus_force()
            except tk.TclError:
                pass

    def _iniciar_compra_loja(self, beneficio):
        if beneficio != "Pulso":
            self.comprar(beneficio)
            return
        p = self.partida
        if p is None:
            self.comprar(beneficio)
            return
        loja = getattr(self, "janela_loja", None)
        if loja is None or not loja.winfo_exists():
            loja = self.raiz
        ancora = self._capturar_posicao_card_pulso()
        if ancora is None:
            self.abrir_loja()
            loja = self.janela_loja
            loja.update_idletasks()
            ancora = self._capturar_posicao_card_pulso()
            if ancora is None:
                self.raiz.after_idle(lambda: self._iniciar_compra_loja("Pulso"))
                return
        escolha = tk.Toplevel(loja)
        escolha.withdraw()
        escolha.transient(loja)
        escolha.overrideredirect(True)
        escolha.configure(bg=COR_PAGINA)
        painel = tk.Frame(escolha, bg=COR_CARTAO, highlightthickness=1,
                          highlightbackground=COR_ACENTO)
        painel.pack(fill="both", expand=True)

        cabecalho = tk.Frame(painel, bg=COR_BLOCO, height=34)
        cabecalho.pack(fill="x")
        cabecalho.pack_propagate(False)
        titulo = tk.Label(cabecalho, text="ESCOLHER ADVERSÁRIO", bg=COR_BLOCO, fg=COR_BRANCO,
                          font=self.fonte_selo, anchor="w")
        titulo.pack(side="left", fill="both", expand=True, padx=(14, 6), pady=4)

        def fechar_escolha():
            if self._animacao_pulso is not None:
                try:
                    escolha.after_cancel(self._animacao_pulso)
                except tk.TclError:
                    pass
                self._animacao_pulso = None
            try:
                escolha.grab_release()
            except tk.TclError:
                pass
            if escolha.winfo_exists():
                escolha.destroy()

        BotaoRedondo(cabecalho, self, "×", fechar_escolha, "neutro", compacto=True).pack(
            side="right", padx=8, pady=4)
        tk.Frame(painel, bg=COR_ACENTO, height=2).pack(fill="x")
        corpo = tk.Frame(painel, bg=COR_CARTAO)
        corpo.pack(fill="both", expand=True)
        tk.Label(corpo, text="Qual adversário deve ser impedido de avançar?", bg=COR_CARTAO,
                 fg=COR_TEXTO, font=self.fonte_texto, wraplength=320, justify="left").pack(
            padx=18, pady=12)

        def iniciar_arrasto(evento):
            escolha._arrasto_pulso = (evento.x_root - escolha.winfo_rootx(),
                                       evento.y_root - escolha.winfo_rooty())

        def arrastar(evento):
            dx, dy = escolha._arrasto_pulso
            largura, altura = escolha.winfo_width(), escolha.winfo_height()
            x = max(0, min(evento.x_root - dx, escolha.winfo_screenwidth() - largura))
            y = max(0, min(evento.y_root - dy, escolha.winfo_screenheight() - altura))
            escolha.geometry(f"{largura}x{altura}+{x}+{y}")

        for widget in (cabecalho, titulo):
            widget.bind("<ButtonPress-1>", iniciar_arrasto)
            widget.bind("<B1-Motion>", arrastar)
        escolha.bind("<Escape>", lambda _evento: fechar_escolha())

        for nome in (r.nome for r in p.robos if r.nome != p.jogador):
            BotaoRedondo(corpo, self, nome, lambda n=nome: (fechar_escolha(), self.comprar("Pulso", n)),
                         "principal", compacto=True).pack(fill="x", padx=14, pady=5)
        BotaoRedondo(corpo, self, "Cancelar", fechar_escolha, "neutro", compacto=True).pack(
            fill="x", padx=14, pady=(5, 12))

        escolha.update_idletasks()
        largura = max(350, painel.winfo_reqwidth())
        altura_corpo_antigo = corpo.winfo_reqheight()
        altura = max(230, altura_corpo_antigo + cabecalho.winfo_reqheight() + 2 + 2)
        self._tamanho_pop_pulso = (largura, altura)
        tela_largura, tela_altura = escolha.winfo_screenwidth(), escolha.winfo_screenheight()
        loja.update_idletasks()
        loja_x = loja.winfo_rootx()
        fim_x = max(0, min(loja_x - largura, tela_largura - largura))
        fim_y = max(0, min((tela_altura - altura) // 2, tela_altura - altura))
        card_x, card_y, card_largura, card_altura = ancora
        inicio_x = card_x + (card_largura - largura) // 2
        fim_y = max(0, min(card_y + (card_altura - altura) // 2, tela_altura - altura))
        inicio_x = max(0, min(inicio_x, tela_largura - largura))
        inicio_y = fim_y
        escolha.geometry(f"{largura}x{altura}+{inicio_x}+{inicio_y}")
        try:
            escolha.attributes("-alpha", 0.0)
            usa_fade = True
        except tk.TclError:
            usa_fade = False
        escolha.deiconify()
        escolha.lift()
        escolha.grab_set()

        quadros, intervalo_ms = 18, 16

        def animar(quadro=0):
            if not escolha.winfo_exists():
                self._animacao_pulso = None
                return
            progresso = min(1.0, quadro / quadros)
            suave = progresso * progresso * (3 - 2 * progresso)
            x = round(inicio_x + (fim_x - inicio_x) * suave)
            y = round(inicio_y + (fim_y - inicio_y) * suave)
            escolha.geometry(f"{largura}x{altura}+{x}+{y}")
            if usa_fade:
                try:
                    escolha.attributes("-alpha", progresso)
                except tk.TclError:
                    pass
            if quadro >= quadros:
                escolha.geometry(f"{largura}x{altura}+{fim_x}+{fim_y}")
                self._animacao_pulso = None
                return
            self._animacao_pulso = escolha.after(intervalo_ms, animar, quadro + 1)

        self._animacao_pulso = escolha.after(intervalo_ms, animar, 1)
    def _montar_abas(self, pai):
        cartao = CartaoRedondo(pai, raio=18, fundo=COR_PAGINA)
        cartao.grid(row=0, column=0, sticky="nsew")
        self.abas = ttk.Notebook(cartao.interno)
        self.abas.pack(fill="both", expand=True, padx=8, pady=8)
        self.abas.bind("<<NotebookTabChanged>>", self._ao_trocar_aba)
        self.texto_ultimo = self._criar_aba_de_texto("Último relatório")
        self.texto_historico = self._criar_aba_de_texto("Histórico")
        barra = ttk.Frame(self.texto_historico.master)
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.botao_txt = BotaoRedondo(barra, self, "Salvar TXT", self.salvar_txt, "neutro", compacto=True)
        self.botao_txt.pack(side="left")
        self.botao_csv = BotaoRedondo(barra, self, "Exportar CSV", self.salvar_csv, "neutro", compacto=True)
        self.botao_csv.pack(side="left", padx=8)
        self._montar_estatisticas()

    def _criar_aba_de_texto(self, titulo):
        aba = ttk.Frame(self.abas, padding=14)
        aba.columnconfigure(0, weight=1)
        aba.rowconfigure(0, weight=1)
        self.abas.add(aba, text=titulo)
        texto = tk.Text(aba, wrap="word", height=14, width=10, state="disabled", relief="flat",
                        font="TkTextFont", highlightthickness=1, highlightbackground=COR_BORDA,
                        highlightcolor=COR_BORDA, spacing1=2, spacing2=3, spacing3=2,
                        background=COR_BLOCO, foreground=COR_TEXTO, padx=12, pady=10)
        barra = ttk.Scrollbar(aba, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns", padx=(6, 0))
        texto.tag_configure("titulo", font=self.fonte_cartao, foreground=COR_ACENTO_TEXTO, spacing1=10,
                            spacing3=4)
        texto.tag_configure("rotulo", font=self.fonte_negrito, foreground=COR_MUDO)
        texto.tag_configure("suave", foreground=COR_MUDO)
        for nome, cor in ROBOS.items():
            texto.tag_configure(f"robo_{nome}", font=self.fonte_negrito, foreground=clarear(cor))
        for resultado, cor in CORES_RESULTADO_TEXTO.items():
            texto.tag_configure(f"res_{resultado}", font=self.fonte_negrito, foreground=cor)
        return texto

    def _montar_estatisticas(self):
        aba = ttk.Frame(self.abas, padding=14)
        aba.columnconfigure(0, weight=1)
        self.abas.add(aba, text="Estatísticas")
        self.est = {chave: tk.StringVar() for chave in (
            "Partidas", "Vitórias", "Derrotas", "Empates", "Segundos", "Terceiros", "Média")}
        cabeca = ttk.Frame(aba)
        cabeca.grid(row=0, column=0, sticky="w")
        Icone(cabeca, "barras", COR_ACENTO, self).pack(side="left", padx=(0, 8))
        ttk.Label(cabeca, text="Resultados das partidas concluídas", style="Negrito.TLabel").pack(side="left")
        grade = ttk.Frame(aba)
        grade.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        itens = (("Partidas", None), ("Vitórias", CORES_RESULTADO["Vitória"]),
                 ("Derrotas", CORES_RESULTADO["Derrota"]), ("Empates", CORES_RESULTADO["Empate"]),
                 ("Segundos", None), ("Terceiros", None))
        for i, (chave, cor) in enumerate(itens):
            grade.columnconfigure(i, weight=1, uniform="est")
            cartao = CartaoRedondo(grade, fill=COR_BLOCO, raio=14, fundo=COR_CARTAO)
            cartao.grid(row=0, column=i, sticky="nsew",
                        padx=(0 if i == 0 else 4, 0 if i == len(itens) - 1 else 4))
            bloco = cartao.interno
            topo = tk.Frame(bloco, bg=COR_BLOCO)
            topo.pack(anchor="w", padx=10, pady=(8, 0))
            if cor:
                tk.Frame(topo, width=10, height=10, bg=cor).pack(side="left", padx=(0, 6))
            rotulo = {"Segundos": "2º lugar", "Terceiros": "3º lugar"}.get(chave, chave)
            tk.Label(topo, text=rotulo, bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena).pack(side="left")
            tk.Label(bloco, textvariable=self.est[chave], bg=COR_BLOCO, fg=COR_TEXTO, anchor="w",
                     font=self.fonte_numero).pack(anchor="w", padx=10, pady=(0, 8))
        self.barra_estatisticas = tk.Canvas(aba, height=22, bg=COR_CARTAO, highlightthickness=0)
        self.barra_estatisticas.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self.barra_estatisticas.bind("<Configure>", self._desenhar_barra_estatisticas)
        media = ttk.Frame(aba)
        media.grid(row=3, column=0, sticky="w", pady=(12, 0))
        ttk.Label(media, text="Média de rodadas por partida:", style="Campo.TLabel").pack(side="left")
        ttk.Label(media, textvariable=self.est["Média"], style="Negrito.TLabel").pack(side="left", padx=(8, 0))
        self.botao_zerar = BotaoRedondo(aba, self, "Zerar estatísticas", self.zerar_estatisticas, "perigo",
                                        compacto=True)
        self.botao_zerar.grid(row=4, column=0, sticky="w", pady=(14, 0))

    # ----- ações do jogador -----
    def mostrar(self, texto, erro=False, estilo=None):
        self.mensagem.grid()
        self.mensagem.configure(text=("Atenção: " if erro else "") + texto,
                                tipo="erro" if erro else (estilo or "aviso"))
        if self._id_aviso is not None:
            try:
                self.raiz.after_cancel(self._id_aviso)
            except tk.TclError:
                pass
        # Erros ficam até a próxima mensagem; avisos comuns somem sozinhos depois de alguns segundos.
        self._id_aviso = None if erro else self.raiz.after(TEMPO_AVISO_MS, self._esconder_aviso)

    def _esconder_aviso(self):
        self._id_aviso = None
        try:
            self.mensagem.grid_remove()
        except tk.TclError:
            pass
    def _ler_semente(self):
        texto = self.var_semente.get().strip()
        if not texto:
            return None
        try:
            return int(texto)
        except ValueError:
            raise AcaoInvalida("O código da corrida precisa ser um número inteiro (ou deixe o campo vazio).")

    def iniciar(self):
        try:
            digitado = self.var_nome_robo.get().strip()
            if digitado and digitado != self.nome_personalizado:
                self.mostrar("Clique em CONFIRMAR NOME antes de iniciar a corrida.", erro=True)
                return
            if not digitado:
                self.nome_personalizado = ""
            self._cancelar_animacao()
            self.partida = Partida(self.var_robo.get(), self._ler_semente(), apelido=self.nome_personalizado)
            self._partida_recompensada = None
            self._recompensa_da_partida = None
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"Corrida iniciada com o código {self.partida.semente}. Responda ao desafio "
                     "(opcional), compre um benefício se quiser e avance a rodada.", estilo="sucesso")
        self.atualizar()
    def _clicar_avancar(self):
        """Clique no botão principal: o mesmo que o Enter, mas é o único caminho que faz o clique."""
        self.avancar(clique=True)

    def avancar(self, _evento=None, clique=False):
        if self.dialogo is not None:
            return
        if _evento is not None and isinstance(self._foco_atual(), ttk.Combobox):
            return  # com o seletor de tamanho em foco, o Enter não deve avançar a rodada
        if self.partida is None:
            self.iniciar()
            return
        if clique and not self.partida.finalizada:
            sons.tocar("clique")
        antes = {r.nome: r.posicao for r in self.partida.robos}
        try:
            relatorio = self.partida.jogar_rodada()
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        if any(t.nome == self.partida.jogador and t.escudo and t.escudo.startswith("bloqueou")
               for t in relatorio.turnos):
            sons.tocar("escudo")
        if relatorio.resultado:
            posicoes_finais = {robo.nome: robo.posicao for robo in self.partida.robos}
            colocacao = colocacao_final(posicoes_finais, self.partida.jogador)
            self.estatisticas.registrar(relatorio.resultado, relatorio.rodada, colocacao=colocacao)
            self._registrar_recompensa_vitoria(self.partida, colocacao)
            self._salvar_config()
            self.mostrar(f"Corrida encerrada na rodada {relatorio.rodada}. Veja o relatório abaixo.")
        else:
            self.mostrar(f"Rodada {relatorio.rodada} concluída. O relatório está na aba "
                         "“Último relatório”; um novo desafio está disponível.")
        # Só leva para o relatório na primeira rodada e no fim; no resto, não tira a pessoa da
        # aba que ela estava lendo (apenas marca que há relatório novo).
        if relatorio.rodada == 1 or relatorio.resultado:
            self.abas.select(0)
        elif self.abas.index(self.abas.select()) != 0:
            self.abas.tab(0, text="Último relatório •")
        self._cancelar_animacao()
        depois = {r.nome: r.posicao for r in self.partida.robos}
        mover = antes != depois
        if mover:
            self._anim = dict(antes)
        # Registra o pop-up assim que o estado terminal é conhecido. Mantém o atraso visual
        # da animação, sem depender da conclusão de atualizações de painéis/efeitos abaixo.
        if relatorio.resultado:
            atraso = 120 + (QUADROS_ANIMACAO * INTERVALO_ANIMACAO_MS if mover else 0)
            self._agendar_som_do_resultado(relatorio.resultado, atraso)
        self.atualizar()
        if mover:
            self._animar_pista(antes, depois, ao_fim=lambda: self._efeitos_da_rodada(relatorio))
        else:
            self._efeitos_da_rodada(relatorio)

    def _registrar_recompensa_vitoria(self, partida, colocacao):
        """Registra uma única vez a recompensa permanente da partida finalizada."""
        if partida is self._partida_recompensada:
            return self._recompensa_da_partida
        moedas = recompensa_moedas_vitoria(colocacao)
        self.moedas_vitoria += moedas
        self.var_moedas_vitoria.set(str(self.moedas_vitoria))
        self._partida_recompensada = partida
        self._recompensa_da_partida = {
            "colocacao": colocacao,
            "moedas": moedas,
            "saldo": self.moedas_vitoria,
        }
        return self._recompensa_da_partida

    # ----- animação da pista -----
    def _cancelar_animacao(self):
        if self._id_anim is not None:
            try:
                self.raiz.after_cancel(self._id_anim)
            except tk.TclError:
                pass
        self._id_anim = None
        self._anim = None

    def _x_pista(self, nome, posicao):
        x_ini, x_fim, _, _ = self._geo[nome]
        return x_ini + (x_fim - x_ini) * min(posicao, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA

    def _deslocar(self, tag, dx):
        """Soma dx ao x de todas as peças com a tag, usando .coords()."""
        for item in self.pista.find_withtag(tag):
            pontos = self.pista.coords(item)
            self.pista.coords(item, *[v + dx if i % 2 == 0 else v for i, v in enumerate(pontos)])

    def _animar_pista(self, antes, depois, quadro=0, ao_fim=None):
        """Desliza os robôs da posição antiga para a nova com .coords(), desacelerando no fim."""
        try:
            if not self.pista.winfo_exists():
                return
            if quadro >= QUADROS_ANIMACAO:
                self._id_anim = self._anim = None
                self.desenhar_pista()
                if ao_fim:
                    ao_fim()
                return
            t = (quadro + 1) / QUADROS_ANIMACAO
            t = 1 - (1 - t) ** 3
            novas = {nome: antes[nome] + (depois[nome] - antes[nome]) * t for nome in antes}
            for nome, posicao in novas.items():
                x_ini, _, meio, _ = self._geo[nome]
                x = self._x_pista(nome, posicao)
                self._deslocar(f"robo_{nome}", x - self._x_pista(nome, self._anim[nome]))
                self.pista.coords(f"barra_{nome}", x_ini, meio, x, meio)
                self.pista.itemconfigure(f"barra_{nome}", state="normal" if x > x_ini else "hidden")
                self.pista.itemconfigure(f"pos_{nome}", text=f"Posição {round(posicao)}")
            self._anim = novas
            self._id_anim = self.raiz.after(INTERVALO_ANIMACAO_MS, self._animar_pista, antes, depois,
                                            quadro + 1, ao_fim)
        except tk.TclError:
            self._id_anim = self._anim = None

    def _efeitos_da_rodada(self, relatorio):
        """Partículas do Turbo e da pane, no fim do deslize."""
        self._particulas(relatorio)

    def _particulas(self, relatorio):
        c, tag = self.pista, f"particulas_{relatorio.rodada}"
        for t in relatorio.turnos:
            turbo = t.bonus_turbo or t.evento_efetivo in TURBOS
            if not (turbo or t.evento_efetivo == "Pane") or t.nome not in self._geo:
                continue
            cores = CORES_PARTICULAS["turbo" if turbo else "pane"]
            meio, raio = self._geo[t.nome][2:]
            x = self._x_pista(t.nome, t.depois)
            for _ in range(10):
                px = x + random.uniform(-2.5, 2.5) * raio
                py = meio + random.uniform(-1.6, 1.6) * raio
                r = random.uniform(0.2, 0.45) * raio
                forma = c.create_oval if random.random() < 0.5 else c.create_rectangle
                forma(px - r, py - r, px + r, py + r, fill=random.choice(cores), outline="", tags=tag)
        self.raiz.after(DURACAO_PARTICULAS_MS, self._apagar_particulas, tag)

    def _apagar_particulas(self, tag):
        try:
            self.pista.delete(tag)
        except tk.TclError:
            pass

    def _marcar_eventos(self, c, x_ini, x_fim, meio, espessura, turnos):
        """Marcadores acima da barra: triângulo verde = turbo, losango vermelho = armadilha
        (pane, óleo ou buraco). Ficam onde o robô estava ao fim da rodada em que o evento ocorreu."""
        s = max(4, espessura // 2 + 1)
        y = meio - espessura // 2 - s - 2
        for t in turnos:
            x = x_ini + (x_fim - x_ini) * min(t.depois, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
            if t.bonus_turbo or t.evento_efetivo in TURBOS:
                c.create_polygon(x - s, y + s, x + s, y + s, x, y - s, fill=COR_ACERTO_TEXTO, outline="")
            elif t.evento_efetivo in OBSTACULOS:
                c.create_polygon(x, y - s, x + s, y, x, y + s, x - s, y, fill=CORES_RESULTADO_TEXTO["Derrota"],
                                 outline="")

    def _foco_atual(self):
        try:
            return self.raiz.focus_get()
        except (KeyError, tk.TclError):
            return None

    def _ao_trocar_aba(self, _evento=None):
        if self.abas.index(self.abas.select()) == 0:
            self.abas.tab(0, text="Último relatório")
    def abrir_desafio(self):
        if self.partida is None or self.partida.finalizada or self.partida.desafio.respondido:
            return
        if self.dialogo is None:
            self.dialogo = DialogoDesafio(self, self.partida)

    def depois_de_responder(self, acertou):
        if acertou:
            sons.tocar("acerto")
            self.mostrar("Resposta correta: +1 crédito.", estilo="sucesso")
        else:
            self.mostrar("Resposta incorreta: nenhum crédito foi descontado nem a posição mudou.",
                         estilo="alerta")
        self.atualizar()

    def comprar(self, beneficio, alvo=None):
        if self.partida is None:
            self.mostrar("Inicie a corrida antes de comprar um benefício.", erro=True)
            return
        try:
            self.partida.comprar(beneficio, alvo=alvo)
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        sons.tocar("cash")
        destino = (f"O robô {alvo} ficará parado na próxima rodada." if beneficio == "Pulso" else
                   "Sua posição anterior foi restaurada." if beneficio == "Rebobinar" else
                   f"Será aplicado ao seu robô {self.nome_exibicao(self.partida.jogador)} na próxima rodada.")
        self.mostrar(f"{beneficio} comprado por {creditos(CUSTO_BENEFICIO[beneficio])}. {destino}",
                     estilo="sucesso")
        self.atualizar()
    def nova_partida(self):
        if self.dialogo is not None:
            return
        if self.partida is not None and not self.partida.finalizada:
            if not self.confirmar("Nova partida", "A corrida em andamento será descartada. Continuar?"):
                return
        self._cancelar_animacao()
        self.partida = None
        self._partida_recompensada = None
        self._recompensa_da_partida = None
        self.nome_personalizado = ""
        self.var_nome_robo.set("")
        self.mostrar("Escolha o robô (pode ser outro) e clique em Iniciar corrida.")
        self.atualizar()

    def zerar_estatisticas(self):
        if self.confirmar("Zerar estatísticas", "Apagar as estatísticas de todas as partidas?"):
            self.estatisticas.zerar()
            self._salvar_config()
            self.atualizar()

    def confirmar(self, titulo, texto):
        janela = tk.Toplevel(self.raiz)
        sem_bordas(janela)
        janela.transient(self.raiz)
        janela.configure(bg=COR_PAGINA)
        janela.resizable(False, False)
        resultado = {"valor": False}
        quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=20)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text=titulo, style="Titulo.TLabel").pack(anchor="w", pady=(0, 10))
        ttk.Label(quadro, text=texto, style="Campo.TLabel", wraplength=420).pack(anchor="w", pady=(0, 18))
        botoes = ttk.Frame(quadro, style="Pagina.TFrame")
        botoes.pack(fill="x")
        def fechar(valor=False):
            resultado["valor"] = valor
            janela.destroy()
        BotaoRedondo(botoes, self, "Sim", lambda: fechar(True), "sucesso").pack(side="right", padx=(8, 0))
        BotaoRedondo(botoes, self, "Não", fechar, "neutro").pack(side="right")
        janela.bind("<Escape>", lambda _e: fechar())
        janela.protocol("WM_DELETE_WINDOW", fechar)
        posicionar(janela, self.raiz)
        sem_bordas(janela)
        janela.grab_set()
        self.raiz.wait_window(janela)
        return resultado["valor"]

    def pedir_caminho(self, extensao, nome_inicial):
        janela = tk.Toplevel(self.raiz)
        sem_bordas(janela)
        janela.title("Salvar arquivo")
        janela.transient(self.raiz)
        janela.configure(bg=COR_PAGINA)
        janela.geometry("560x430")
        atual = os.getcwd()
        resultado = {"caminho": ""}
        quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=14)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text="Salvar arquivo", style="Titulo.TLabel").pack(anchor="w", pady=(0, 8))
        var_pasta = tk.StringVar(value=atual)
        entrada_pasta = ttk.Entry(quadro, textvariable=var_pasta)
        entrada_pasta.pack(fill="x", pady=(0, 8))
        lista = tk.Listbox(quadro, bg=COR_BLOCO, fg=COR_TEXTO, selectbackground=COR_ACENTO,
                           relief="flat", highlightthickness=1, highlightbackground=COR_BORDA)
        lista.pack(fill="both", expand=True)
        var_nome = tk.StringVar(value=nome_inicial)
        linha_nome = ttk.Frame(quadro, style="Pagina.TFrame")
        linha_nome.pack(fill="x", pady=8)
        ttk.Label(linha_nome, text="Nome:", style="Campo.TLabel").pack(side="left", padx=(0, 8))
        entrada_nome = ttk.Entry(linha_nome, textvariable=var_nome)
        entrada_nome.pack(side="left", fill="x", expand=True)
        def popular(pasta=None):
            caminho = os.path.abspath(pasta or var_pasta.get())
            if not os.path.isdir(caminho):
                return
            var_pasta.set(caminho)
            lista.delete(0, "end")
            try:
                nomes = sorted(os.listdir(caminho), key=lambda nome: (not os.path.isdir(os.path.join(caminho, nome)), nome.casefold()))
            except OSError:
                nomes = []
            for nome in nomes:
                lista.insert("end", ("📁 " if os.path.isdir(os.path.join(caminho, nome)) else "") + nome)
        def abrir_selecionado(_evento=None):
            selecionado = lista.curselection()
            if not selecionado:
                return
            nome = lista.get(selecionado[0]).removeprefix("📁 ")
            caminho = os.path.join(var_pasta.get(), nome)
            if os.path.isdir(caminho):
                popular(caminho)
            else:
                var_nome.set(nome)
        def salvar():
            nome = var_nome.get().strip()
            if not nome:
                self.mostrar("Digite um nome para o arquivo.", erro=True)
                return
            if not nome.lower().endswith(extensao.lower()):
                nome += extensao
            caminho = os.path.join(var_pasta.get(), nome)
            if os.path.exists(caminho) and not self.confirmar("Substituir arquivo", "Este arquivo já existe. Deseja substituí-lo?"):
                return
            resultado["caminho"] = caminho
            janela.destroy()
        lista.bind("<Double-Button-1>", abrir_selecionado)
        lista.bind("<Return>", abrir_selecionado)
        botoes = ttk.Frame(quadro, style="Pagina.TFrame")
        botoes.pack(fill="x")
        BotaoRedondo(botoes, self, "Salvar", salvar, "sucesso").pack(side="right")
        BotaoRedondo(botoes, self, "Cancelar", janela.destroy, "neutro").pack(side="right", padx=(0, 8))
        janela.bind("<Escape>", lambda _e: janela.destroy())
        janela.protocol("WM_DELETE_WINDOW", janela.destroy)
        popular(atual)
        posicionar(janela, self.raiz)
        sem_bordas(janela)
        janela.grab_set()
        self.raiz.wait_window(janela)
        return resultado["caminho"]

    def salvar_txt(self):
        self._exportar(".txt", "historico_speedpulse.txt", exportacao.exportar_txt)

    def salvar_csv(self):
        self._exportar(".csv", "dados_speedpulse.csv", exportacao.exportar_csv)

    def _exportar(self, extensao, nome, funcao):
        caminho = self.pedir_caminho(extensao, nome)
        if not caminho:
            return
        try:
            funcao(self.partida, caminho)
        except OSError as erro:
            self.mostrar(f"Não foi possível salvar o arquivo: {erro}", erro=True)
            return
        self.mostrar(f"Arquivo salvo em {caminho}.", estilo="sucesso")

    # ----- atualização da tela a partir do estado -----
    def atualizar(self):
        p = self.partida
        em_andamento = p is not None and not p.finalizada
        self._mostrar_preparacao(p is None)
        estado_preparo = "normal" if p is None else "disabled"
        for radio in self.radios:
            radio.configure(state=estado_preparo)
        self.entrada_semente.configure(state=estado_preparo)
        self._atualizar_nome_entrada()
        self.dica_semente.configure(
            text=("Robô e código ficam bloqueados durante a corrida. Use “Nova partida” para mudar."
                  if p is not None else
                  "Um número inteiro repete exatamente a mesma corrida. Em branco, o código é sorteado."))
        self._atualizar_painel(p)
        for nome in ROBOS:
            posicao = p.posicao_de(nome) if p else 0
            self.posicoes_resumo[nome].set(f"Posição: {posicao} / {LINHA_DE_CHEGADA}")
            self._desenhar_resumo_robo(nome)
        self._atualizar_desafio_e_beneficios(p, em_andamento)
        self._atualizar_textos(p)
        self.desenhar_pista()
        if p is not None and p.finalizada:
            self.botao_principal.configure(text="Corrida encerrada", image="", state="disabled")
        else:
            self.botao_principal.configure(
                text="Iniciar corrida (Enter)" if p is None else "Avançar rodada (Enter)",
                image=self.seta, state="normal")
        tem_relatorios = p is not None and bool(p.relatorios)
        for botao in (self.botao_txt, self.botao_csv):
            botao.configure(state="normal" if tem_relatorios else "disabled")
        self._sincronizar_musica()

    @staticmethod
    def _pintar_marca(marca, cor):
        marca.delete("all")
        if cor:
            desenhar_robo(marca, 8, 8, 18, cor, fundo=COR_BLOCO)
        else:
            marca.create_oval(2, 2, 14, 14, fill=COR_SUPERFICIE_DESABILITADA, outline=COR_LINHA_SUAVE, width=1)

    def _atualizar_painel(self, p):
        escolhido = p.jogador if p else self.var_robo.get()
        c = self.campos
        c["Rodada"].set(str(p.rodada) if p else "0")
        self.dicas["Rodada"].set("Aguardando a largada" if p is None else
                                 "Corrida encerrada" if p.finalizada else "Em andamento")
        c["Seu robô"].set(f"{self.nome_exibicao(escolhido)} (VOCÊ)" if escolhido else "nenhum escolhido ainda")
        self._pintar_marca(self.marcas["Seu robô"], ROBOS.get(escolhido))
        lider_unico = None
        if p is None or p.rodada == 0:
            c["Líder"].set("Ninguém ainda")
            self.dicas["Líder"].set("Todos na largada")
        else:
            lideres = p.lideres()
            nomes = ", ".join(self.nome_exibicao(r.nome) for r in lideres)
            if len(lideres) == 1:
                lider_unico = lideres[0].nome
                c["Líder"].set(f"{nomes} ({lideres[0].posicao})")
                self.dicas["Líder"].set("É o seu robô" if lideres[0].nome == p.jogador else "Adversário")
            else:
                c["Líder"].set(f"empate entre {nomes} ({lideres[0].posicao})")
                self.dicas["Líder"].set("Empate na frente")
        self._pintar_marca(self.marcas["Líder"], ROBOS.get(lider_unico))
        c["Acertos"].set(str(p.carteira.acertos) if p else "0")
        c["Créditos"].set(str(p.carteira.creditos) if p else "0")
        c["Equipado"].set((p.carteira.equipado or "nenhum") if p else "nenhum")
        c["Semente usada"].set(str(p.semente) if p else "definida ao iniciar")
        if p is not None and p.finalizada:
            self.faixa_resultado.configure(text=f"{p.resultado.upper()}! {p.descricao_resultado}",
                                           fill=CORES_RESULTADO[p.resultado])
            self.faixa_resultado.grid()
        else:
            self.faixa_resultado.grid_remove()

    def _atualizar_desafio_e_beneficios(self, p, em_andamento):
        neutro = dict(fill=None, fg=COR_MUDO, padx=0, pady=0)
        if p is None:
            texto, visual = "O desafio da primeira rodada aparece quando a corrida começar.", neutro
        elif p.finalizada:
            texto, visual = "Corrida encerrada: novos desafios e compras estão bloqueados.", neutro
        elif p.desafio.respondido:
            if p.desafio.acertou:
                texto = "Respondido corretamente: +1 crédito. Só há uma resposta por rodada."
                visual = dict(fill=SELO_SUCESSO[0], fg=SELO_SUCESSO[1], padx=14, pady=9)
            else:
                texto = "Respondido incorretamente: nenhum crédito. Só há uma resposta por rodada."
                visual = dict(fill=SELO_ERRO[0], fg=SELO_ERRO[1], padx=14, pady=9)
        else:
            texto, visual = "Responder é opcional e cada acerto vale 1 crédito.", neutro
        self.texto_desafio.configure(text=texto, **visual)
        if em_andamento:
            self.selo_rodada.configure(text=f"Rodada {p.rodada + 1}")
            self.selo_rodada.pack(side="left", padx=(0, 6), before=self.selos_linha.winfo_children()[1])
        else:
            self.selo_rodada.pack_forget()
        disponivel = em_andamento and not p.desafio.respondido
        self.botao_responder.configure(state="normal" if disponivel else "disabled")
        if getattr(self, "saldo_loja", None) and self.saldo_loja.winfo_exists():
            self.saldo_loja.configure(text=f"Saldo: {p.carteira.creditos if p else 0} créditos")
        for nome, botao in self.botoes_beneficio.items():
            pode, comprado = False, False
            if not em_andamento:
                status, cores = "Indisponível: não há corrida em andamento.", SELO_NEUTRO
            elif p.carteira.equipado == nome:
                status, cores, comprado = "Comprado: será aplicado na próxima rodada.", SELO_ACENTO, True
            elif p.carteira.equipado:
                status, cores = "Indisponível: já há um benefício equipado para a próxima rodada.", SELO_NEUTRO
            elif nome == "Rebobinar" and not p.relatorios:
                status, cores = "Bloqueado: ainda não há rodada para rebobinar.", SELO_ALERTA
            elif nome == "Rebobinar" and p.carteira.creditos < CUSTO_BENEFICIO[nome]:
                falta = p.carteira.faltam_para(nome)
                status, cores = f"Bloqueado: faltam {creditos(falta)}.", SELO_ALERTA
            elif p.carteira.creditos < CUSTO_BENEFICIO[nome]:
                falta = p.carteira.faltam_para(nome)
                status = (f"Bloqueado: {'falta' if falta == 1 else 'faltam'} {creditos(falta)} "
                          f"(você tem {creditos(p.carteira.creditos)}).")
                cores = SELO_ALERTA
            else:
                status, cores, pode = "Disponível: você tem créditos suficientes.", SELO_SUCESSO, True
            self.status_beneficio[nome].configure(text=status, fill=cores[0], fg=cores[1])
            botao.configure(state="normal" if pode else "disabled", text="Comprado" if comprado else "Comprar")
        self.botao_loja.configure(text=f"LOJA · saldo {p.carteira.creditos if p else 0} créditos")
    def _atualizar_textos(self, p):
        if p is not None and p.relatorios:
            ultimo = exportacao.relatorio_em_texto(p.relatorios[-1], p.jogador, p.apelido)
        else:
            ultimo = "Nenhuma rodada jogada ainda. O relatório de cada rodada aparece aqui."
        historico = exportacao.historico_em_texto(p) if p else "Nenhuma partida em andamento."
        e = self.estatisticas
        self._definir_texto(self.texto_ultimo, ultimo)
        self._definir_texto(self.texto_historico, historico, rolar_ao_fim=True)
        self.est["Partidas"].set(str(e.partidas))
        self.est["Vitórias"].set(str(e.vitorias))
        self.est["Derrotas"].set(str(e.derrotas))
        self.est["Empates"].set(str(e.empates))
        self.est["Segundos"].set(str(e.segundos))
        self.est["Terceiros"].set(str(e.terceiros))
        self.est["Média"].set(f"{e.media_rodadas:.1f}".replace(".", ","))
        self._desenhar_barra_estatisticas()

    def _definir_texto(self, widget, conteudo, rolar_ao_fim=False):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", conteudo)
        self._aplicar_tags(widget, conteudo)
        widget.configure(state="disabled")
        widget.see("end" if rolar_ao_fim else "1.0")

    def _aplicar_tags(self, widget, conteudo):
        """Só estiliza o texto (títulos, nomes dos robôs, resultado); o conteúdo não muda."""
        for tag in widget.tag_names():
            if tag != "sel":
                widget.tag_remove(tag, "1.0", "end")
        p = self.partida
        exibidos = {nome: (p.nome_de(nome) if p else nome) for nome in ROBOS}
        rotulos = ("Desafio:", "Destino:", "Efeito do benefício:", "Saldo:", "Jogador:", "Semente:",
                   "Rodadas jogadas:", "Resultado final:")
        for numero, linha in enumerate(conteudo.split("\n"), start=1):
            inicio, fim = f"{numero}.0", f"{numero}.end"
            if linha.startswith(("RELATÓRIO DA RODADA", "HISTÓRICO DA PARTIDA")):
                widget.tag_add("titulo", inicio, fim)
            elif linha.startswith("RESULTADO FINAL"):
                for resultado in CORES_RESULTADO:
                    if f": {resultado}." in linha:
                        widget.tag_add(f"res_{resultado}", inicio, fim)
            elif linha.startswith("Créditos não utilizados"):
                widget.tag_add("suave", inicio, fim)
            elif linha.startswith(rotulos):
                limite = linha.index(":") + 1
                widget.tag_add("rotulo", inicio, f"{numero}.{limite}")
                for resultado in CORES_RESULTADO:
                    if linha.startswith("Resultado final:") and f": {resultado}." in linha:
                        widget.tag_add(f"res_{resultado}", f"{numero}.{limite}", fim)
            else:
                for nome, exibido in exibidos.items():
                    if linha.startswith((f"{exibido}:", f"{exibido} (VOCÊ):")):
                        widget.tag_add(f"robo_{nome}", inicio, f"{numero}.{linha.index(':')}")
    def _desenhar_barra_estatisticas(self, _evento=None):
        c = self.barra_estatisticas
        c.delete("all")
        largura, altura = max(c.winfo_width(), 100), int(c.cget("height"))
        e = self.estatisticas
        if e.partidas == 0:
            retangulo_arredondado(c, 1, 1, largura - 1, altura - 1, altura / 2, fill=COR_BLOCO,
                                  outline=COR_BORDA)
            c.create_text(largura / 2, altura / 2, text="Nenhuma partida concluída ainda",
                          font=self.fonte_pequena, fill=COR_MUDO)
            return
        segmentos = [(q, cor) for q, cor in ((e.vitorias, CORES_RESULTADO["Vitória"]),
                                             (e.derrotas, CORES_RESULTADO["Derrota"]),
                                             (e.empates, CORES_RESULTADO["Empate"])) if q]
        # Pontas arredondadas na cor do primeiro e do último trecho; o meio é reto.
        c.create_oval(1, 1, altura - 1, altura - 1, fill=segmentos[0][1], outline="")
        c.create_oval(largura - altura + 1, 1, largura - 1, altura - 1, fill=segmentos[-1][1], outline="")
        x, total = 1, largura - 2
        for quantidade, cor in segmentos:
            fim = x + total * quantidade / e.partidas
            ini_reto, fim_reto = max(x, 1 + altura / 2), min(fim, largura - 1 - altura / 2)
            if fim_reto > ini_reto:
                c.create_rectangle(ini_reto, 1, fim_reto, altura - 1, fill=cor, outline="")
            if x > 1:
                c.create_line(x, 1, x, altura - 1, fill=COR_CARTAO, width=2)
            x = fim
    def _pilula(self, c, x, y, texto, fundo, cor, contorno=None):
        selo = self.fonte_selo
        largura, altura = selo.measure(texto) + 14, selo.metrics("linespace") + 4
        retangulo_arredondado(c, x, y - altura / 2, x + largura, y + altura / 2, altura / 2, fill=fundo,
                              outline=contorno or fundo)
        c.create_text(x + largura / 2, y, text=texto, font=selo, fill=cor)
        return largura

    @staticmethod
    def _etiqueta_turno(t):
        """(texto, (fundo, cor)) do selo de evento de um robô na última rodada."""
        bloqueado = bool(t.escudo) and t.escudo.startswith("bloqueou")
        if t.bonus_turbo:
            base, cores = "Turbo comprado", SELO_SUCESSO
        elif bloqueado:
            base, cores = f"Escudo × {t.evento}", SELO_ACENTO
        else:
            base = t.evento
            if t.evento_efetivo in ("Turbo", "Super Turbo"):
                cores = SELO_SUCESSO
            elif t.evento_efetivo in OBSTACULOS:
                cores = SELO_ERRO
            else:
                cores = SELO_NEUTRO
        variacao = "0" if t.variacao == 0 else f"{t.variacao:+d}"
        return f"{base} {variacao}", cores

    def desenhar_pista(self, _evento=None):
        c = self.pista
        c.delete("all")
        self._geo = {}
        negrito, pequena, selo = self.fonte_negrito, self.fonte_pequena, self.fonte_selo
        linha, linha_p, linha_s = (f.metrics("linespace") for f in (negrito, pequena, selo))
        nomes = list(ROBOS)
        p = self.partida
        jogador = p.jogador if p else self.var_robo.get()
        lideres = {r.nome for r in p.lideres()} if p is not None and p.rodada > 0 else set()
        largura = max(c.winfo_width(), 300)

        raio = max(8, int(linha * 0.45))      # marcador do robô sobre a barra
        tam_robo = max(25, int(linha * 1.3))  # mesmo tamanho para o ícone do nome e para o marcador
        ponto = max(6, int(linha * 0.32))     # bolinha ao lado do nome
        x_ponto = 12 + ponto
        x_nome = x_ponto + ponto + 8
        larg_voce, larg_lider = selo.measure("VOCÊ") + 14, selo.measure("LÍDER") + 14
        nomes_visuais = [self.nome_exibicao(n) for n in nomes]
        col_nome = max(max(negrito.measure(n) for n in nomes_visuais), larg_voce + 6 + larg_lider)
        # O que aconteceu com cada robô na última rodada vira um selo ao lado da posição.
        ultimo = p.relatorios[-1] if p is not None and p.relatorios else None
        etiquetas = {t.nome: self._etiqueta_turno(t) for t in ultimo.turnos} if ultimo else {}
        larg_etiqueta = max((selo.measure(texto) + 14 for texto, _ in etiquetas.values()), default=0)
        col_pos = max(negrito.measure(f"Posição {LINHA_DE_CHEGADA}"), selo.measure("Chegou"),
                      pequena.measure(f"de {LINHA_DE_CHEGADA}"), larg_etiqueta)
        x_pos = largura - 12
        x_ini = x_nome + col_nome + 18 + raio
        x_fim = x_pos - col_pos - 18 - raio

        topo = linha + 16
        faixa = int(max(linha + linha_s + 22, linha * 2.7))
        altura = topo + faixa * len(nomes) + 4
        if self._altura_pista != altura:
            self._altura_pista = altura
            c.configure(height=altura)
            self.raiz.after_idle(self.area.ajustar)

        # Rótulos da largada e da chegada (a versão mais curta que couber no espaço)
        for esquerda, direita in ((f"LARGADA (0)", f"CHEGADA ({LINHA_DE_CHEGADA})"),
                                  ("LARGADA", "CHEGADA"), ("0", str(LINHA_DE_CHEGADA))):
            if (x_fim - x_ini) > (negrito.measure(esquerda) + negrito.measure(direita)) / 2 + 10:
                break
        c.create_text(x_ini, 6, text=esquerda, anchor="n", font=negrito, fill=COR_MUDO)
        c.create_text(x_fim, 6, text=direita, anchor="n", font=negrito, fill=COR_MUDO)

        # Eventos de rodadas anteriores viram marcadores (o da rodada em animação espera o fim do deslize)
        rodadas = [] if p is None else (p.relatorios[:-1] if self._anim is not None else p.relatorios)
        for i, nome in enumerate(nomes):
            y0 = topo + i * faixa
            meio = y0 + faixa // 2 - 2
            self._geo[nome] = (x_ini, x_fim, meio, raio)
            eh_jogador, eh_lider = nome == jogador, nome in lideres
            retangulo_arredondado(c, 2, y0 + 1, largura - 2, y0 + faixa - 5, 22,
                                  fill=COR_ACENTO_CLARO if eh_jogador else COR_BLOCO,
                                  outline=COR_ACENTO if eh_jogador else COR_BORDA,
                                  width=2 if eh_jogador else 1)
            # Nome, marcador colorido e etiquetas de jogador e líder
            tem_selos = eh_jogador or eh_lider
            y_nome = meio - linha_s * 0.7 if tem_selos else meio
            desenhar_robo(c, x_ponto, y_nome, tam_robo, ROBOS[nome], fundo=COR_ACENTO_CLARO if eh_jogador else COR_BLOCO)
            c.create_text(x_nome, y_nome, text=self.nome_exibicao(nome), anchor="w", font=negrito, fill=COR_TEXTO)
            x_selo = x_nome
            if eh_jogador:
                x_selo += self._pilula(c, x_selo, meio + linha * 0.55, "VOCÊ", COR_ACENTO, COR_BRANCO) + 6
            if eh_lider:
                self._pilula(c, x_selo, meio + linha * 0.55, "LÍDER", SELO_ALERTA[0], SELO_ALERTA[1],
                             contorno="#FCD34D")
            # Posição atual, tirada da partida
            posicao = p.posicao_de(nome) if p else 0
            if self._anim is not None and nome in self._anim:
                posicao = self._anim[nome]  # durante a animação, a posição é decimal
            chegou = posicao >= LINHA_DE_CHEGADA
            c.create_text(x_pos, meio - linha_p * 0.45, text=f"Posição {round(posicao)}", anchor="e",
                          font=negrito, fill=COR_TEXTO, tags=f"pos_{nome}")
            if chegou:
                c.create_text(x_pos, meio + linha * 0.55, text="Chegou", anchor="e", font=selo,
                              fill=COR_ACERTO_TEXTO)
            elif nome in etiquetas:
                texto_et, (fundo_et, cor_et) = etiquetas[nome]
                self._pilula(c, x_pos - (selo.measure(texto_et) + 14), meio + linha * 0.55, texto_et,
                             fundo_et, cor_et)
            else:
                c.create_text(x_pos, meio + linha * 0.55, text=f"de {LINHA_DE_CHEGADA}", anchor="e",
                              font=pequena, fill=COR_MUDO)
            # Barra de progresso
            x = x_ini + (x_fim - x_ini) * min(posicao, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
            espessura = max(8, int(linha * 0.4))
            # Trilho escuro com contorno claro: separa a barra do fundo da linha. A espessura e a
            # posição são as de antes; o border-radius de 8px numa barra tão fina vira ponta
            # totalmente redonda (capstyle round), igual nas duas pontas do trilho e do preenchimento.
            c.create_line(x_ini, meio, x_fim, meio, fill=COR_TRILHO_BORDA, width=espessura, capstyle="round")
            c.create_line(x_ini, meio, x_fim, meio, fill=COR_PAGINA, width=max(1, espessura - 2), capstyle="round")
            for marca in range(0, LINHA_DE_CHEGADA + 1, 5):
                xm = x_ini + (x_fim - x_ini) * marca / LINHA_DE_CHEGADA
                c.create_line(xm, meio + espessura // 2 + 3, xm, meio + espessura // 2 + 3 + max(3, espessura // 2),
                              fill=COR_LINHA_SUAVE)
            # trecho já percorrido, na cor do robô (sempre criado: a animação mexe nele com .coords())
            c.create_line(x_ini, meio, x, meio, fill=ROBOS[nome], width=espessura, capstyle="round",
                          tags=f"barra_{nome}", state="normal" if x > x_ini else "hidden")
            self._marcar_eventos(c, x_ini, x_fim, meio, espessura,
                                 [t for r in rodadas for t in r.turnos if t.nome == nome])
            if eh_jogador:
                c.create_oval(x - raio - 4, meio - raio - 4, x + raio + 4, meio + raio + 4,
                              outline=COR_ACENTO, width=2, tags=("marcador", f"robo_{nome}"))
            antes_do_robo = len(c.find_all())
            desenhar_robo(c, x, meio, tam_robo, ROBOS[nome], fundo=COR_BLOCO)
            for peca in c.find_all()[antes_do_robo:]:
                c.addtag_withtag(f"robo_{nome}", peca)
        # Linha de largada tracejada e linha de chegada quadriculada
        fundo = topo + faixa * len(nomes) - 6
        c.create_line(x_ini, topo - 2, x_ini, fundo, fill=COR_LINHA_SUAVE, dash=(4, 3), width=2)
        lado = 6
        for j, y in enumerate(range(int(topo), int(fundo), lado)):
            for k in range(2):
                cor = COR_PAGINA if (j + k) % 2 == 0 else COR_QUADRICULA_CLARA
                c.create_rectangle(x_fim - lado + k * lado, y, x_fim + k * lado, min(y + lado, fundo),
                                   fill=cor, outline="")
        c.tag_raise("marcador")  # os marcadores ficam acima da linha de chegada

    # ----- visibilidade da preparação, ajuda, atalhos e persistência -----
    def _mostrar_preparacao(self, visivel):
        """O card «Preparar a partida» some quando a corrida começa e volta em «Nova partida»."""
        if visivel == self._preparacao_visivel:
            return
        self._preparacao_visivel = visivel
        self._dispor(self._modo)
        self.raiz.after_idle(self.area.ajustar)

    def _mover_radio(self, indice, passo):
        """Setas ← e → trocam o robô escolhido (como um grupo de botões de rádio)."""
        if str(self.radios[indice].cget("state")) == "normal":
            novo = self.radios[(indice + passo) % len(self.radios)]
            novo.focus_set()
            novo.invoke()
        return "break"

    def mostrar_ajuda(self):
        if self._ajuda is not None:
            self._ajuda.lift()
            return
        self._ajuda = JanelaAjuda(self, exportacao.regras_em_texto())

    def _atalho(self, funcao):
        """Cria o tratador de uma tecla de atalho. Não age enquanto a pessoa digita num campo."""
        def tratar(evento):
            if self.dialogo is not None or isinstance(evento.widget, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text)):
                return None
            funcao()
            return "break"
        return tratar

    def _comprar_atalho(self, beneficio):
        if self.partida is not None and not self.partida.finalizada:
            self.comprar(beneficio)

    def _ligar_atalhos(self):
        atalhos = ((("d", "D"), self.abrir_desafio),
                   (("t", "T"), lambda: self._comprar_atalho("Turbo")),
                   (("e", "E"), lambda: self._comprar_atalho("Escudo")),
                   (("n", "N"), self.nova_partida),
                   (("F1",), self.mostrar_ajuda))
        for teclas, funcao in atalhos:
            for tecla in teclas:
                self.raiz.bind(f"<Key-{tecla}>", self._atalho(funcao))

    # ----- áudio -----
    def alternar_audio(self):
        """Botão ao lado do tamanho do texto: liga ou desliga música e efeitos."""
        self.audio_ativo = not self.audio_ativo
        sons.definir_ativo(self.audio_ativo)   # desligar para tudo na hora
        self.botao_som.definir(self.audio_ativo)
        self._sincronizar_musica()             # ligar no meio da corrida traz a música de volta
        self._salvar_config()

    def _sincronizar_musica(self):
        """A música toca enquanto há corrida em andamento; antes da largada e depois do fim, não."""
        p = self.partida
        sons.musica(p is not None and not p.finalizada)

    def _agendar_som_do_resultado(self, resultado, atraso):
        """Toca o som do resultado quando a animação acaba, junto com o relatório final.

        Com o áudio desligado nada é agendado, e o som só sai se a partida ainda for a mesma."""
        nome = SONS_DO_RESULTADO.get(resultado)
        if nome is None or not sons.esta_ativo():
            return
        partida = self.partida

        def tocar():
            if self.partida is partida:
                sons.tocar(nome)
        self.raiz.after(atraso, tocar)

    def _ao_mudar_tamanho(self):
        self.aplicar_tamanho(self.var_tamanho.get())
        self._salvar_config()

    def _salvar_config(self):
        if self._persistir:
            persistencia.salvar({"tamanho_texto": self.var_tamanho.get(),
                                 "audio_ativo": self.audio_ativo,
                                 "moedas_vitoria": self.moedas_vitoria,
                                 "estatisticas": self.estatisticas.para_dict()})

    def fechar_app(self):
        self._salvar_config()
        self.raiz.destroy()
