import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

from . import relatorio as exportacao
from .corrida import Partida
from .relatorio import EstatisticasGerais
from .config import (ACRESCIMO_TURBO_COMPRADO, CUSTO_BENEFICIO, LINHA_DE_CHEGADA, ROBOS,
                     AcaoInvalida)

# Desafio 05: tamanhos de texto selecionáveis.
TAMANHOS_DE_TEXTO = {"Pequeno": 10, "Médio": 12, "Grande": 14, "Muito grande": 17}
TAMANHO_INICIAL = "Médio"
LARGURA_MINIMA = 460          # abaixo disso a página rola na horizontal
LIMITE_DUAS_COLUNAS = 1000    # a partir desta largura a página usa duas colunas
ESPACO_LATERAL = 68           # margens da página + borda e recuo internos de um cartão

# Paleta: fundo cinza-claro, cartões brancos e um único tom de destaque (azul-violeta).
COR_PAGINA = "#F1F5F9"
COR_CARTAO = "#FFFFFF"
COR_BLOCO = "#F8FAFC"
COR_BORDA = "#E2E8F0"
COR_TEXTO = "#0F172A"
COR_MUDO = "#475569"
COR_ACENTO = "#4F46E5"
COR_ACENTO_ESCURO = "#4338CA"
COR_ACENTO_CLARO = "#EEF2FF"
COR_ACERTO = "#15803D"
COR_ERRO = "#B91C1C"
# Pares (fundo, texto) dos selos e avisos: sempre acompanhados de um rótulo em texto.
SELO_SUCESSO = ("#DCFCE7", "#166534")
SELO_ERRO = ("#FEE2E2", "#991B1B")
SELO_ALERTA = ("#FEF3C7", "#92400E")
SELO_NEUTRO = ("#E2E8F0", "#334155")
SELO_ACENTO = (COR_ACENTO_CLARO, COR_ACENTO_ESCURO)
CORES_RESULTADO = {"Vitória": "#15803D", "Derrota": "#B91C1C", "Empate": "#A16207"}
FAMILIAS_PREFERIDAS = ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Ubuntu", "Noto Sans")

DESCRICAO_BENEFICIOS = {
    "Turbo": f"Soma {ACRESCIMO_TURBO_COMPRADO} posições ao seu robô depois do evento, mesmo se houver pane.",
    "Escudo": "Troca pane, óleo ou buraco por movimento normal e é gasto mesmo sem obstáculo.",
}


def escurecer(cor, fator=0.8):
    """Versão mais escura de uma cor #RRGGBB (para texto legível sobre fundo branco)."""
    r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(int(r * fator), int(g * fator), int(b * fator))


def retangulo_arredondado(c, x0, y0, x1, y1, raio, **opcoes):
    raio = min(raio, (x1 - x0) / 2, (y1 - y0) / 2)
    pontos = [x0 + raio, y0, x1 - raio, y0, x1, y0, x1, y0 + raio, x1, y1 - raio, x1, y1,
              x1 - raio, y1, x0 + raio, y1, x0, y1, x0, y1 - raio, x0, y0 + raio, x0, y0]
    return c.create_polygon(pontos, smooth=True, **opcoes)


class AreaRolavel(ttk.Frame):
    """Frame com rolagem. O conteúdo acompanha a janela e, se ela ficar menor que o
    necessário, aparecem barras de rolagem em vez de cortar controles."""

    def __init__(self, pai, largura_minima, ao_ajustar=None):
        super().__init__(pai, style="Pagina.TFrame")
        self.largura_minima = largura_minima
        self.ao_ajustar = ao_ajustar
        self._medidas = None
        self.tela = tk.Canvas(self, highlightthickness=0, bg=COR_PAGINA)
        self.barra_v = ttk.Scrollbar(self, orient="vertical", command=self.tela.yview)
        self.barra_h = ttk.Scrollbar(self, orient="horizontal", command=self.tela.xview)
        self.tela.configure(yscrollcommand=self.barra_v.set, xscrollcommand=self.barra_h.set)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tela.grid(row=0, column=0, sticky="nsew")
        self.conteudo = ttk.Frame(self.tela, style="Pagina.TFrame")
        self._janela = self.tela.create_window((0, 0), window=self.conteudo, anchor="nw")
        self.conteudo.bind("<Configure>", self.ajustar)
        self.bind("<Configure>", self.ajustar)
        for evento in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(evento, self._rolar, add="+")

    def ajustar(self, _evento=None):
        total_l, total_a = self.winfo_width(), self.winfo_height()
        largura_barra = self.barra_v.winfo_reqwidth()
        altura_barra = self.barra_h.winfo_reqheight()
        # As quebras de linha dependem só da largura da janela (nunca do tamanho anterior
        # dos rótulos), senão o conteúdo nunca voltaria a encolher.
        base = max(self.largura_minima, total_l - largura_barra)
        if self.ao_ajustar and self.ao_ajustar(base):
            self.after_idle(self.ajustar)
        precisa_l = max(self.largura_minima, self.conteudo.winfo_reqwidth())
        precisa_a = self.conteudo.winfo_reqheight()
        mostrar_v = precisa_a > total_a - (altura_barra if precisa_l > total_l else 0)
        mostrar_h = precisa_l > total_l - (largura_barra if mostrar_v else 0)
        self._alternar(self.barra_v, mostrar_v, 0, 1, "ns")
        self._alternar(self.barra_h, mostrar_h, 1, 0, "ew")
        largura = max(precisa_l, total_l - (largura_barra if mostrar_v else 0))
        altura = max(precisa_a, total_a - (altura_barra if mostrar_h else 0))
        self.tela.itemconfigure(self._janela, width=largura, height=altura)
        self.tela.configure(scrollregion=(0, 0, largura, altura))
        self._medidas = (self.conteudo.winfo_reqwidth(), self.conteudo.winfo_reqheight())
        self.after_idle(self._reverificar)
        self.after(40, self._reverificar)

    def _reverificar(self):
        """O Tk só recalcula o tamanho exigido depois; se ele mudou, ajusta de novo."""
        if (self.conteudo.winfo_reqwidth(), self.conteudo.winfo_reqheight()) != self._medidas:
            self.ajustar()

    @staticmethod
    def _alternar(barra, visivel, linha, coluna, sticky):
        if visivel:
            barra.grid(row=linha, column=coluna, sticky=sticky)
        else:
            barra.grid_remove()

    def _rolar(self, evento):
        if isinstance(evento.widget, (tk.Text, tk.Listbox)) or not self.barra_v.winfo_ismapped():
            return
        passo = -1 if (evento.num == 4 or getattr(evento, "delta", 0) > 0) else 1
        self.tela.yview_scroll(passo * 2, "units")


