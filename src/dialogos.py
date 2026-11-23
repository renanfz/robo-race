"""Janelas secundárias do SpeedPulse: o desafio da rodada e a ajuda «Como jogar»."""
import tkinter as tk
from tkinter import ttk

from config import AcaoInvalida
from janelas import sem_bordas
from tema import (COR_ACENTO_TEXTO, COR_BLOCO, COR_BORDA, COR_CARTAO, COR_MUDO, COR_TEXTO,
                   SELO_ACENTO, SELO_ERRO, SELO_NEUTRO, SELO_SUCESSO)
from widgets import BotaoRedondo, CartaoRedondo, RotuloRedondo


def posicionar(janela, raiz, descida=60):
    """Centraliza a janela sobre a principal sem deixá-la sair da tela."""
    janela.update_idletasks()
    largura, altura = janela.winfo_reqwidth(), janela.winfo_reqheight()
    x = raiz.winfo_rootx() + (raiz.winfo_width() - largura) // 2
    y = raiz.winfo_rooty() + descida
    x = max(0, min(x, janela.winfo_screenwidth() - largura - 10))
    y = max(0, min(y, janela.winfo_screenheight() - altura - 60))
    janela.geometry(f"+{x}+{y}")


class DialogoDesafio(tk.Toplevel):
    """Janela modal do desafio. Enquanto está aberta, a janela principal fica bloqueada.

    Teclado: 1/2/3 ou A/B/C escolhem a alternativa, Enter confirma (ou continua, depois da
    resposta) e Esc fecha."""

    def __init__(self, app, partida):
        super().__init__(app.raiz)
        # Mantém a janela oculta enquanto o layout e a posição final são calculados.
        # Sem isso, o Tk pode mapeá-la por um instante em (0, 0) durante update_idletasks().
        self.withdraw()
        self.overrideredirect(True)
        self.app, self.partida = app, partida
        pergunta = partida.desafio.pergunta
        self.title(f"Desafio da rodada {partida.rodada + 1}")
        self.transient(app.raiz)
        self.resizable(False, False)
        self.configure(bg=COR_CARTAO)
        # A largura do texto acompanha o tamanho da fonte escolhido (de Pequeno a Muito grande).
        largura_texto = app.fonte_texto.measure("0") * 52
        quadro = ttk.Frame(self, padding=22)
        quadro.pack(fill="both", expand=True)
        cima = ttk.Frame(quadro)
        cima.pack(fill="x")
        app._selo(cima, f"Rodada {partida.rodada + 1}", *SELO_ACENTO).pack(side="left")
        app._selo(cima, f"Tema: {pergunta.tema}", *SELO_NEUTRO).pack(side="left", padx=(8, 0))
        ttk.Label(quadro, text=pergunta.enunciado, wraplength=largura_texto + 20, justify="left",
                  font=app.fonte_cartao).pack(anchor="w", pady=(12, 14))
        self.escolha = tk.IntVar(value=-1)
        self.opcoes, self._molduras = [], []
        for i, texto in enumerate(pergunta.alternativas):
            moldura = CartaoRedondo(quadro, fill=COR_BLOCO, raio=14, fundo=COR_CARTAO)
            moldura.pack(anchor="w", fill="x", pady=3)
            opcao = tk.Radiobutton(moldura.interno, text=f"{chr(65 + i)}) {texto}", variable=self.escolha,
                                   value=i, anchor="w", justify="left", wraplength=largura_texto,
                                   command=self._selecionou, fg=COR_TEXTO, bg=COR_BLOCO,
                                   activebackground=COR_BLOCO, activeforeground=COR_TEXTO,
                                   selectcolor=COR_BLOCO, disabledforeground=COR_MUDO,
                                   relief="flat", bd=0, highlightthickness=0, padx=8, pady=6)
            opcao.pack(fill="x")
            self.opcoes.append(opcao)
            self._molduras.append(moldura)
        self.retorno = RotuloRedondo(quadro, app, font=app.fonte_negrito, wraplength=largura_texto + 10,
                                     padx=14, pady=10, raio=18)
        self.retorno.pack(anchor="w", fill="x", pady=(10, 0))
        botoes = ttk.Frame(quadro)
        botoes.pack(fill="x", pady=(14, 0))
        self.botao_confirmar = BotaoRedondo(botoes, app, "Confirmar resposta", self.confirmar, "principal",
                                            grande=True)
        self.botao_confirmar.configure(state="disabled")
        self.botao_confirmar.pack(side="left")
        self.botao_fechar = BotaoRedondo(botoes, app, "Fechar", self.fechar, "neutro")
        self.botao_fechar.pack(side="right")
        ttk.Label(quadro, text="Atalhos: 1, 2, 3 ou A, B, C escolhem · Enter confirma · Esc fecha",
                  style="Campo.TLabel", font=app.fonte_pequena).pack(anchor="w", pady=(10, 0))
        self.bind("<Return>", lambda _e: self.confirmar())
        self.bind("<Escape>", lambda _e: self.fechar())
        for i in range(len(pergunta.alternativas)):
            for tecla in {str(i + 1), chr(97 + i), chr(65 + i)}:
                self.bind(f"<Key-{tecla}>", lambda _e, i=i: self._atalho(i))
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        posicionar(self, app.raiz)
        sem_bordas(self)
        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        self.opcoes[0].focus_set()

    def _atalho(self, indice):
        if self.partida.desafio.respondido:
            return
        self.escolha.set(indice)
        self._selecionou()

    def _selecionou(self):
        self.botao_confirmar.configure(state="normal")

    def confirmar(self):
        if self.escolha.get() < 0 or str(self.botao_confirmar.cget("state")) == "disabled":
            return
        try:
            acertou = self.partida.responder(self.escolha.get())
        except AcaoInvalida as erro:
            self.retorno.configure(text=str(erro), tipo="alerta")
            return
        pergunta = self.partida.desafio.pergunta
        if acertou:
            veredito = "Resposta correta! Você ganhou 1 crédito."
        else:
            certa = f"{chr(65 + pergunta.correta)}) {pergunta.alternativas[pergunta.correta]}"
            veredito = f"Resposta incorreta. A alternativa certa era {certa}."
        self.retorno.configure(text=f"{veredito}\n{pergunta.explicacao}",
                               tipo="sucesso" if acertou else "alerta")
        for i, opcao in enumerate(self.opcoes):
            opcao.configure(state="disabled")
            if i == pergunta.correta:
                fundo, texto, marca = SELO_SUCESSO[0], SELO_SUCESSO[1], "  (correta)"
            elif i == self.escolha.get():
                fundo, texto, marca = SELO_ERRO[0], SELO_ERRO[1], "  (sua resposta)"
            else:
                continue
            self._molduras[i].estilizar(fill=fundo, borda=fundo)
            opcao.configure(bg=fundo, fg=texto, disabledforeground=texto, activebackground=fundo,
                            text=opcao.cget("text") + marca)
        self.botao_confirmar.configure(state="disabled")
        # Depois da resposta, o caminho natural é seguir em frente: destaque e Enter.
        self.botao_fechar.estilo = "principal"
        self.botao_fechar.configure(text="Continuar")
        self.botao_fechar.focus_set()
        self.app.depois_de_responder(acertou)

    def fechar(self):
        self.grab_release()
        self.destroy()
        self.app.dialogo = None
        self.app.atualizar()


