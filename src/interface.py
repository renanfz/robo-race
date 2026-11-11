"""Interface gráfica do RoboRace (Tkinter com widgets ttk).

A interface só mostra o estado de Partida e repassa as ações do jogador; nenhuma regra do jogo é
decidida aqui. Organização dos módulos de interface:
  tema.py      cores, tamanhos de texto, escolha de fonte e checagem de contraste
  widgets.py   botões, cartões, rótulos e campos desenhados à mão (Canvas)
  dialogos.py  desafio da rodada e janela «Como jogar»
  interface.py a janela principal (este arquivo)
"""
import math
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

from . import persistencia
from . import relatorio as exportacao
from .config import (ACRESCIMO_TURBO_COMPRADO, CUSTO_BENEFICIO, LINHA_DE_CHEGADA, OBSTACULOS, ROBOS,
                    AcaoInvalida, creditos)
from .corrida import Partida
from .dialogos import DialogoDesafio, JanelaAjuda, posicionar
from .relatorio import EstatisticasGerais
from .tema import (CORES_RESULTADO, CORES_RESULTADO_TEXTO, COR_ACENTO, COR_ACENTO_CLARO,
                   COR_ACENTO_TEXTO, COR_ACERTO_TEXTO, COR_BLOCO, COR_BORDA, COR_BORDA_FAIXA_FINAL,
                   COR_BORDA_PAINEL_FINAL, COR_BRANCO, COR_CARTAO, COR_ERRO, COR_LINHA_SUAVE,
                   COR_MUDO, COR_PAGINA, COR_QUADRICULA_CLARA, COR_SUPERFICIE_DESABILITADA,
                   COR_TEXTO, COR_TRILHO, COR_TRILHO_BORDA, SELO_ACENTO, SELO_ALERTA, SELO_ERRO,
                   SELO_NEUTRO, SELO_SUCESSO, TAMANHOS_DE_TEXTO, TAMANHO_INICIAL, clarear,
                   escolher_familia)
from .widgets import (AreaRolavel, BotaoRedondo, CampoArredondado, CartaoRedondo, CartaoRobo, Icone,
                     RotuloRedondo, desenhar_robo, retangulo_arredondado)

LARGURA_MINIMA = 460        # abaixo disso a página rola na horizontal em vez de cortar controles
LIMITE_DUAS_COLUNAS = 1080  # a partir daqui o painel vai para uma segunda coluna
ESPACO_LATERAL = 76         # margens somadas dos cartões, descontadas da largura dos textos
LIMITE_NOME = 24            # tamanho máximo do nome do robô
TEMPO_AVISO_MS = 9000       # avisos comuns somem sozinhos; erros ficam
QUADROS_ANIMACAO = 14
INTERVALO_ANIMACAO_MS = 30
ROTULOS_PAINEL = {"Semente usada": "Código da corrida"}

DESCRICAO_BENEFICIOS = {
    "Turbo": f"Soma {ACRESCIMO_TURBO_COMPRADO} posições ao seu robô depois do evento, mesmo se houver pane.",
    "Escudo": "Troca pane, óleo ou buraco por movimento normal e é gasto mesmo sem obstáculo.",
}