class Icone(tk.Canvas):
    """Ícone simples desenhado com formas do próprio Tk (não depende de fonte nem de imagem)."""

    def __init__(self, pai, nome, cor, app, fundo=COR_CARTAO):
        self.nome, self.cor, self.app = nome, cor, app
        super().__init__(pai, bg=fundo, highlightthickness=0, bd=0)
        self.desenhar()
        app.icones.append(self)

    def desenhar(self):
        lado = max(18, int(self.app.fonte_texto.metrics("linespace") * 1.15))
        self.delete("all")
        self.configure(width=lado, height=lado)
        k = lado / 24

        def P(*valores):
            return [v * k for v in valores]

        cor, nome = self.cor, self.nome
        if nome == "logo":
            retangulo_arredondado(self, *P(1, 1, 23, 23, 6), fill=cor, outline="")
            for x, y, preenchimento in ((6, 6, "#FFFFFF"), (12, 12, "#FFFFFF"),
                                        (12, 6, "#C7D2FE"), (6, 12, "#C7D2FE")):
                self.create_rectangle(*P(x, y, x + 6, y + 6), fill=preenchimento, outline="")
        elif nome == "ajustes":
            for y, x in ((6, 8), (12, 16), (18, 10)):
                self.create_line(*P(3, y, 21, y), fill=cor, width=max(2, 2 * k))
                self.create_oval(*P(x - 3, y - 3, x + 3, y + 3), fill="#FFFFFF", outline=cor,
                                 width=max(2, 2 * k))
        elif nome == "bandeira":
            self.create_line(*P(6, 3, 6, 22), fill=cor, width=max(2, 2 * k))
            self.create_polygon(*P(6, 4, 20, 8.5, 6, 13), fill=cor, outline="")
        elif nome == "painel":
            for x, y in ((3, 3), (13, 3), (3, 13), (13, 13)):
                retangulo_arredondado(self, *P(x, y, x + 8, y + 8, 2), fill=cor, outline="")
        elif nome == "desafio":
            self.create_oval(*P(3, 3, 21, 21), outline=cor, width=max(2, 2 * k))
            self.create_text(*P(12, 12), text="?", fill=cor,
                             font=("TkDefaultFont", -int(13 * k), "bold"))
        elif nome == "raio":
            self.create_polygon(*P(13.5, 2, 5, 13.5, 11, 13.5, 9.5, 22, 19, 9.5, 13, 9.5),
                                fill=cor, outline="")
        elif nome == "moeda":
            self.create_oval(*P(3, 3, 21, 21), fill="#F59E0B", outline="#B45309", width=max(1, k))
            self.create_oval(*P(7.5, 7.5, 16.5, 16.5), outline="#B45309", width=max(2, 1.6 * k))
        elif nome == "robo":
            self.create_line(*P(12, 3.5, 12, 7.5), fill=cor, width=max(2, 2 * k))
            self.create_oval(*P(10, 2, 14, 6), fill=cor, outline="")
            retangulo_arredondado(self, *P(3.5, 7.5, 20.5, 21, 4), fill=cor, outline="")
            for x in (8.5, 15.5):
                self.create_oval(*P(x - 2, 11.5, x + 2, 15.5), fill="#FFFFFF", outline="")
        elif nome == "barras":
            for x0, topo in ((4, 12), (10, 6), (16, 9)):
                self.create_rectangle(*P(x0, topo, x0 + 5, 21), fill=cor, outline="")

    def redimensionar(self):
        self.desenhar()


class CartaoRobo(tk.Frame):
    """Opção de robô: um cartão clicável que se comporta como um botão de rádio
    (state, invoke e cget("state") funcionam como em ttk.Radiobutton)."""

    def __init__(self, pai, app, nome, cor, variavel, comando):
        super().__init__(pai, bg=COR_CARTAO, highlightthickness=2, highlightbackground=COR_BORDA,
                         highlightcolor=COR_ACENTO, takefocus=True)
        self.nome, self.cor, self.variavel, self.comando = nome, cor, variavel, comando
        self._estado = "normal"
        self.ponto = tk.Canvas(self, width=22, height=22, highlightthickness=0, bd=0)
        self.ponto.grid(row=0, column=0, padx=(10, 6), pady=(9, 0))
        self.rotulo = tk.Label(self, text=nome, font=app.fonte_negrito, anchor="w")
        self.rotulo.grid(row=0, column=1, sticky="w", padx=(0, 10), pady=(9, 0))
        self.situacao = tk.Label(self, font=app.fonte_selo, anchor="w")
        self.situacao.grid(row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(2, 9))
        for parte in (self, self.ponto, self.rotulo, self.situacao):
            parte.bind("<Button-1>", self._clicar)
        self.bind("<space>", self._clicar)
        variavel.trace_add("write", lambda *_: self._pintar())
        self._pintar()

    def _clicar(self, _evento=None):
        self.focus_set()
        self.invoke()

    def invoke(self):
        if self._estado == "normal":
            self.variavel.set(self.nome)
            if self.comando:
                self.comando()

    def configure(self, cnf=None, **opcoes):
        if "state" in opcoes:
            self._estado = str(opcoes.pop("state"))
            self._pintar()
        if cnf or opcoes:
            super().configure(cnf, **opcoes)

    config = configure

    def cget(self, chave):
        return self._estado if chave == "state" else super().cget(chave)

    def _pintar(self):
        escolhido = self.variavel.get() == self.nome
        ativo = self._estado == "normal"
        fundo = COR_ACENTO_CLARO if escolhido else COR_CARTAO
        super().configure(bg=fundo, highlightbackground=COR_ACENTO if escolhido else COR_BORDA,
                          cursor="hand2" if ativo else "arrow")
        self.ponto.configure(bg=fundo)
        self.ponto.delete("all")
        self.ponto.create_oval(3, 3, 19, 19, fill=self.cor, outline=COR_ACENTO if escolhido else "#FFFFFF",
                               width=3)
        texto, cor_texto = {
            (True, True): ("Selecionado", COR_ACENTO_ESCURO),
            (True, False): ("Seu robô", COR_ACENTO_ESCURO),
            (False, True): ("Escolher", COR_MUDO),
            (False, False): ("Adversário", COR_MUDO),
        }[(escolhido, ativo)]
        self.rotulo.configure(bg=fundo, fg=COR_TEXTO if (ativo or escolhido) else COR_MUDO)
        self.situacao.configure(bg=fundo, fg=cor_texto, text=texto)