class JanelaAjuda(tk.Toplevel):
    """«Como jogar»: regras e atalhos, montados a partir dos valores reais de config.py."""

    def __init__(self, app, linhas):
        try:
            foco_anterior = app.raiz.focus_get()
        except tk.TclError:
            foco_anterior = None
        super().__init__(app.raiz)
        self._foco_anterior = foco_anterior
        self.withdraw()
        self.overrideredirect(True)
        self.app = app
        self.title("Como jogar — SpeedPulse")
        self.transient(app.raiz)
        self.configure(bg=COR_CARTAO)
        quadro = ttk.Frame(self, padding=18)
        quadro.pack(fill="both", expand=True)
        texto = tk.Text(quadro, wrap="word", width=64, height=22, relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=COR_BORDA, highlightcolor=COR_BORDA,
                        background=COR_BLOCO, foreground=COR_TEXTO, padx=14, pady=10,
                        spacing1=2, spacing3=2, font=app.fonte_texto)
        barra = ttk.Scrollbar(quadro, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.tag_configure("titulo", font=app.fonte_cartao, foreground=COR_ACENTO_TEXTO, spacing1=10, spacing3=4)
        for linha in linhas:
            if linha.startswith("# "):
                texto.insert("end", linha[2:] + "\n", "titulo")
            else:
                texto.insert("end", linha + "\n")
        texto.configure(state="disabled")
        texto.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns", padx=(6, 0))
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(0, weight=1)
        fechar = BotaoRedondo(quadro, app, "Fechar", self.fechar, "principal")
        fechar.grid(row=1, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.bind("<Escape>", lambda _e: self.fechar())
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        posicionar(self, app.raiz, descida=40)
        sem_bordas(self)
        self.deiconify()
        fechar.focus_set()

    def fechar(self):
        self.destroy()
        self.app._ajuda = None

        def restaurar_foco():
            try:
                raiz = self.app.raiz
                if raiz.state() == "withdrawn":
                    raiz.deiconify()
                raiz.lift()
                raiz.focus_force()
                destino = self._foco_anterior
                controles_de_texto = (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text)
                if destino is None or not destino.winfo_exists() or not isinstance(destino, controles_de_texto):
                    entrada_semente = getattr(self.app, "entrada_semente_selecao", None)
                    campo_semente = getattr(entrada_semente, "campo", None)
                    if (campo_semente is not None and campo_semente.winfo_ismapped()
                            and str(campo_semente.cget("state")) == "normal"):
                        destino = campo_semente
                    else:
                        destino = self.app.botao_principal
                if str(destino.cget("state")) != "disabled":
                    destino.focus_force()
            except tk.TclError:
                pass

        self.app.raiz.after_idle(restaurar_foco)