class RoboRaceApp:
    def __init__(self, raiz, persistir=False):
        self.raiz = raiz
        self.partida = None
        self.dialogo = None
        self._ajuda = None
        self.nome_personalizado = ""
        self._relatorio_popup_mostrado = False
        self.redimensionaveis = []
        self._rotulos_com_quebra = []
        self._quebras = {}
        self._altura_pista = None
        self._modo = None
        self._preparacao_visivel = True
        self._anim = None          # posições (decimais) mostradas durante a animação da pista
        self._id_anim = None
        self._id_aviso = None
        # Persistência (só quando pedida: o main.py liga; os testes não mexem no disco)
        self._persistir = persistir
        dados = persistencia.carregar() if persistir else {}
        self.estatisticas = EstatisticasGerais()
        self.estatisticas.de_dict(dados.get("estatisticas"))
        tamanho = dados.get("tamanho_texto")
        raiz.title("RoboRace — corrida e desafios de programação")
        raiz.geometry(f"1100x{min(900, raiz.winfo_screenheight() - 80)}")
        raiz.minsize(480, 360)
        raiz.configure(bg=COR_PAGINA)
        self._preparar_fontes()
        self._montar()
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
        for rotulo, coluna, sub, extra in self._rotulos_com_quebra:
            folga = extra() if callable(extra) else extra
            disponivel = largura_base * self._fracao(coluna) - ESPACO_LATERAL
            nova = max(90, int(disponivel * sub) - folga)
            if self._quebras.get(rotulo) != nova:
                self._quebras[rotulo] = nova
                rotulo.configure(wraplength=nova)
                mudou = True
        return mudou

    # ----- montagem dos widgets -----
    def _montar(self):
        self.raiz.columnconfigure(0, weight=1)
        self.raiz.rowconfigure(0, weight=1)
        self.area = AreaRolavel(self.raiz, LARGURA_MINIMA, self._ajustar_quebras)
        self.area.grid(row=0, column=0, sticky="nsew")
        c = self.area.conteudo
        self.cabecalho = ttk.Frame(c, style="Pagina.TFrame", padding=(12, 16, 12, 12))
        self.bloco_topo = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_topo.columnconfigure(0, weight=1)
        self.bloco_preparacao = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_preparacao.columnconfigure(0, weight=1)
        self.bloco_acoes = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_acoes.columnconfigure(0, weight=1)
        self.bloco_abas = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_abas.columnconfigure(0, weight=1)
        self.bloco_abas.rowconfigure(0, weight=1)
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
        for bloco in (self.cabecalho, self.bloco_topo, self.bloco_preparacao, self.bloco_acoes, self.bloco_abas):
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
            self.bloco_abas.grid(row=3, column=0, sticky="nsew", padx=(12, 6), pady=(0, 16))
            c.rowconfigure(3, weight=1)
        else:
            c.columnconfigure(0, weight=1)
            self.cabecalho.grid(row=0, column=0, sticky="ew")
            if self._preparacao_visivel:
                self.bloco_preparacao.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 8))
            self.bloco_topo.grid(row=2, column=0, sticky="nsew", padx=12)
            self.bloco_acoes.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 8))
            self.bloco_abas.grid(row=4, column=0, sticky="nsew", padx=12, pady=(0, 16))
            c.rowconfigure(4, weight=1)

    def _montar_cabecalho(self, quadro):
        quadro.columnconfigure(2, weight=1)
        Icone(quadro, "logo", COR_ACENTO, self, fundo=COR_PAGINA).grid(row=0, column=0, rowspan=2,
                                                                          padx=(0, 10))
        ttk.Label(quadro, text="RoboRace", style="Titulo.TLabel").grid(row=0, column=1, sticky="w")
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
        self.botao_ajuda = BotaoRedondo(ajustes, self, "Como jogar (F1)", self.mostrar_ajuda, "neutro",
                                        compacto=True, fundo=COR_PAGINA)
        self.botao_ajuda.grid(row=1, column=0, columnspan=3, sticky="e", pady=(6, 0))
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
            linha_nome, self, textvariable=self.var_nome_robo, width=22, validate="key",
            validatecommand=(self.raiz.register(lambda novo: len(novo) <= LIMITE_NOME), "%P"))
        self.entrada_nome_robo.pack(side="left", padx=(10, 0))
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
        self.entrada_nome_robo.configure(state="normal" if selecionado and self.partida is None else "disabled")
        if selecionado:
            self.entrada_nome_robo.configure()

    def nome_exibicao(self, nome):
        """Nome mostrado na tela: o apelido do robô do jogador, se houver."""
        if self.partida is not None:
            return self.partida.nome_de(nome)
        if hasattr(self, "var_robo") and nome == self.var_robo.get():
            personalizado = self.var_nome_robo.get().strip() if hasattr(self, "var_nome_robo") else ""
            return personalizado or nome
        return nome
    def _montar_resumo_robos(self, pai):
        """Cards compactos de progresso, vinculados às posições reais da partida."""
        self.resumo_robos = ttk.Frame(pai, style="Pagina.TFrame")
        self.resumo_robos.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.resumo_robos.columnconfigure((0, 1, 2), weight=1, uniform="resumo")
        self.posicoes_resumo = {}
        self.barras_resumo = {}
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
            ttk.Label(interior, text=nome, style="CartaoTitulo.TLabel").grid(row=0, column=2, sticky="w")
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
        self.botao_principal = BotaoRedondo(quadro, self, "", self.avancar, "principal", image=self.seta,
                                            grande=True)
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
        cartao, quadro, _ = self._cartao(pai, "Benefícios", "raio")
        cartao.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        quadro.columnconfigure(0, weight=1)
        self.botoes_beneficio, self.status_beneficio = {}, {}
        for i, nome in enumerate(CUSTO_BENEFICIO):
            custo = CUSTO_BENEFICIO[nome]
            cartao_item = CartaoRedondo(quadro, fill=COR_BLOCO, raio=14, fundo=COR_CARTAO)
            cartao_item.grid(row=i, column=0, sticky="ew", pady=(0 if i == 0 else 8, 0))
            item = cartao_item.interno
            item.columnconfigure(0, weight=1)
            nome_e_custo = tk.Frame(item, bg=COR_BLOCO)
            nome_e_custo.grid(row=0, column=0, sticky="w", padx=(10, 0), pady=(8, 0))
            Icone(nome_e_custo, "raio", COR_ACENTO, self, fundo=COR_BLOCO).pack(side="left", padx=(0, 6))
            tk.Label(nome_e_custo, text=nome, bg=COR_BLOCO, fg=COR_TEXTO, font=self.fonte_valor).pack(
                side="left")
            self._selo(nome_e_custo, f"{custo} crédito{'s' if custo != 1 else ''}", *SELO_NEUTRO,
                       ao_redor=COR_BLOCO).pack(side="left", padx=(8, 0))
            botao = BotaoRedondo(item, self, "Comprar", lambda n=nome: self.comprar(n), "sucesso",
                                 compacto=True, fundo=COR_BLOCO)
            botao.grid(row=0, column=1, rowspan=2, sticky="ne", padx=(6, 10), pady=8)
            largura_botao = lambda: self.fonte_negrito.measure("Comprado") + 30
            status = self._rotulo_redondo(item, "dir", extra=lambda: 44 + largura_botao(),
                                          fg=COR_MUDO, font=self.fonte_pequena, padx=11, pady=4,
                                          raio=16, fundo=COR_BLOCO)
            status.grid(row=1, column=0, sticky="w", padx=(10, 0), pady=(8, 0))
            self._rotulo(item, "dir", extra=22, classe=tk.Label, text=DESCRICAO_BENEFICIOS.get(nome, ""),
                         bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena, anchor="w").grid(
                row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 8))
            self.botoes_beneficio[nome], self.status_beneficio[nome] = botao, status
        self.texto_equipado = self._rotulo_redondo(quadro, "dir", extra=24, fg=COR_MUDO, padx=0, pady=0)
        self.texto_equipado.grid(row=len(CUSTO_BENEFICIO), column=0, sticky="ew", pady=(12, 0))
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
        self.est = {chave: tk.StringVar() for chave in ("Partidas", "Vitórias", "Derrotas", "Empates", "Média")}
        cabeca = ttk.Frame(aba)
        cabeca.grid(row=0, column=0, sticky="w")
        Icone(cabeca, "barras", COR_ACENTO, self).pack(side="left", padx=(0, 8))
        ttk.Label(cabeca, text="Resultados das partidas concluídas", style="Negrito.TLabel").pack(side="left")
        grade = ttk.Frame(aba)
        grade.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        itens = (("Partidas", None), ("Vitórias", CORES_RESULTADO["Vitória"]),
                 ("Derrotas", CORES_RESULTADO["Derrota"]), ("Empates", CORES_RESULTADO["Empate"]))
        for i, (chave, cor) in enumerate(itens):
            grade.columnconfigure(i, weight=1, uniform="est")
            cartao = CartaoRedondo(grade, fill=COR_BLOCO, raio=14, fundo=COR_CARTAO)
            cartao.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 4, 0 if i == 3 else 4))
            bloco = cartao.interno
            topo = tk.Frame(bloco, bg=COR_BLOCO)
            topo.pack(anchor="w", padx=10, pady=(8, 0))
            if cor:
                tk.Frame(topo, width=10, height=10, bg=cor).pack(side="left", padx=(0, 6))
            tk.Label(topo, text=chave, bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena).pack(side="left")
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
            self.nome_personalizado = self.var_nome_robo.get().strip()
            if len(self.nome_personalizado) > LIMITE_NOME:
                self.mostrar(f"O nome do robô deve ter no máximo {LIMITE_NOME} caracteres.", erro=True)
                return
            self._relatorio_popup_mostrado = False
            self._cancelar_animacao()
            self.partida = Partida(self.var_robo.get(), self._ler_semente(), apelido=self.nome_personalizado)
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"Corrida iniciada com o código {self.partida.semente}. Responda ao desafio "
                     "(opcional), compre um benefício se quiser e avance a rodada.", estilo="sucesso")
        self.atualizar()
    def avancar(self, _evento=None):
        if self.dialogo is not None:
            return
        if _evento is not None and isinstance(self._foco_atual(), ttk.Combobox):
            return  # com o seletor de tamanho em foco, o Enter não deve avançar a rodada
        if self.partida is None:
            self.iniciar()
            return
        antes = {r.nome: r.posicao for r in self.partida.robos}
        try:
            relatorio = self.partida.jogar_rodada()
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        if relatorio.resultado:
            self.estatisticas.registrar(relatorio.resultado, relatorio.rodada)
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
        self.atualizar()
        if mover:
            self._animar_pista(antes, depois)
        if relatorio.resultado:
            atraso = 120 + (QUADROS_ANIMACAO * INTERVALO_ANIMACAO_MS if mover else 0)
            self.raiz.after(atraso, self.mostrar_relatorio_final)

    # ----- animação da pista -----
    def _cancelar_animacao(self):
        if self._id_anim is not None:
            try:
                self.raiz.after_cancel(self._id_anim)
            except tk.TclError:
                pass
        self._id_anim = None
        self._anim = None

    def _animar_pista(self, antes, depois, quadro=0):
        """Move os robôs da posição antiga para a nova em alguns quadros (desacelerando no fim)."""
        try:
            if not self.pista.winfo_exists():
                return
            if quadro >= QUADROS_ANIMACAO:
                self._id_anim = self._anim = None
                self.desenhar_pista()
                return
            t = (quadro + 1) / QUADROS_ANIMACAO
            t = 1 - (1 - t) ** 3
            self._anim = {nome: antes[nome] + (depois[nome] - antes[nome]) * t for nome in antes}
            self.desenhar_pista()
            self._id_anim = self.raiz.after(INTERVALO_ANIMACAO_MS, self._animar_pista, antes, depois, quadro + 1)
        except tk.TclError:
            self._id_anim = self._anim = None

    def _foco_atual(self):
        try:
            return self.raiz.focus_get()
        except (KeyError, tk.TclError):
            return None

    def _ao_trocar_aba(self, _evento=None):
        if self.abas.index(self.abas.select()) == 0:
            self.abas.tab(0, text="Último relatório")
    def mostrar_relatorio_final(self):
        p = self.partida
        if p is None or not p.finalizada or self._relatorio_popup_mostrado:
            return
        self._relatorio_popup_mostrado = True
        respondidas = sum(r.desafio in ("Acerto", "Erro") for r in p.relatorios)
        certas = sum(r.desafio == "Acerto" for r in p.relatorios)
        erradas = sum(r.desafio == "Erro" for r in p.relatorios)
        janela = tk.Toplevel(self.raiz)
        janela.title("Resultado da corrida — RoboRace")
        janela.transient(self.raiz)
        janela.configure(bg=COR_PAGINA)
        janela.resizable(False, False)
        janela.grab_set()
        painel = CartaoRedondo(janela, fill=COR_CARTAO, borda=COR_BORDA_PAINEL_FINAL, raio=24,
                               fundo=COR_PAGINA, exato=True)
        painel.pack(padx=12, pady=12, fill="both", expand=True)
        corpo = painel.interno
        largura_texto = self.fonte_texto.measure("0") * 45
        # Selo com uma estrela desenhada no Canvas (não depende de a fonte ter o símbolo ★).
        selo = tk.Canvas(corpo, width=100, height=92, bg=COR_CARTAO, highlightthickness=0)
        selo.pack(pady=(10, 0))
        selo.create_oval(12, 4, 88, 80, fill="#6D28D9", outline="#A855F7", width=4)
        selo.create_oval(20, 12, 80, 72, fill="#7C3AED", outline="#C4B5FD", width=2)
        estrela = []
        for i in range(10):
            angulo = -math.pi / 2 + i * math.pi / 5
            raio = 26 if i % 2 == 0 else 11
            estrela += [50 + raio * math.cos(angulo), 42 + raio * math.sin(angulo)]
        selo.create_polygon(estrela, fill="#FDE047", outline="#FDE047")
        tk.Label(corpo, text=f"Bom trabalho, {p.apelido or p.jogador}!", bg=COR_CARTAO, fg=COR_TEXTO,
                 font=self.fonte_titulo, wraplength=largura_texto).pack(padx=28, pady=(8, 4))
        tk.Label(corpo, text="Confira o resultado da sua partida.", bg=COR_CARTAO, fg=COR_MUDO,
                 font=self.fonte_texto).pack(padx=24, pady=(0, 16))
        faixa = CartaoRedondo(corpo, fill=COR_ACENTO_CLARO, borda=COR_BORDA_FAIXA_FINAL, raio=12,
                              fundo=COR_CARTAO, exato=True)
        faixa.pack(fill="x", padx=22)
        # A descrição já nasce com o apelido do robô (Partida.nome_de): sem trocar texto depois.
        tk.Label(faixa.interno, text=f"Resultado: {p.resultado} — {p.descricao_resultado}", bg=COR_ACENTO_CLARO,
                 fg=COR_TEXTO, font=self.fonte_negrito, wraplength=largura_texto, justify="center",
                 padx=14, pady=8).pack(fill="x")
        linha = tk.Frame(corpo, bg=COR_CARTAO)
        linha.pack(padx=18, pady=20)
        metricas = (("Respondidas", respondidas, SELO_SUCESSO[0], SELO_SUCESSO[1], "#1F6B49"),
                    ("Corretas", certas, COR_ACENTO_CLARO, "#C4B5FD", COR_BORDA_FAIXA_FINAL),
                    ("Erradas", erradas, SELO_ERRO[0], SELO_ERRO[1], "#6B2A2A"))
        for titulo, valor, fundo, cor, contorno in metricas:
            cartao = CartaoRedondo(linha, fill=fundo, borda=contorno, raio=14, fundo=COR_CARTAO, exato=True)
            cartao.pack(side="left", padx=5)
            caixa = cartao.interno
            tk.Label(caixa, text=str(valor), bg=fundo, fg=cor, padx=11,
                     font=self.fonte_numero).pack(pady=(5, 0))
            tk.Label(caixa, text=titulo, bg=fundo, fg=cor, padx=11, font=self.fonte_pequena).pack(pady=(0, 5))
        if p.temas_errados:
            revisar = ", ".join(dict.fromkeys(p.temas_errados))
            tk.Label(corpo, text=f"Para revisar: {revisar}", bg=COR_CARTAO, fg=COR_MUDO, font=self.fonte_texto,
                     wraplength=largura_texto, justify="center").pack(padx=22, pady=(0, 14))
        botao = BotaoRedondo(corpo, self, "Continuar", janela.destroy, "principal", raio=12)
        botao.pack(fill="x", padx=22, pady=(0, 18))
        posicionar(janela, self.raiz, descida=max(20, (self.raiz.winfo_height() - janela.winfo_reqheight()) // 2))
        botao.focus_set()
        janela.bind("<Escape>", lambda _e: janela.destroy())
    def abrir_desafio(self):
        if self.partida is None or self.partida.finalizada or self.partida.desafio.respondido:
            return
        if self.dialogo is None:
            self.dialogo = DialogoDesafio(self, self.partida)

    def depois_de_responder(self, acertou):
        if acertou:
            self.mostrar("Resposta correta: +1 crédito.", estilo="sucesso")
        else:
            self.mostrar("Resposta incorreta: nenhum crédito foi descontado nem a posição mudou.",
                         estilo="alerta")
        self.atualizar()

    def comprar(self, beneficio):
        if self.partida is None:
            self.mostrar("Inicie a corrida antes de comprar um benefício.", erro=True)
            return
        try:
            self.partida.comprar(beneficio)
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"{beneficio} comprado por {creditos(CUSTO_BENEFICIO[beneficio])}. "
                     f"Será aplicado ao seu robô {self.nome_exibicao(self.partida.jogador)} na próxima rodada.",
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
        self.nome_personalizado = ""
        self._relatorio_popup_mostrado = False
        self.var_nome_robo.set("")
        self.mostrar("Escolha o robô (pode ser outro) e clique em Iniciar corrida.")
        self.atualizar()

    def zerar_estatisticas(self):
        if self.confirmar("Zerar estatísticas", "Apagar as estatísticas de todas as partidas?"):
            self.estatisticas.zerar()
            self._salvar_config()
            self.atualizar()

    def confirmar(self, titulo, texto):
        return messagebox.askyesno(titulo, texto)

    def pedir_caminho(self, extensao, nome_inicial):
        return filedialog.asksaveasfilename(defaultextension=extensao, initialfile=nome_inicial,
                                            filetypes=[(f"Arquivo {extensao}", f"*{extensao}")])

    def salvar_txt(self):
        self._exportar(".txt", "historico_roborace.txt", exportacao.exportar_txt)

    def salvar_csv(self):
        self._exportar(".csv", "dados_roborace.csv", exportacao.exportar_csv)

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
        for nome, botao in self.botoes_beneficio.items():
            pode, comprado = False, False
            if not em_andamento:
                status, cores = "Indisponível: não há corrida em andamento.", SELO_NEUTRO
            elif p.carteira.equipado == nome:
                status, cores, comprado = "Comprado: será aplicado na próxima rodada.", SELO_ACENTO, True
            elif p.carteira.equipado:
                status, cores = "Indisponível: já há um benefício equipado para a próxima rodada.", SELO_NEUTRO
            elif p.carteira.creditos < CUSTO_BENEFICIO[nome]:
                falta = p.carteira.faltam_para(nome)
                status = (f"Bloqueado: {'falta' if falta == 1 else 'faltam'} {creditos(falta)} "
                          f"(você tem {creditos(p.carteira.creditos)}).")
                cores = SELO_ALERTA
            else:
                status, cores, pode = "Disponível: você tem créditos suficientes.", SELO_SUCESSO, True
            self.status_beneficio[nome].configure(text=status, fill=cores[0], fg=cores[1])
            botao.configure(state="normal" if pode else "disabled", text="Comprado" if comprado else "Comprar")
        if p is not None and p.carteira.equipado:
            texto = (f"Equipado: {p.carteira.equipado}. Será aplicado ao seu robô {p.jogador} "
                     "(VOCÊ) na próxima rodada e consumido nela.")
            self.texto_equipado.configure(text=texto, fill=SELO_ACENTO[0], fg=SELO_ACENTO[1], padx=14, pady=9)
        else:
            texto = ("Nenhum benefício equipado. O benefício comprado vale só para a próxima "
                     "rodada e só para o seu robô.")
            self.texto_equipado.configure(text=texto, fill=None, fg=COR_MUDO, padx=0, pady=0)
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

        for i, nome in enumerate(nomes):
            y0 = topo + i * faixa
            meio = y0 + faixa // 2 - 2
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
                          font=negrito, fill=COR_TEXTO)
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
            if x > x_ini:  # trecho já percorrido, na cor do robô
                c.create_line(x_ini, meio, x, meio, fill=ROBOS[nome], width=espessura, capstyle="round")
            if eh_jogador:
                c.create_oval(x - raio - 4, meio - raio - 4, x + raio + 4, meio + raio + 4,
                              outline=COR_ACENTO, width=2, tags="marcador")
            desenhar_robo(c, x, meio, tam_robo, ROBOS[nome], fundo=COR_BLOCO)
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

    def _ao_mudar_tamanho(self):
        self.aplicar_tamanho(self.var_tamanho.get())
        self._salvar_config()

    def _salvar_config(self):
        if self._persistir:
            persistencia.salvar({"tamanho_texto": self.var_tamanho.get(),
                                 "estatisticas": self.estatisticas.para_dict()})

    def fechar_app(self):
        self._salvar_config()
        self.raiz.destroy()