class DialogoDesafio(tk.Toplevel):
    """Janela modal do desafio. Enquanto está aberta, a janela principal fica bloqueada."""

    def __init__(self, app, partida):
        super().__init__(app.raiz)
        self.app, self.partida = app, partida
        pergunta = partida.desafio.pergunta
        self.title(f"Desafio da rodada {partida.rodada + 1}")
        self.transient(app.raiz)
        self.resizable(False, False)
        self.configure(bg=COR_CARTAO)
        quadro = ttk.Frame(self, padding=22)
        quadro.pack(fill="both", expand=True)
        cima = ttk.Frame(quadro)
        cima.pack(fill="x")
        app._selo(cima, f"Rodada {partida.rodada + 1}", *SELO_ACENTO).pack(side="left")
        app._selo(cima, f"Tema: {pergunta.tema}", *SELO_NEUTRO).pack(side="left", padx=(8, 0))
        ttk.Label(quadro, text=pergunta.enunciado, wraplength=480, justify="left",
                  font=app.fonte_cartao).pack(anchor="w", pady=(12, 14))
        self.escolha = tk.IntVar(value=-1)
        self.opcoes = []
        for i, texto in enumerate(pergunta.alternativas):
            opcao = tk.Radiobutton(quadro, text=f"{chr(65 + i)}) {texto}", variable=self.escolha,
                                   value=i, anchor="w", justify="left", wraplength=480,
                                   command=self._selecionou, fg=COR_TEXTO, bg=COR_BLOCO,
                                   activebackground=COR_ACENTO_CLARO, activeforeground=COR_TEXTO,
                                   selectcolor=COR_CARTAO, disabledforeground=COR_MUDO,
                                   relief="flat", bd=0, highlightthickness=1,
                                   highlightbackground=COR_BORDA, padx=10, pady=8)
            opcao.pack(anchor="w", fill="x", pady=3)
            self.opcoes.append(opcao)
        self.retorno = ttk.Label(quadro, text="", wraplength=480, justify="left")
        self.retorno.pack(anchor="w", fill="x", pady=(10, 0))
        botoes = ttk.Frame(quadro)
        botoes.pack(fill="x", pady=(14, 0))
        self.botao_confirmar = ttk.Button(botoes, text="Confirmar resposta", state="disabled",
                                          style="Principal.TButton", command=self.confirmar)
        self.botao_confirmar.pack(side="left")
        self.botao_fechar = ttk.Button(botoes, text="Fechar", command=self.fechar)
        self.botao_fechar.pack(side="right")
        self.bind("<Return>", lambda _e: self.confirmar())
        self.bind("<Escape>", lambda _e: self.fechar())
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.update_idletasks()
        x = app.raiz.winfo_rootx() + max(20, (app.raiz.winfo_width() - self.winfo_reqwidth()) // 2)
        y = app.raiz.winfo_rooty() + 60
        self.geometry(f"+{x}+{y}")
        self.wait_visibility()
        self.grab_set()
        self.opcoes[0].focus_set()

    def _selecionou(self):
        self.botao_confirmar.configure(state="normal")

    def confirmar(self):
        if self.escolha.get() < 0 or str(self.botao_confirmar.cget("state")) == "disabled":
            return
        try:
            acertou = self.partida.responder(self.escolha.get())
        except AcaoInvalida as erro:
            self.retorno.configure(text=str(erro), style="Alerta.TLabel")
            return
        pergunta = self.partida.desafio.pergunta
        if acertou:
            veredito = "Resposta correta! Você ganhou 1 crédito."
        else:
            certa = f"{chr(65 + pergunta.correta)}) {pergunta.alternativas[pergunta.correta]}"
            veredito = f"Resposta incorreta. A alternativa certa era {certa}."
        self.retorno.configure(text=f"{veredito}\n{pergunta.explicacao}", font=self.app.fonte_negrito,
                               style="Sucesso.TLabel" if acertou else "Alerta.TLabel")
        for i, opcao in enumerate(self.opcoes):
            opcao.configure(state="disabled")
            if i == pergunta.correta:
                fundo, texto, marca = SELO_SUCESSO[0], SELO_SUCESSO[1], "  (correta)"
            elif i == self.escolha.get():
                fundo, texto, marca = SELO_ERRO[0], SELO_ERRO[1], "  (sua resposta)"
            else:
                continue
            opcao.configure(bg=fundo, fg=texto, disabledforeground=texto,
                            text=opcao.cget("text") + marca)
        self.botao_confirmar.configure(state="disabled")
        self.botao_fechar.focus_set()
        self.app.depois_de_responder(acertou)

    def fechar(self):
        self.grab_release()
        self.destroy()
        self.app.dialogo = None
        self.app.atualizar()


class RoboRaceApp:
    def __init__(self, raiz):
        self.raiz = raiz
        self.partida = None
        self.dialogo = None
        self.estatisticas = EstatisticasGerais()
        self.icones = []
        self._rotulos_com_quebra = []
        self._quebras = {}
        self._altura_pista = None
        self._modo = None
        raiz.title("RoboRace — corrida e desafios de programação")
        raiz.geometry(f"1100x{min(900, raiz.winfo_screenheight() - 80)}")
        raiz.minsize(480, 360)
        raiz.configure(bg=COR_PAGINA)
        self._preparar_fontes()
        self._montar()
        self.aplicar_tamanho(TAMANHO_INICIAL)
        raiz.bind("<Return>", self.avancar)
        raiz.bind("<KP_Enter>", self.avancar)
        self.atualizar()

    # ----- aparência -----
    def _preparar_fontes(self):
        base = tkfont.nametofont("TkDefaultFont")
        self._fontes_do_sistema = [tkfont.nametofont(n) for n in (
            "TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont")]
        disponiveis = set(tkfont.families(self.raiz))
        familia = next((f for f in FAMILIAS_PREFERIDAS if f in disponiveis), base.cget("family"))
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
                imagem.put("#FFFFFF", to=(2, y, 2 + comprimento, y + 1))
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
        for nome, (fundo, texto) in (("Aviso", SELO_ACENTO), ("Sucesso", SELO_SUCESSO),
                                     ("Erro", SELO_ERRO), ("Alerta", SELO_ALERTA)):
            extra = {"font": self.fonte_negrito} if nome in ("Erro", "Sucesso", "Alerta") else {}
            estilo.configure(f"{nome}.TLabel", background=fundo, foreground=texto, padding=(10, 8), **extra)
        # Botões: o padrão é discreto; o principal usa a cor de destaque
        estilo.configure("TButton", background="#F1F5F9", foreground=COR_TEXTO, bordercolor="#CBD5E1",
                         lightcolor="#F1F5F9", darkcolor="#F1F5F9", relief="flat", padding=(12, 7),
                         focuscolor=COR_ACENTO_CLARO)
        estilo.map("TButton",
                   background=[("disabled", "#F1F5F9"), ("pressed", "#CBD5E1"), ("active", "#E2E8F0")],
                   lightcolor=[("disabled", "#F1F5F9"), ("pressed", "#CBD5E1"), ("active", "#E2E8F0")],
                   darkcolor=[("disabled", "#F1F5F9"), ("pressed", "#CBD5E1"), ("active", "#E2E8F0")],
                   foreground=[("disabled", "#64748B")],
                   bordercolor=[("disabled", COR_BORDA), ("focus", COR_ACENTO)])
        estilo.configure("Secundario.TButton", background=COR_CARTAO, foreground=COR_ACENTO_ESCURO,
                         bordercolor=COR_ACENTO, lightcolor=COR_CARTAO, darkcolor=COR_CARTAO,
                         font=self.fonte_negrito)
        estilo.map("Secundario.TButton",
                   background=[("disabled", "#F1F5F9"), ("pressed", "#C7D2FE"), ("active", COR_ACENTO_CLARO)],
                   lightcolor=[("disabled", "#F1F5F9"), ("pressed", "#C7D2FE"), ("active", COR_ACENTO_CLARO)],
                   darkcolor=[("disabled", "#F1F5F9"), ("pressed", "#C7D2FE"), ("active", COR_ACENTO_CLARO)],
                   foreground=[("disabled", "#64748B")],
                   bordercolor=[("disabled", "#CBD5E1"), ("active", COR_ACENTO_ESCURO)])
        estilo.configure("Compacto.TButton", padding=(10, 5))
        estilo.configure("Principal.TButton", font=self.fonte_principal, padding=(12, 12),
                         background=COR_ACENTO, foreground="#FFFFFF", bordercolor=COR_ACENTO,
                         lightcolor=COR_ACENTO, darkcolor=COR_ACENTO)
        estilo.map("Principal.TButton",
                   background=[("disabled", "#E2E8F0"), ("pressed", "#3730A3"), ("active", COR_ACENTO_ESCURO)],
                   lightcolor=[("disabled", "#E2E8F0"), ("pressed", "#3730A3"), ("active", COR_ACENTO_ESCURO)],
                   darkcolor=[("disabled", "#E2E8F0"), ("pressed", "#3730A3"), ("active", COR_ACENTO_ESCURO)],
                   foreground=[("disabled", "#475569")],
                   bordercolor=[("disabled", "#CBD5E1"), ("active", COR_ACENTO_ESCURO)])
        # Campos de entrada
        campo = dict(fieldbackground="#FFFFFF", bordercolor="#CBD5E1", lightcolor="#CBD5E1",
                     darkcolor="#CBD5E1", padding=6)
        estilo.configure("TEntry", **campo)
        estilo.map("TEntry", bordercolor=[("focus", COR_ACENTO)], lightcolor=[("focus", COR_ACENTO)],
                   darkcolor=[("focus", COR_ACENTO)], fieldbackground=[("disabled", "#F1F5F9")],
                   foreground=[("disabled", COR_MUDO)])
        estilo.configure("TCombobox", background="#FFFFFF", arrowcolor=COR_MUDO,
                         selectbackground="#FFFFFF", selectforeground=COR_TEXTO, **campo)
        estilo.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF")],
                   selectbackground=[("readonly", "#FFFFFF")], selectforeground=[("readonly", COR_TEXTO)],
                   bordercolor=[("focus", COR_ACENTO)], lightcolor=[("focus", COR_ACENTO)],
                   darkcolor=[("focus", COR_ACENTO)])
        self.raiz.option_add("*TCombobox*Listbox.font", self.fonte_texto)
        self.raiz.option_add("*TCombobox*Listbox.selectBackground", COR_ACENTO)
        self.raiz.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")
        # Abas: a aba selecionada ganha contorno e texto na cor de destaque
        estilo.configure("TNotebook", background=COR_CARTAO, borderwidth=1, bordercolor=COR_BORDA,
                         lightcolor=COR_BORDA, darkcolor=COR_BORDA, tabmargins=(10, 10, 10, 0))
        estilo.configure("TNotebook.Tab", background="#F1F5F9", foreground=COR_MUDO, padding=(16, 8),
                         borderwidth=1, bordercolor=COR_BORDA, lightcolor="#F1F5F9", darkcolor="#F1F5F9",
                         font=self.fonte_negrito)
        estilo.map("TNotebook.Tab",
                   background=[("selected", COR_CARTAO), ("active", "#E2E8F0")],
                   foreground=[("selected", COR_ACENTO_ESCURO)],
                   lightcolor=[("selected", COR_ACENTO)], darkcolor=[("selected", COR_ACENTO)],
                   bordercolor=[("selected", COR_ACENTO)])
        # Barras de rolagem finas e discretas
        estilo.configure("TScrollbar", background="#CBD5E1", troughcolor=COR_PAGINA, bordercolor=COR_PAGINA,
                         lightcolor="#CBD5E1", darkcolor="#CBD5E1", arrowcolor=COR_MUDO, relief="flat")
        estilo.map("TScrollbar", background=[("active", "#94A3B8")], lightcolor=[("active", "#94A3B8")],
                   darkcolor=[("active", "#94A3B8")])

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
        self.fonte_pequena.configure(size=max(9, tamanho - 1))
        self.fonte_selo.configure(size=max(9, tamanho - 1))
        for icone in self.icones:
            icone.redimensionar()
        self.var_tamanho.set(nome)
        self.raiz.after_idle(self._reajustar)

    def _reajustar(self):
        self.area.ajustar()
        self.desenhar_pista()
        self._desenhar_barra_estatisticas()

    # ----- blocos reutilizados -----
    def _cartao(self, pai, titulo, icone=None):
        """Cartão branco com borda fina e título. Devolve (cartão, área interna, cabeçalho)."""
        externo = tk.Frame(pai, bg=COR_CARTAO, highlightthickness=1, highlightbackground=COR_BORDA,
                           highlightcolor=COR_BORDA)
        cabecalho = ttk.Frame(externo, padding=(14, 12, 14, 0))
        cabecalho.pack(fill="x")
        cabecalho.columnconfigure(2, weight=1)
        if icone:
            Icone(cabecalho, icone, COR_ACENTO, self).grid(row=0, column=0, padx=(0, 8))
        ttk.Label(cabecalho, text=titulo, style="CartaoTitulo.TLabel").grid(row=0, column=1, sticky="w")
        interno = ttk.Frame(externo, padding=(14, 8, 14, 14))
        interno.pack(fill="both", expand=True)
        return externo, interno, cabecalho

    def _selo(self, pai, texto, fundo, cor):
        return tk.Label(pai, text=texto, bg=fundo, fg=cor, font=self.fonte_selo, padx=8, pady=2)

    def _rotulo(self, pai, coluna="dir", sub=1.0, extra=0, classe=ttk.Label, **opcoes):
        """Rótulo com quebra de linha que acompanha a largura da janela.
        coluna: coluna da página em que está; sub: fração dessa coluna que ele ocupa;
        extra: pixels (ou função) de folga além das margens padrão."""
        rotulo = classe(pai, justify="left", **opcoes)
        self._rotulos_com_quebra.append((rotulo, coluna, sub, extra))
        return rotulo

    def _fracao(self, coluna):
        return 1.0 if self._modo == "uma" else {"esq": 0.6, "dir": 0.4}[coluna]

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
        self.bloco_acoes = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_acoes.columnconfigure(0, weight=1)
        self.bloco_abas = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_abas.columnconfigure(0, weight=1)
        self.bloco_abas.rowconfigure(0, weight=1)
        self._montar_cabecalho(self.cabecalho)
        self._montar_preparacao(self.bloco_topo)
        self._montar_pista(self.bloco_topo)
        self._montar_painel(self.bloco_acoes)
        self._montar_desafio(self.bloco_acoes)
        self._montar_beneficios(self.bloco_acoes)
        self._montar_abas(self.bloco_abas)
        self._modo = "duas"
        self._dispor("duas")

    def _dispor(self, modo):
        """Duas colunas em janelas largas (pista e abas à esquerda, ações à direita);
        uma só coluna, na ordem do jogo, em janelas estreitas."""
        c = self.area.conteudo
        for bloco in (self.cabecalho, self.bloco_topo, self.bloco_acoes, self.bloco_abas):
            bloco.grid_forget()
        for coluna in (0, 1):
            c.columnconfigure(coluna, weight=0, uniform="", minsize=0)
        for linha in range(5):
            c.rowconfigure(linha, weight=0)
        if modo == "duas":
            self.ajustes.grid(row=0, column=3, rowspan=2, columnspan=1, sticky="e", pady=0)
        else:  # em janelas estreitas o seletor desce para uma segunda linha
            self.ajustes.grid(row=2, column=0, rowspan=1, columnspan=4, sticky="w", pady=(10, 0))
        if modo == "duas":
            c.columnconfigure(0, weight=3, uniform="pagina")
            c.columnconfigure(1, weight=2, uniform="pagina")
            self.cabecalho.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.bloco_topo.grid(row=1, column=0, sticky="nsew", padx=(12, 6))
            self.bloco_acoes.grid(row=1, column=1, rowspan=2, sticky="nsew", padx=(6, 12), pady=(0, 16))
            self.bloco_abas.grid(row=2, column=0, sticky="nsew", padx=(12, 6), pady=(0, 16))
            c.rowconfigure(2, weight=1)
        else:
            c.columnconfigure(0, weight=1)
            self.cabecalho.grid(row=0, column=0, sticky="ew")
            self.bloco_topo.grid(row=1, column=0, sticky="nsew", padx=12)
            self.bloco_acoes.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
            self.bloco_abas.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 16))
            c.rowconfigure(3, weight=1)

    def _montar_cabecalho(self, quadro):
        quadro.columnconfigure(2, weight=1)
        Icone(quadro, "logo", COR_ACENTO, self, fundo=COR_PAGINA).grid(row=0, column=0, rowspan=2,
                                                                          padx=(0, 10))
        ttk.Label(quadro, text="RoboRace", style="Titulo.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(quadro, text="Corrida e desafios de programação", style="Pagina.TLabel").grid(
            row=1, column=1, sticky="w")
        # Configuração de acessibilidade, discreta e no canto
        self.ajustes = ajustes = ttk.Frame(quadro, style="Pagina.TFrame")
        ajustes.grid(row=0, column=3, rowspan=2, sticky="e")
        Icone(ajustes, "ajustes", COR_MUDO, self, fundo=COR_PAGINA).grid(row=0, column=0, padx=(0, 6))
        ttk.Label(ajustes, text="Tamanho do texto", style="Pagina.TLabel").grid(row=0, column=1,
                                                                               padx=(0, 8))
        self.var_tamanho = tk.StringVar()
        self.combo_tamanho = ttk.Combobox(ajustes, textvariable=self.var_tamanho, state="readonly",
                                          values=list(TAMANHOS_DE_TEXTO), width=13)
        self.combo_tamanho.grid(row=0, column=2)
        self.combo_tamanho.bind("<<ComboboxSelected>>",
                                lambda _e: self.aplicar_tamanho(self.var_tamanho.get()))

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
            self.radios.append(radio)
        linha = ttk.Frame(quadro)
        linha.grid(row=2, column=0, columnspan=len(ROBOS), sticky="w", pady=(14, 0))
        ttk.Label(linha, text="Semente (opcional)", style="Negrito.TLabel").pack(side="left")
        self.var_semente = tk.StringVar()
        self.entrada_semente = ttk.Entry(linha, textvariable=self.var_semente, width=12)
        self.entrada_semente.pack(side="left", padx=(10, 0))
        self.dica_semente = self._rotulo(quadro, "esq", style="Campo.TLabel")
        self.dica_semente.grid(row=3, column=0, columnspan=len(ROBOS), sticky="ew", pady=(4, 0))

    def _montar_pista(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Pista", "bandeira")
        cartao.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        quadro.columnconfigure(0, weight=1)
        ttk.Label(quadro, text=f"Distância total: {LINHA_DE_CHEGADA} posições", style="Campo.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        self.pista = tk.Canvas(quadro, bg=COR_CARTAO, highlightthickness=0, width=10)
        self.pista.grid(row=1, column=0, sticky="ew")
        self.pista.bind("<Configure>", self.desenhar_pista)

    def _bloco(self, pai, titulo, variavel, sub=0.5, grande=False, icone=None, dica=None, ponto=False):
        """Bloco informativo: rótulo discreto em cima, valor em destaque embaixo."""
        quadro = tk.Frame(pai, bg=COR_BLOCO, highlightthickness=1, highlightbackground=COR_BORDA)
        quadro.columnconfigure(0, weight=1)
        topo = tk.Frame(quadro, bg=COR_BLOCO)
        topo.grid(row=0, column=0, sticky="w", padx=10, pady=(8, 0))
        if icone:
            Icone(topo, icone, COR_ACENTO, self, fundo=COR_BLOCO).pack(side="left", padx=(0, 6))
        tk.Label(topo, text=titulo, bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena).pack(side="left")
        linha = tk.Frame(quadro, bg=COR_BLOCO)
        linha.grid(row=1, column=0, sticky="ew", padx=10, pady=(2, 0 if dica else 9))
        marca = None
        if ponto:
            marca = tk.Canvas(linha, width=16, height=16, bg=COR_BLOCO, highlightthickness=0)
            marca.pack(side="left", padx=(0, 8))
        self._rotulo(linha, "dir", sub, extra=44 if ponto else 24, classe=tk.Label, textvariable=variavel,
                     bg=COR_BLOCO, fg=COR_TEXTO, anchor="w",
                     font=self.fonte_numero if grande else self.fonte_valor).pack(side="left")
        if dica is not None:
            self._rotulo(quadro, "dir", sub, extra=24, classe=tk.Label, textvariable=dica, bg=COR_BLOCO,
                         fg=COR_MUDO, anchor="w", font=self.fonte_pequena).grid(
                row=2, column=0, sticky="ew", padx=10, pady=(0, 9))
        return quadro, marca

    def _montar_painel(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Painel da partida", "painel")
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
            bloco, marca = self._bloco(quadro, titulo, self.campos[titulo], sub=0.5 * largura, **opcoes)
            bloco.grid(row=linha, column=coluna, columnspan=largura, sticky="nsew",
                       padx=(0 if coluna == 0 else 4, 0 if coluna + largura == 2 else 4), pady=(0, 8))
            self.marcas[titulo] = marca
        self.botao_principal = ttk.Button(quadro, style="Principal.TButton", command=self.avancar,
                                          image=self.seta, compound="right")
        self.botao_principal.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 6))
        self.botao_nova = ttk.Button(quadro, text="Nova partida", command=self.nova_partida)
        self.botao_nova.grid(row=5, column=0, columnspan=2, sticky="ew")
        self.mensagem = self._rotulo(quadro, "dir", extra=20, style="Aviso.TLabel")
        self.mensagem.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.mensagem.grid_remove()  # a faixa de aviso só aparece quando há o que avisar
        self.faixa_resultado = self._rotulo(quadro, "dir", extra=20, classe=tk.Label, text="",
                                            fg="white", anchor="w", padx=12, pady=9,
                                            font=self.fonte_negrito)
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
        self.texto_desafio = self._rotulo(quadro, "dir", extra=24, classe=tk.Label, anchor="w",
                                          bg=COR_CARTAO, fg=COR_MUDO, padx=0, pady=0)
        self.texto_desafio.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.botao_responder = ttk.Button(quadro, text="Responder desafio…", style="Secundario.TButton",
                                          command=self.abrir_desafio)
        self.botao_responder.grid(row=2, column=0, sticky="ew", pady=(12, 0))

    def _montar_beneficios(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Benefícios", "raio")
        cartao.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        quadro.columnconfigure(0, weight=1)
        self.botoes_beneficio, self.status_beneficio = {}, {}
        for i, nome in enumerate(CUSTO_BENEFICIO):
            custo = CUSTO_BENEFICIO[nome]
            item = tk.Frame(quadro, bg=COR_BLOCO, highlightthickness=1, highlightbackground=COR_BORDA)
            item.grid(row=i, column=0, sticky="ew", pady=(0 if i == 0 else 8, 0))
            item.columnconfigure(0, weight=1)
            nome_e_custo = tk.Frame(item, bg=COR_BLOCO)
            nome_e_custo.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 0))
            Icone(nome_e_custo, "raio", COR_ACENTO, self, fundo=COR_BLOCO).pack(side="left", padx=(0, 6))
            tk.Label(nome_e_custo, text=nome, bg=COR_BLOCO, fg=COR_TEXTO, font=self.fonte_valor).pack(
                side="left")
            self._selo(nome_e_custo, f"{custo} crédito{'s' if custo != 1 else ''}", *SELO_NEUTRO).pack(
                side="left", padx=(8, 0))
            botao = ttk.Button(item, text="Comprar", width=0, style="Compacto.TButton", command=lambda n=nome: self.comprar(n))
            botao.grid(row=0, column=1, rowspan=2, sticky="ne", padx=(8, 10), pady=10)
            largura_botao = lambda: self.fonte_negrito.measure("Comprado") + 44
            status = self._rotulo(item, "dir", extra=lambda: 24 + largura_botao(), classe=tk.Label,
                                  bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena, anchor="w",
                                  padx=8, pady=3)
            status.grid(row=1, column=0, sticky="w", padx=10, pady=(8, 0))
            self._rotulo(item, "dir", extra=24, classe=tk.Label, text=DESCRICAO_BENEFICIOS.get(nome, ""),
                         bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena, anchor="w").grid(
                row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(8, 10))
            self.botoes_beneficio[nome], self.status_beneficio[nome] = botao, status
        self.texto_equipado = self._rotulo(quadro, "dir", extra=24, classe=tk.Label, anchor="w",
                                           bg=COR_CARTAO, fg=COR_MUDO, padx=0, pady=0)
        self.texto_equipado.grid(row=len(CUSTO_BENEFICIO), column=0, sticky="ew", pady=(12, 0))

    def _montar_abas(self, pai):
        cartao = tk.Frame(pai, bg=COR_CARTAO, highlightthickness=1, highlightbackground=COR_BORDA)
        cartao.grid(row=0, column=0, sticky="nsew")
        cartao.columnconfigure(0, weight=1)
        cartao.rowconfigure(0, weight=1)
        self.abas = ttk.Notebook(cartao)
        self.abas.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self.texto_ultimo = self._criar_aba_de_texto("Último relatório")
        self.texto_historico = self._criar_aba_de_texto("Histórico")
        barra = ttk.Frame(self.texto_historico.master)
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.botao_txt = ttk.Button(barra, text="Salvar TXT", command=self.salvar_txt)
        self.botao_txt.pack(side="left")
        self.botao_csv = ttk.Button(barra, text="Exportar CSV", command=self.salvar_csv)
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
        texto.tag_configure("titulo", font=self.fonte_cartao, foreground=COR_ACENTO_ESCURO, spacing1=10,
                            spacing3=4)
        texto.tag_configure("rotulo", font=self.fonte_negrito, foreground=COR_MUDO)
        texto.tag_configure("suave", foreground=COR_MUDO)
        for nome, cor in ROBOS.items():
            texto.tag_configure(f"robo_{nome}", font=self.fonte_negrito, foreground=escurecer(cor))
        for resultado, cor in CORES_RESULTADO.items():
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
            bloco = tk.Frame(grade, bg=COR_BLOCO, highlightthickness=1, highlightbackground=COR_BORDA)
            bloco.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 4, 0 if i == 3 else 4))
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
        self.botao_zerar = ttk.Button(aba, text="Zerar estatísticas", command=self.zerar_estatisticas)
        self.botao_zerar.grid(row=4, column=0, sticky="w", pady=(14, 0))

    # ----- ações do jogador -----
    def mostrar(self, texto, erro=False, estilo=None):
        self.mensagem.grid()
        self.mensagem.configure(text=("Atenção: " if erro else "") + texto,
                                style="Erro.TLabel" if erro else (estilo or "Aviso.TLabel"))

    def _ler_semente(self):
        texto = self.var_semente.get().strip()
        if not texto:
            return None
        try:
            return int(texto)
        except ValueError:
            raise AcaoInvalida("A semente precisa ser um número inteiro (ou deixe o campo vazio).")

    def iniciar(self):
        try:
            self.partida = Partida(self.var_robo.get(), self._ler_semente())
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"Corrida iniciada com a semente {self.partida.semente}. Responda ao desafio "
                     "(opcional), compre um benefício se quiser e avance a rodada.", estilo="Sucesso.TLabel")
        self.atualizar()

    def avancar(self, _evento=None):
        if self.dialogo is not None:
            return
        if self.partida is None:
            self.iniciar()
            return
        try:
            relatorio = self.partida.jogar_rodada()
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        if relatorio.resultado:
            self.estatisticas.registrar(relatorio.resultado, relatorio.rodada)
            self.mostrar(f"Corrida encerrada na rodada {relatorio.rodada}. Veja o relatório abaixo.")
        else:
            self.mostrar(f"Rodada {relatorio.rodada} concluída. O relatório está na aba "
                         "“Último relatório”; um novo desafio está disponível.")
        self.abas.select(0)
        self.atualizar()

    def abrir_desafio(self):
        if self.partida is None or self.partida.finalizada or self.partida.desafio.respondido:
            return
        if self.dialogo is None:
            self.dialogo = DialogoDesafio(self, self.partida)

    def depois_de_responder(self, acertou):
        if acertou:
            self.mostrar("Resposta correta: +1 crédito.", estilo="Sucesso.TLabel")
        else:
            self.mostrar("Resposta incorreta: nenhum crédito foi descontado nem a posição mudou.",
                         estilo="Alerta.TLabel")
        self.atualizar()

    def comprar(self, beneficio):
        try:
            self.partida.comprar(beneficio)
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"{beneficio} comprado por {CUSTO_BENEFICIO[beneficio]} crédito(s). "
                     f"Será aplicado ao seu robô {self.partida.jogador} na próxima rodada.",
                     estilo="Sucesso.TLabel")
        self.atualizar()

    def nova_partida(self):
        if self.dialogo is not None:
            return
        if self.partida is not None and not self.partida.finalizada:
            if not self.confirmar("Nova partida", "A corrida em andamento será descartada. Continuar?"):
                return
        self.partida = None
        self.mostrar("Escolha o robô (pode ser outro) e clique em Iniciar corrida.")
        self.atualizar()

    def zerar_estatisticas(self):
        if self.confirmar("Zerar estatísticas", "Apagar as estatísticas de todas as partidas?"):
            self.estatisticas.zerar()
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
        self.mostrar(f"Arquivo salvo em {caminho}.", estilo="Sucesso.TLabel")

    # ----- atualização da tela a partir do estado -----
    def atualizar(self):
        p = self.partida
        em_andamento = p is not None and not p.finalizada
        estado_preparo = "normal" if p is None else "disabled"
        for radio in self.radios:
            radio.configure(state=estado_preparo)
        self.entrada_semente.configure(state=estado_preparo)
        self.dica_semente.configure(
            text=("Escolha e semente ficam bloqueadas durante a corrida. Use “Nova partida” para mudar."
                  if p is not None else
                  "Um número inteiro repete exatamente a mesma corrida. Em branco, a semente é sorteada."))
        self._atualizar_painel(p)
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
            marca.create_oval(2, 2, 14, 14, fill=cor, outline="#FFFFFF", width=2)
        else:
            marca.create_oval(2, 2, 14, 14, fill="#E2E8F0", outline="#94A3B8", width=1)

    def _atualizar_painel(self, p):
        escolhido = p.jogador if p else self.var_robo.get()
        c = self.campos
        c["Rodada"].set(str(p.rodada) if p else "0")
        self.dicas["Rodada"].set("Aguardando a largada" if p is None else
                                 "Corrida encerrada" if p.finalizada else "Em andamento")
        c["Seu robô"].set(f"{escolhido} (VOCÊ)" if escolhido else "nenhum escolhido ainda")
        self._pintar_marca(self.marcas["Seu robô"], ROBOS.get(escolhido))
        lider_unico = None
        if p is None or p.rodada == 0:
            c["Líder"].set("Ninguém ainda")
            self.dicas["Líder"].set("Todos na largada")
        else:
            lideres = p.lideres()
            nomes = ", ".join(r.nome for r in lideres)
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
                                           bg=CORES_RESULTADO[p.resultado])
            self.faixa_resultado.grid()
        else:
            self.faixa_resultado.grid_remove()

    def _atualizar_desafio_e_beneficios(self, p, em_andamento):
        neutro = dict(bg=COR_CARTAO, fg=COR_MUDO, padx=0, pady=0)
        if p is None:
            texto, visual = "O desafio da primeira rodada aparece quando a corrida começar.", neutro
        elif p.finalizada:
            texto, visual = "Corrida encerrada: novos desafios e compras estão bloqueados.", neutro
        elif p.desafio.respondido:
            if p.desafio.acertou:
                texto = "Respondido corretamente: +1 crédito. Só há uma resposta por rodada."
                visual = dict(bg=SELO_SUCESSO[0], fg=SELO_SUCESSO[1], padx=10, pady=8)
            else:
                texto = "Respondido incorretamente: nenhum crédito. Só há uma resposta por rodada."
                visual = dict(bg=SELO_ERRO[0], fg=SELO_ERRO[1], padx=10, pady=8)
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
                status = (f"Bloqueado: faltam {p.carteira.faltam_para(nome)} crédito(s) "
                          f"(você tem {p.carteira.creditos}).")
                cores = SELO_ALERTA
            else:
                status, cores, pode = "Disponível: você tem créditos suficientes.", SELO_SUCESSO, True
            self.status_beneficio[nome].configure(text=status, bg=cores[0], fg=cores[1])
            botao.configure(state="normal" if pode else "disabled", text="Comprado" if comprado else "Comprar")
        if p is not None and p.carteira.equipado:
            texto = (f"Equipado: {p.carteira.equipado}. Será aplicado ao seu robô {p.jogador} "
                     "(VOCÊ) na próxima rodada e consumido nela.")
            self.texto_equipado.configure(text=texto, bg=SELO_ACENTO[0], fg=SELO_ACENTO[1], padx=10, pady=8)
        else:
            texto = ("Nenhum benefício equipado. O benefício comprado vale só para a próxima "
                     "rodada e só para o seu robô.")
            self.texto_equipado.configure(text=texto, bg=COR_CARTAO, fg=COR_MUDO, padx=0, pady=0)

    def _atualizar_textos(self, p):
        if p is not None and p.relatorios:
            ultimo = exportacao.relatorio_em_texto(p.relatorios[-1], p.jogador)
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

    @staticmethod
    def _aplicar_tags(widget, conteudo):
        """Só estiliza o texto (títulos, nomes dos robôs, resultado); o conteúdo não muda."""
        for tag in widget.tag_names():
            if tag != "sel":
                widget.tag_remove(tag, "1.0", "end")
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
                for nome in ROBOS:
                    if linha.startswith((f"{nome}:", f"{nome} (VOCÊ):")):
                        widget.tag_add(f"robo_{nome}", inicio, f"{numero}.{linha.index(':')}")

    def _desenhar_barra_estatisticas(self, _evento=None):
        c = self.barra_estatisticas
        c.delete("all")
        largura, altura = max(c.winfo_width(), 100), int(c.cget("height"))
        e = self.estatisticas
        if e.partidas == 0:
            retangulo_arredondado(c, 1, 2, largura - 1, altura - 2, 8, fill="#E2E8F0", outline="")
            c.create_text(largura / 2, altura / 2, text="Nenhuma partida concluída ainda",
                          font=self.fonte_pequena, fill=COR_MUDO)
            return
        x = 1
        for quantidade, cor in ((e.vitorias, CORES_RESULTADO["Vitória"]),
                                (e.derrotas, CORES_RESULTADO["Derrota"]),
                                (e.empates, CORES_RESULTADO["Empate"])):
            if quantidade:
                fim = x + (largura - 2) * quantidade / e.partidas
                c.create_rectangle(x, 2, fim, altura - 2, fill=cor, outline="#FFFFFF", width=2)
                x = fim

    # ----- pista -----
    def _pilula(self, c, x, y, texto, fundo, cor, contorno=None):
        selo = self.fonte_selo
        largura, altura = selo.measure(texto) + 14, selo.metrics("linespace") + 4
        retangulo_arredondado(c, x, y - altura / 2, x + largura, y + altura / 2, altura / 2, fill=fundo,
                              outline=contorno or fundo)
        c.create_text(x + largura / 2, y, text=texto, font=selo, fill=cor)
        return largura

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
        ponto = max(6, int(linha * 0.32))     # bolinha ao lado do nome
        x_ponto = 12 + ponto
        x_nome = x_ponto + ponto + 8
        larg_voce, larg_lider = selo.measure("VOCÊ") + 14, selo.measure("LÍDER") + 14
        col_nome = max(max(negrito.measure(n) for n in nomes), larg_voce + 6 + larg_lider)
        col_pos = max(negrito.measure(f"Posição {LINHA_DE_CHEGADA}"), selo.measure("Chegou"),
                      pequena.measure(f"de {LINHA_DE_CHEGADA}"))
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
            retangulo_arredondado(c, 2, y0 + 1, largura - 2, y0 + faixa - 5, 12,
                                  fill=COR_ACENTO_CLARO if eh_jogador else COR_BLOCO,
                                  outline=COR_ACENTO if eh_jogador else COR_BORDA,
                                  width=2 if eh_jogador else 1)
            # Nome, marcador colorido e etiquetas de jogador e líder
            tem_selos = eh_jogador or eh_lider
            y_nome = meio - linha_s * 0.7 if tem_selos else meio
            c.create_oval(x_ponto - ponto, y_nome - ponto, x_ponto + ponto, y_nome + ponto,
                          fill=ROBOS[nome], outline="#FFFFFF", width=2)
            c.create_text(x_nome, y_nome, text=nome, anchor="w", font=negrito, fill=COR_TEXTO)
            x_selo = x_nome
            if eh_jogador:
                x_selo += self._pilula(c, x_selo, meio + linha * 0.55, "VOCÊ", COR_ACENTO, "#FFFFFF") + 6
            if eh_lider:
                self._pilula(c, x_selo, meio + linha * 0.55, "LÍDER", SELO_ALERTA[0], SELO_ALERTA[1],
                             contorno="#FCD34D")
            # Posição atual, tirada da partida
            posicao = p.posicao_de(nome) if p else 0
            chegou = posicao >= LINHA_DE_CHEGADA
            c.create_text(x_pos, meio - linha_p * 0.45, text=f"Posição {posicao}", anchor="e",
                          font=negrito, fill=COR_TEXTO)
            c.create_text(x_pos, meio + linha * 0.55, text="Chegou" if chegou else f"de {LINHA_DE_CHEGADA}",
                          anchor="e", font=selo if chegou else pequena,
                          fill=COR_ACERTO if chegou else COR_MUDO)
            # Barra de progresso
            x = x_ini + (x_fim - x_ini) * min(posicao, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
            espessura = max(8, int(linha * 0.4))
            c.create_line(x_ini, meio, x_fim, meio, fill="#CBD5E1", width=espessura, capstyle="round")
            for marca in range(0, LINHA_DE_CHEGADA + 1, 5):
                xm = x_ini + (x_fim - x_ini) * marca / LINHA_DE_CHEGADA
                c.create_line(xm, meio + espessura // 2 + 3, xm, meio + espessura // 2 + 3 + max(3, espessura // 2),
                              fill="#94A3B8")
            if x > x_ini:  # trecho já percorrido, na cor do robô
                c.create_line(x_ini, meio, x, meio, fill=ROBOS[nome], width=espessura, capstyle="round")
            if eh_jogador:
                c.create_oval(x - raio - 4, meio - raio - 4, x + raio + 4, meio + raio + 4,
                              outline=COR_ACENTO, width=2, tags="marcador")
            c.create_oval(x - raio, meio - raio, x + raio, meio + raio, fill=ROBOS[nome],
                          outline="#FFFFFF", width=3, tags="marcador")
        # Linha de largada tracejada e linha de chegada quadriculada
        fundo = topo + faixa * len(nomes) - 6
        c.create_line(x_ini, topo - 2, x_ini, fundo, fill="#64748B", dash=(4, 3), width=2)
        lado = 6
        for j, y in enumerate(range(int(topo), int(fundo), lado)):
            for k in range(2):
                cor = "#0F172A" if (j + k) % 2 == 0 else "#FFFFFF"
                c.create_rectangle(x_fim - lado + k * lado, y, x_fim + k * lado, min(y + lado, fundo),
                                   fill=cor, outline="")
        c.tag_raise("marcador")  # os marcadores ficam acima da linha de chegada
