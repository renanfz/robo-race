import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

import exportacao
from corrida import Partida
from estatisticas import EstatisticasGerais
from regras import CUSTO_BENEFICIO, LINHA_DE_CHEGADA, ROBOS, AcaoInvalida

# Desafio 05: tamanhos de texto selecionáveis.
TAMANHOS_DE_TEXTO = {"Pequeno": 10, "Médio": 12, "Grande": 14, "Muito grande": 17}
TAMANHO_INICIAL = "Médio"
LARGURA_MINIMA = 760

COR_TEXTO = "#111827"
COR_DESTAQUE_FUNDO = "#FEF3C7"
COR_DESTAQUE_TEXTO = "#92400E"
CORES_RESULTADO = {"Vitória": "#166534", "Derrota": "#991B1B", "Empate": "#854D0E"}

DESCRICAO_BENEFICIOS = ("Turbo: soma 3 posições ao seu robô depois do evento, mesmo se houver pane. "
                        "Escudo: troca pane, óleo ou buraco por movimento normal e é gasto "
                        "mesmo sem obstáculo.")


class AreaRolavel(ttk.Frame):
    """Frame com rolagem. O conteúdo acompanha a janela e, se ela ficar menor que o
    necessário, aparecem barras de rolagem em vez de cortar controles."""

    def __init__(self, pai, largura_minima, ao_ajustar=None):
        super().__init__(pai)
        self.largura_minima = largura_minima
        self.ao_ajustar = ao_ajustar
        self._medidas = None
        self.tela = tk.Canvas(self, highlightthickness=0)
        self.barra_v = ttk.Scrollbar(self, orient="vertical", command=self.tela.yview)
        self.barra_h = ttk.Scrollbar(self, orient="horizontal", command=self.tela.xview)
        self.tela.configure(yscrollcommand=self.barra_v.set, xscrollcommand=self.barra_h.set)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tela.grid(row=0, column=0, sticky="nsew")
        self.conteudo = ttk.Frame(self.tela)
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


class DialogoDesafio(tk.Toplevel):
    """Janela modal do desafio. Enquanto está aberta, a janela principal fica bloqueada."""

    def __init__(self, app, partida):
        super().__init__(app.raiz)
        self.app, self.partida = app, partida
        pergunta = partida.desafio.pergunta
        self.title(f"Desafio da rodada {partida.rodada + 1}")
        self.transient(app.raiz)
        self.resizable(False, False)
        quadro = ttk.Frame(self, padding=16)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text=f"Tema: {pergunta.tema}", font=app.fonte_negrito).pack(anchor="w")
        ttk.Label(quadro, text=pergunta.enunciado, wraplength=480, justify="left").pack(
            anchor="w", pady=(6, 10))
        self.escolha = tk.IntVar(value=-1)
        self.opcoes = []
        for i, texto in enumerate(pergunta.alternativas):
            opcao = tk.Radiobutton(quadro, text=f"{chr(65 + i)}) {texto}", variable=self.escolha,
                                   value=i, anchor="w", justify="left", wraplength=480,
                                   command=self._selecionou, fg=COR_TEXTO)
            opcao.pack(anchor="w", fill="x", pady=2)
            self.opcoes.append(opcao)
        self.retorno = ttk.Label(quadro, text="", wraplength=480, justify="left")
        self.retorno.pack(anchor="w", fill="x", pady=(10, 0))
        botoes = ttk.Frame(quadro)
        botoes.pack(fill="x", pady=(12, 0))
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
            self.retorno.configure(text=str(erro))
            return
        pergunta = self.partida.desafio.pergunta
        if acertou:
            veredito = "Resposta correta! Você ganhou 1 crédito."
        else:
            certa = f"{chr(65 + pergunta.correta)}) {pergunta.alternativas[pergunta.correta]}"
            veredito = f"Resposta incorreta. A alternativa certa era {certa}."
        self.retorno.configure(text=f"{veredito}\n{pergunta.explicacao}", font=self.app.fonte_negrito)
        for opcao in self.opcoes:
            opcao.configure(state="disabled")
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
        self._rotulos_com_quebra = []
        raiz.title("RoboRace — corrida e desafios de programação")
        raiz.geometry(f"1100x{min(900, raiz.winfo_screenheight() - 80)}")
        raiz.minsize(480, 360)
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
        self.fonte_texto = tkfont.nametofont("TkTextFont")
        self.fonte_negrito = tkfont.Font(family=base.cget("family"), weight="bold")
        self.fonte_titulo = tkfont.Font(family=base.cget("family"), weight="bold")
        self.fonte_principal = tkfont.Font(family=base.cget("family"), weight="bold")
        estilo = ttk.Style()
        try:
            estilo.theme_use("clam")
        except tk.TclError:
            pass
        estilo.configure("Principal.TButton", font=self.fonte_principal, padding=(12, 8))
        estilo.configure("Negrito.TLabel", font=self.fonte_negrito)
        estilo.configure("Titulo.TLabel", font=self.fonte_titulo)
        estilo.configure("Erro.TLabel", font=self.fonte_negrito, foreground="#B91C1C")

    def aplicar_tamanho(self, nome):
        """Desafio 05: muda a fonte de todo o programa (pista, painéis, relatórios, controles)."""
        tamanho = TAMANHOS_DE_TEXTO[nome]
        for fonte in self._fontes_do_sistema:
            fonte.configure(size=tamanho)
        self.fonte_negrito.configure(size=tamanho)
        self.fonte_principal.configure(size=tamanho + 2)
        self.fonte_titulo.configure(size=tamanho + 8)
        self.var_tamanho.set(nome)
        self.raiz.after_idle(self._reajustar)

    def _reajustar(self):
        self.area.ajustar()
        self.desenhar_pista()

    def _rotulo(self, pai, fracao=1.0, margem=34, classe=ttk.Label, **opcoes):
        """Rótulo com quebra de linha que acompanha a largura da janela.
        fracao: parte da largura que a coluna ocupa; margem: pixels (ou função) de folga."""
        rotulo = classe(pai, justify="left", **opcoes)
        self._rotulos_com_quebra.append((rotulo, fracao, margem))
        return rotulo

    def _ajustar_quebras(self, largura_base):
        mudou = False
        for rotulo, fracao, margem in self._rotulos_com_quebra:
            folga = margem() if callable(margem) else margem
            nova = max(140, int(largura_base * fracao) - folga)
            if int(float(str(rotulo.cget("wraplength")) or 0)) != nova:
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
        c.columnconfigure(0, weight=3)
        c.columnconfigure(1, weight=2)
        c.rowconfigure(1, weight=1)
        esquerda = ttk.Frame(c)
        esquerda.grid(row=1, column=0, sticky="nsew", padx=(12, 6), pady=(0, 10))
        esquerda.columnconfigure(0, weight=1)
        esquerda.rowconfigure(2, weight=1)
        direita = ttk.Frame(c)
        direita.grid(row=1, column=1, sticky="nsew", padx=(6, 12), pady=(0, 10))
        direita.columnconfigure(0, weight=1)
        self._montar_cabecalho(c)
        self._montar_preparacao(esquerda)
        self._montar_pista(esquerda)
        self._montar_abas(esquerda)
        self._montar_painel(direita)
        self._montar_desafio_e_beneficios(direita)

    def _montar_cabecalho(self, c):
        quadro = ttk.Frame(c, padding=(12, 10, 12, 4))
        quadro.grid(row=0, column=0, columnspan=2, sticky="ew")
        quadro.columnconfigure(1, weight=1)
        ttk.Label(quadro, text="RoboRace", style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        self.var_tamanho = tk.StringVar()
        ttk.Label(quadro, text="Tamanho do texto:").grid(row=0, column=2, sticky="e", padx=(0, 6))
        self.combo_tamanho = ttk.Combobox(quadro, textvariable=self.var_tamanho, state="readonly",
                                          values=list(TAMANHOS_DE_TEXTO), width=13)
        self.combo_tamanho.grid(row=0, column=3, sticky="e")
        self.combo_tamanho.bind("<<ComboboxSelected>>",
                                lambda _e: self.aplicar_tamanho(self.var_tamanho.get()))

    def _montar_preparacao(self, c):
        quadro = ttk.LabelFrame(c, text="1. Preparar a partida", padding=10)
        quadro.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(quadro, text="Escolha seu robô antes da largada:").grid(row=0, column=0, sticky="w")
        self.var_robo = tk.StringVar(value="")
        linha = ttk.Frame(quadro)
        linha.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.radios = []
        for nome in ROBOS:
            radio = ttk.Radiobutton(linha, text=nome, value=nome, variable=self.var_robo,
                                    command=self.desenhar_pista)
            radio.pack(side="left", padx=(0, 14))
            self.radios.append(radio)
        ttk.Label(quadro, text="Semente (opcional, número inteiro):").grid(
            row=2, column=0, sticky="w", pady=(8, 0))
        self.var_semente = tk.StringVar()
        self.entrada_semente = ttk.Entry(quadro, textvariable=self.var_semente, width=12)
        self.entrada_semente.grid(row=3, column=0, sticky="w", pady=(2, 0))

    def _montar_pista(self, c):
        quadro = ttk.LabelFrame(c, text="2. Pista", padding=6)
        quadro.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        quadro.columnconfigure(0, weight=1)
        self.pista = tk.Canvas(quadro, bg="#F8FAFC", highlightthickness=1, width=10,
                               highlightbackground="#CBD5E1")
        self.pista.grid(row=0, column=0, sticky="ew")
        self.pista.bind("<Configure>", self.desenhar_pista)

    def _montar_desafio_e_beneficios(self, c):
        quadro = ttk.LabelFrame(c, text="3. Desafio e benefícios", padding=10)
        quadro.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        quadro.columnconfigure(0, weight=1)
        self.texto_desafio = self._rotulo(quadro, fracao=0.4, margem=56)
        self.texto_desafio.grid(row=0, column=0, sticky="ew")
        self.botao_responder = ttk.Button(quadro, text="Responder desafio…", command=self.abrir_desafio)
        self.botao_responder.grid(row=1, column=0, sticky="w", pady=(6, 10))
        ttk.Separator(quadro).grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(quadro, text="Benefícios para a próxima rodada", style="Negrito.TLabel").grid(
            row=3, column=0, sticky="w")
        self.botoes_beneficio, self.status_beneficio = {}, {}
        for i, nome in enumerate(CUSTO_BENEFICIO):
            botao = ttk.Button(quadro, text=f"Comprar {nome} — {CUSTO_BENEFICIO[nome]} crédito(s)",
                               command=lambda n=nome: self.comprar(n))
            botao.grid(row=4 + 2 * i, column=0, sticky="ew", pady=(4, 0))
            status = self._rotulo(quadro, fracao=0.4, margem=56)
            status.grid(row=5 + 2 * i, column=0, sticky="ew")
            self.botoes_beneficio[nome], self.status_beneficio[nome] = botao, status
        linha = 4 + 2 * len(CUSTO_BENEFICIO)
        self.texto_equipado = self._rotulo(quadro, fracao=0.4, margem=56, style="Negrito.TLabel")
        self.texto_equipado.grid(row=linha, column=0, sticky="ew", pady=(8, 0))
        self._rotulo(quadro, fracao=0.4, margem=56, text=DESCRICAO_BENEFICIOS).grid(
            row=linha + 1, column=0, sticky="ew", pady=(6, 0))

    def _montar_painel(self, c):
        quadro = ttk.LabelFrame(c, text="4. Painel da partida", padding=10)
        quadro.grid(row=0, column=0, sticky="nsew")
        quadro.columnconfigure(1, weight=1)
        self.campos = {}
        for i, titulo in enumerate(("Rodada", "Seu robô", "Líder", "Acertos", "Créditos",
                                    "Equipado", "Semente usada")):
            ttk.Label(quadro, text=f"{titulo}:", style="Negrito.TLabel").grid(
                row=i, column=0, sticky="nw", pady=1)
            variavel = tk.StringVar()
            self._rotulo(quadro, fracao=0.4, textvariable=variavel,
                         margem=lambda: 62 + self.fonte_negrito.measure("Semente usada:")).grid(
                row=i, column=1, sticky="w", padx=(8, 0))
            self.campos[titulo] = variavel
        self.botao_principal = ttk.Button(quadro, style="Principal.TButton", command=self.avancar)
        self.botao_principal.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 4))
        self.botao_nova = ttk.Button(quadro, text="Nova partida", command=self.nova_partida)
        self.botao_nova.grid(row=8, column=0, columnspan=2, sticky="ew")
        self.mensagem = self._rotulo(quadro, fracao=0.4, margem=56)
        self.mensagem.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.faixa_resultado = self._rotulo(quadro, fracao=0.4, margem=76, classe=tk.Label, text="",
                                            fg="white", anchor="w", padx=8, pady=6,
                                            font=self.fonte_negrito)
        self.faixa_resultado.grid(row=10, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.faixa_resultado.grid_remove()

    def _montar_abas(self, c):
        self.abas = ttk.Notebook(c)
        self.abas.grid(row=2, column=0, sticky="nsew")
        self.texto_ultimo = self._criar_aba_de_texto("Último relatório")
        aba_historico = self._criar_aba_de_texto("Histórico")
        self.texto_historico = aba_historico
        barra = ttk.Frame(aba_historico.master)
        barra.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.botao_txt = ttk.Button(barra, text="Salvar TXT", command=self.salvar_txt)
        self.botao_txt.pack(side="left")
        self.botao_csv = ttk.Button(barra, text="Exportar CSV", command=self.salvar_csv)
        self.botao_csv.pack(side="left", padx=8)
        self.texto_estatisticas = self._criar_aba_de_texto("Estatísticas")
        self.botao_zerar = ttk.Button(self.texto_estatisticas.master, text="Zerar estatísticas",
                                      command=self.zerar_estatisticas)
        self.botao_zerar.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def _criar_aba_de_texto(self, titulo):
        aba = ttk.Frame(self.abas, padding=8)
        aba.columnconfigure(0, weight=1)
        aba.rowconfigure(0, weight=1)
        self.abas.add(aba, text=titulo)
        texto = tk.Text(aba, wrap="word", height=9, width=10, state="disabled", relief="flat",
                        font="TkTextFont",
                        background="#FFFFFF", foreground=COR_TEXTO, padx=8, pady=6)
        barra = ttk.Scrollbar(aba, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        texto.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")
        return texto

    # ----- ações do jogador -----
    def mostrar(self, texto, erro=False):
        self.mensagem.configure(text=("Atenção: " if erro else "") + texto,
                                style="Erro.TLabel" if erro else "TLabel")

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
                     "(opcional), compre um benefício se quiser e avance a rodada.")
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
        self.mostrar("Resposta correta: +1 crédito." if acertou
                     else "Resposta incorreta: nenhum crédito foi descontado nem a posição mudou.")
        self.atualizar()

    def comprar(self, beneficio):
        try:
            self.partida.comprar(beneficio)
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        self.mostrar(f"{beneficio} comprado por {CUSTO_BENEFICIO[beneficio]} crédito(s). "
                     f"Será aplicado ao seu robô {self.partida.jogador} na próxima rodada.")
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
        self.mostrar(f"Arquivo salvo em {caminho}.")

    # ----- atualização da tela a partir do estado -----
    def atualizar(self):
        p = self.partida
        em_andamento = p is not None and not p.finalizada
        estado_preparo = "normal" if p is None else "disabled"
        for radio in self.radios:
            radio.configure(state=estado_preparo)
        self.entrada_semente.configure(state=estado_preparo)
        self._atualizar_painel(p)
        self._atualizar_desafio_e_beneficios(p, em_andamento)
        self._atualizar_textos(p)
        self.desenhar_pista()
        self.botao_principal.configure(
            text=("Iniciar corrida (Enter)" if p is None else
                  "Avançar rodada (Enter)" if em_andamento else "Corrida encerrada"),
            state="disabled" if (p is not None and p.finalizada) else "normal")
        tem_relatorios = p is not None and bool(p.relatorios)
        for botao in (self.botao_txt, self.botao_csv):
            botao.configure(state="normal" if tem_relatorios else "disabled")

    def _atualizar_painel(self, p):
        escolhido = p.jogador if p else self.var_robo.get()
        c = self.campos
        c["Rodada"].set(str(p.rodada) if p else "0 (aguardando a largada)")
        c["Seu robô"].set(f"{escolhido} (VOCÊ)" if escolhido else "nenhum escolhido ainda")
        if p is None or p.rodada == 0:
            c["Líder"].set("ninguém ainda (todos na largada)")
        else:
            lideres = p.lideres()
            nomes = ", ".join(r.nome for r in lideres)
            c["Líder"].set(f"{nomes} ({lideres[0].posicao})" if len(lideres) == 1
                           else f"empate entre {nomes} ({lideres[0].posicao})")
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
        if p is None:
            texto = "O desafio da primeira rodada aparece quando a corrida começar."
        elif p.finalizada:
            texto = "Corrida encerrada: novos desafios e compras estão bloqueados."
        elif p.desafio.respondido:
            ganho = "+1 crédito" if p.desafio.acertou else "nenhum crédito"
            texto = (f"Desafio da rodada {p.rodada + 1}: {p.desafio.resultado.lower()} ({ganho}). "
                     "Só há uma resposta por rodada.")
        else:
            texto = (f"Desafio da rodada {p.rodada + 1} disponível. Responder é opcional e cada "
                     "acerto vale 1 crédito.")
        self.texto_desafio.configure(text=texto)
        disponivel = em_andamento and not p.desafio.respondido
        self.botao_responder.configure(state="normal" if disponivel else "disabled")
        for nome, botao in self.botoes_beneficio.items():
            pode = False
            if not em_andamento:
                status = "Indisponível: não há corrida em andamento."
            elif p.carteira.equipado:
                status = "Indisponível: já há um benefício equipado para a próxima rodada."
            elif p.carteira.creditos < CUSTO_BENEFICIO[nome]:
                status = (f"Bloqueado: faltam {p.carteira.faltam_para(nome)} crédito(s) "
                          f"(você tem {p.carteira.creditos}).")
            else:
                status, pode = "Disponível: você tem créditos suficientes.", True
            self.status_beneficio[nome].configure(text=status)
            botao.configure(state="normal" if pode else "disabled")
        if p is not None and p.carteira.equipado:
            texto = (f"Equipado: {p.carteira.equipado}. Será aplicado ao seu robô {p.jogador} "
                     "(VOCÊ) na próxima rodada e consumido nela.")
        else:
            texto = ("Nenhum benefício equipado. O benefício comprado vale só para a próxima "
                     "rodada e só para o seu robô.")
        self.texto_equipado.configure(text=texto)

    def _atualizar_textos(self, p):
        if p is not None and p.relatorios:
            ultimo = exportacao.relatorio_em_texto(p.relatorios[-1], p.jogador)
        else:
            ultimo = "Nenhuma rodada jogada ainda. O relatório de cada rodada aparece aqui."
        historico = exportacao.historico_em_texto(p) if p else "Nenhuma partida em andamento."
        e = self.estatisticas
        estatisticas = (f"Partidas concluídas: {e.partidas}\nVitórias: {e.vitorias}\n"
                        f"Derrotas: {e.derrotas}\nEmpates: {e.empates}\n"
                        f"Média de rodadas por partida: {e.media_rodadas:.1f}".replace(".", ","))
        self._definir_texto(self.texto_ultimo, ultimo)
        self._definir_texto(self.texto_historico, historico, rolar_ao_fim=True)
        self._definir_texto(self.texto_estatisticas, estatisticas)

    @staticmethod
    def _definir_texto(widget, conteudo, rolar_ao_fim=False):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", conteudo)
        widget.configure(state="disabled")
        widget.see("end" if rolar_ao_fim else "1.0")

    # ----- pista -----
    def desenhar_pista(self, _evento=None):
        c = self.pista
        c.delete("all")
        fonte, pequena = self.fonte_negrito, self.fonte_texto
        linha = fonte.metrics("linespace")
        nomes = list(ROBOS)
        p = self.partida
        jogador = p.jogador if p else self.var_robo.get()
        largura = max(c.winfo_width(), 300)
        x_ini = max(fonte.measure(n) for n in nomes + ["★ VOCÊ"]) + 40
        meia_chegada = fonte.measure("CHEGADA (30)") // 2
        x_fim = largura - meia_chegada - 12
        topo = linha + 16
        faixa = int(linha * 4.3)
        altura = topo + faixa * len(nomes) + 6
        if int(c.cget("height")) != altura:
            c.configure(height=altura)
            self.raiz.after_idle(self.area.ajustar)
        c.create_text(x_ini, 8, text="LARGADA (0)", anchor="n", font=fonte, fill=COR_TEXTO)
        c.create_text(x_fim, 8, text=f"CHEGADA ({LINHA_DE_CHEGADA})", anchor="n", font=fonte,
                      fill=COR_TEXTO)
        raio = max(9, int(linha * 0.55))
        for i, nome in enumerate(nomes):
            y0 = topo + i * faixa
            meio = y0 + faixa // 2
            destaque = nome == jogador
            c.create_rectangle(4, y0, largura - 4, y0 + faixa - 4,
                               fill=COR_DESTAQUE_FUNDO if destaque else ("#FFFFFF" if i % 2 else "#F1F5F9"),
                               outline=COR_DESTAQUE_TEXTO if destaque else "#CBD5E1",
                               width=3 if destaque else 1)
            c.create_text(12, meio - (linha * 0.55 if destaque else 0), text=nome, anchor="w",
                          font=fonte, fill=COR_TEXTO)
            if destaque:
                c.create_text(12, meio + linha * 0.55, text="★ VOCÊ", anchor="w", font=fonte,
                              fill=COR_DESTAQUE_TEXTO)
            c.create_line(x_ini, meio, x_fim, meio, fill="#64748B", width=4)
            posicao = p.posicao_de(nome) if p else 0
            x = x_ini + (x_fim - x_ini) * min(posicao, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
            c.create_oval(x - raio, meio - raio, x + raio, meio + raio, fill=ROBOS[nome],
                          outline=COR_TEXTO if destaque else "#FFFFFF", width=4 if destaque else 2)
            if destaque:
                altura_seta = max(6, int(linha * 0.3))
                base = meio - raio - 3
                c.create_polygon(x - 7, base - altura_seta, x + 7, base - altura_seta, x, base,
                                 fill=COR_DESTAQUE_TEXTO, outline="")
                c.create_text(x, base - altura_seta - 1, text="VOCÊ", anchor="s", font=fonte,
                              fill=COR_DESTAQUE_TEXTO)
            rotulo = f"Posição {posicao}" + (" — chegou" if posicao >= LINHA_DE_CHEGADA else "")
            meia = pequena.measure(rotulo) / 2
            c.create_text(min(max(x, meia + 8), largura - meia - 8), meio + raio + 2, text=rotulo,
                          anchor="n", font=pequena, fill=COR_TEXTO)
        for x in (x_ini, x_fim):
            c.create_line(x, topo - 4, x, topo + faixa * len(nomes) - 4, fill=COR_TEXTO, dash=(5, 3),
                          width=2)
