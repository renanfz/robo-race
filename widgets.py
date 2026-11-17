"""Widgets desenhados à mão (Canvas) do RoboRace: botões, cartões, rótulos e campos arredondados.

Todos oferecem a interface básica dos widgets ttk equivalentes (invoke, state, cget, configure),
para o restante do programa não depender do desenho.
"""
import tkinter as tk
from tkinter import ttk

from tema import (COR_ACENTO, COR_ACENTO_CLARO, COR_ACENTO_TEXTO, COR_BLOCO, COR_BORDA,
                   COR_BOTAO_DESABILITADO, COR_BRANCO, COR_CARTAO, COR_MUDO, COR_PAGINA, COR_TEXTO,
                   ESTILOS_BOTAO, SELO_ERRO, TIPOS_ROTULO)

def retangulo_arredondado(c, x0, y0, x1, y1, raio, exato=False, **opcoes):
    raio = min(raio, (x1 - x0) / 2, (y1 - y0) / 2)
    if exato:  # cantos em arcos de círculo com o raio pedido (o polígono suavizado arredonda menos)
        import math
        pontos = []
        for cx, cy, ini in ((x1 - raio, y0 + raio, -90), (x1 - raio, y1 - raio, 0),
                            (x0 + raio, y1 - raio, 90), (x0 + raio, y0 + raio, 180)):
            for i in range(9):
                a = math.radians(ini + 90 * i / 8)
                pontos += [cx + raio * math.cos(a), cy + raio * math.sin(a)]
        return c.create_polygon(pontos, **opcoes)
    pontos = [x0 + raio, y0, x1 - raio, y0, x1, y0, x1, y0 + raio, x1, y1 - raio, x1, y1,
              x1 - raio, y1, x0 + raio, y1, x0, y1, x0, y1 - raio, x0, y0 + raio, x0, y0]
    return c.create_polygon(pontos, smooth=True, **opcoes)


def desenhar_robo(c, cx, cy, tamanho, cor, fundo=COR_BRANCO):
    """Desenha um robô simples colorido em um Canvas existente.

    O desenho cabe num quadrado de lado `tamanho` centrado em (cx, cy); largura e altura
    usam a mesma escala k, então o robô nunca fica achatado nem esticado."""
    k = tamanho / 32
    cy = cy + 2.4*k  # o desenho ocupa de -15,7 a +11: este deslocamento o centraliza no quadrado
    # antena
    c.create_line(cx, cy - 11*k, cx, cy - 8*k, fill=cor, width=max(1, 2*k))
    c.create_oval(cx - 2.4*k, cy - 15.8*k, cx + 2.4*k, cy - 11*k, fill=cor, outline=cor)
    # corpo e laterais
    c.create_rectangle(cx - 10*k, cy - 8*k, cx + 10*k, cy + 11*k, fill=cor, outline=cor)
    c.create_rectangle(cx - 14*k, cy - 2.5*k, cx - 9*k, cy + 5.5*k, fill=cor, outline=cor)
    c.create_rectangle(cx + 9*k, cy - 2.5*k, cx + 14*k, cy + 5.5*k, fill=cor, outline=cor)
    # olhos e boca
    r = max(1, 2.4*k)
    for ex in (cx - 5*k, cx + 5*k):
        c.create_oval(ex-r, cy - 1.5*k-r, ex+r, cy - 1.5*k+r, fill=fundo, outline=fundo)
    retangulo_arredondado(c, cx - 5*k, cy + 5.2*k, cx + 5*k, cy + 7.6*k, 1*k, fill=fundo, outline=fundo)


class CampoArredondado(tk.Frame):
    """Campo ttk sobre uma moldura Canvas arredondada, sem mudar o controle interno."""

    def __init__(self, pai, app, tipo="entrada", **opcoes):
        super().__init__(pai, bg=COR_CARTAO, bd=0, highlightthickness=0)
        self.app = app
        self.tipo = tipo
        estilo = "CampoInterno.TEntry" if tipo == "entrada" else "CampoInterno.TCombobox"
        self.campo = (ttk.Entry(self, style=estilo, **opcoes) if tipo == "entrada"
                      else ttk.Combobox(self, style=estilo, **opcoes))
        self.moldura = tk.Canvas(self, bg=COR_CARTAO, highlightthickness=0, bd=0)
        self.moldura.place(relx=0, rely=0, relwidth=1, relheight=1)
        tk.Misc.lower(self.moldura)  # a moldura fica atrás do campo (Canvas.lower atuaria nos itens)
        # margem de 3px: os cantos retos do campo interno ficam dentro do arco de 8px da moldura
        self.campo.place(x=3, y=3, relwidth=1, width=-6, relheight=1, height=-6)
        self._foco = False
        self.campo.bind("<FocusIn>", self._ao_focar, add="+")
        self.campo.bind("<FocusOut>", self._ao_desfocar, add="+")
        self.bind("<Configure>", self._desenhar)
        self.update_idletasks()
        largura = self.campo.winfo_reqwidth() + (20 if tipo != "entrada" else 10)
        altura = self.campo.winfo_reqheight() + 6
        self.configure(width=largura, height=altura)
        self.pack_propagate(False)
        self._desenhar()

    def atualizar_medidas(self):
        self.update_idletasks()
        largura = self.campo.winfo_reqwidth() + (20 if self.tipo != "entrada" else 10)
        altura = self.campo.winfo_reqheight() + 6
        self.configure(width=largura, height=altura)
        self._desenhar()

    def _desenhar(self, _evento=None):
        self.moldura.delete("all")
        largura, altura = max(1, self.winfo_width()), max(1, self.winfo_height())
        cor_borda = COR_ACENTO if self._foco else COR_BORDA
        retangulo_arredondado(self.moldura, 1, 1, largura - 1, altura - 1, 8,
                              fill=COR_BLOCO, outline=cor_borda, width=1)

    def _ao_focar(self, _evento=None):
        self._foco = True
        self._desenhar()

    def _ao_desfocar(self, _evento=None):
        self._foco = False
        self._desenhar()

    def configure(self, cnf=None, **kwargs):
        if hasattr(self, "campo") and kwargs and set(kwargs).issubset({"state", "values", "textvariable", "width"}):
            return self.campo.configure(cnf, **kwargs)
        return super().configure(cnf, **kwargs)

    config = configure

    def cget(self, chave):
        if hasattr(self, "campo") and chave == "state":
            return self.campo.cget(chave)
        return super().cget(chave)

    def bind(self, sequence=None, func=None, add=None):
        if hasattr(self, "campo") and sequence == "<<ComboboxSelected>>":
            return self.campo.bind(sequence, func, add)
        return super().bind(sequence, func, add)



class AreaRolavel(ttk.Frame):
    """Frame com rolagem. O conteúdo acompanha a janela e, se ela ficar menor que o
    necessário, aparecem barras de rolagem em vez de cortar controles."""

    def __init__(self, pai, largura_minima, ao_ajustar=None):
        super().__init__(pai, style="Pagina.TFrame")
        self.largura_minima = largura_minima
        self.ao_ajustar = ao_ajustar
        self._medidas = None
        self._ids_reverificar = {}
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
        self._agendar("ocioso", self.after_idle, self._reverificar)
        self._agendar("atraso", lambda f: self.after(40, f), self._reverificar)

    def _agendar(self, chave, agendador, funcao):
        """Mantém só um agendamento de cada tipo: eventos de redimensionamento em sequência
        não acumulam timers."""
        antigo = self._ids_reverificar.pop(chave, None)
        if antigo is not None:
            try:
                self.after_cancel(antigo)
            except tk.TclError:
                pass
        self._ids_reverificar[chave] = agendador(funcao)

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
        try:  # a roda do mouse sobre um diálogo não deve rolar a página que está atrás dele
            if evento.widget.winfo_toplevel() is not self.winfo_toplevel():
                return
        except (AttributeError, KeyError, tk.TclError):
            pass
        passo = -1 if (evento.num == 4 or getattr(evento, "delta", 0) > 0) else 1
        self.tela.yview_scroll(passo * 2, "units")


class Icone(tk.Canvas):
    """Ícone simples desenhado com formas do próprio Tk (não depende de fonte nem de imagem)."""

    def __init__(self, pai, nome, cor, app, fundo=COR_CARTAO):
        self.nome, self.cor, self.app = nome, cor, app
        super().__init__(pai, bg=fundo, highlightthickness=0, bd=0, width=24, height=24)
        self.configure(width=24, height=24)
        self.desenhar()
        app.redimensionaveis.append(self)

    def desenhar(self):
        lado = max(18, int(self.app.fonte_texto.metrics("linespace") * 1.15))
        self.delete("all")
        self.configure(width=lado, height=lado)
        self.config(width=lado, height=lado)
        k = lado / 24

        def P(*valores):
            return [v * k for v in valores]

        cor, nome = self.cor, self.nome
        if nome == "logo":
            desenhar_robo(self, lado / 2, lado / 2, lado, cor, fundo=self.cget("bg"))
        elif nome == "ajustes":
            for y, x in ((6, 8), (12, 16), (18, 10)):
                self.create_line(*P(3, y, 21, y), fill=cor, width=max(2, 2 * k))
                self.create_oval(*P(x - 3, y - 3, x + 3, y + 3), fill=COR_BRANCO, outline=cor,
                                 width=max(2, 2 * k))
        elif nome == "bandeira":
            self.create_line(*P(6, 3, 6, 22), fill=cor, width=max(2, 2 * k))
            self.create_polygon(*P(6, 4, 20, 8.5, 6, 13), fill=cor, outline="")
        elif nome == "painel":
            for x, y in ((3, 3), (13, 3), (3, 13), (13, 13)):
                retangulo_arredondado(self, *P(x, y, x + 8, y + 8, 3.5), fill=cor, outline="")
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
            self.create_line(*P(12, 3.5, 12, 7), fill=cor, width=max(2, 2 * k))
            self.create_oval(*P(9.8, 1.5, 14.2, 5.9), fill=cor, outline="")
            retangulo_arredondado(self, *P(4.5, 7, 19.5, 22, 3.5), fill=cor, outline="")
            for x in (9, 15):
                self.create_oval(*P(x - 2.2, 11.3, x + 2.2, 15.7), fill=COR_BRANCO, outline="")
        elif nome == "barras":
            for x0, topo in ((4, 12), (10, 6), (16, 9)):
                self.create_rectangle(*P(x0, topo, x0 + 5, 21), fill=cor, outline="")

    def redimensionar(self):
        self.desenhar()


class BotaoRedondo(tk.Canvas):
    """Botão em formato de pílula, preenchido com cor. Oferece a mesma interface básica de
    ttk.Button (invoke, state, text, image e cget) para o resto do programa não mudar."""
    MARGEM = 3  # espaço para o anel de foco do teclado

    def __init__(self, pai, app, text="", command=None, estilo="neutro", image=None,
                 compacto=False, grande=False, fundo=COR_CARTAO, raio=None):
        super().__init__(pai, bg=fundo, highlightthickness=0, bd=0, takefocus=True)
        self.raio = raio  # None = pílula (metade da altura)
        self.app, self.comando, self.estilo = app, command, estilo
        self.compacto, self.grande = compacto, grande
        self._texto, self._imagem, self._estado = text, image or None, "normal"
        self._sobre = self._apertado = self._foco = False
        self._rw = self._rh = 1
        self.bind("<Configure>", lambda _e: self._desenhar())
        self.bind("<Enter>", lambda _e: self._mudar(_sobre=True))
        self.bind("<Leave>", lambda _e: self._mudar(_sobre=False, _apertado=False))
        self.bind("<ButtonPress-1>", self._apertar)
        self.bind("<ButtonRelease-1>", self._soltar)
        self.bind("<space>", lambda _e: self.invoke())
        for tecla in ("<Return>", "<KP_Enter>"):
            self.bind(tecla, self._enter)
        self.bind("<FocusIn>", lambda _e: self._mudar(_foco=True))
        self.bind("<FocusOut>", lambda _e: self._mudar(_foco=False))
        app.redimensionaveis.append(self)
        self.redimensionar()

    def _fonte(self):
        return self.app.fonte_principal if self.grande else self.app.fonte_negrito

    def redimensionar(self):
        fonte = self._fonte()
        extra_imagem = self._imagem.width() + 8 if self._imagem else 0
        padx = 12 if self.compacto else 22
        pady = 5 if self.compacto else (11 if self.grande else 8)
        self._rw = fonte.measure(self._texto) + extra_imagem + 2 * padx + 2 * self.MARGEM
        self._rh = fonte.metrics("linespace") + 2 * pady + 2 * self.MARGEM
        super().configure(width=self._rw, height=self._rh)
        self._desenhar()

    def configure(self, cnf=None, **opcoes):
        mudou = False
        if "state" in opcoes:
            self._estado, mudou = str(opcoes.pop("state")), True
        if "text" in opcoes:
            self._texto, mudou = opcoes.pop("text"), True
        if "image" in opcoes:
            self._imagem, mudou = opcoes.pop("image") or None, True
        if "command" in opcoes:
            self.comando = opcoes.pop("command")
        if cnf or opcoes:
            super().configure(cnf, **opcoes)
        if mudou:
            self.redimensionar()

    config = configure

    def cget(self, chave):
        if chave == "state":
            return self._estado
        if chave == "text":
            return self._texto
        return super().cget(chave)

    def invoke(self):
        if self._estado == "normal" and self.comando:
            self.comando()

    def _mudar(self, **estado):
        if self._estado == "normal" or not any(estado.values()):
            for nome, valor in estado.items():
                setattr(self, nome, valor)
            self._desenhar()

    def _enter(self, _evento):
        """Enter ativa o botão que está com o foco. Se ele estiver desabilitado, o evento segue
        para a janela (onde o Enter avança a rodada)."""
        if self._estado == "normal":
            self.invoke()
            return "break"

    def _apertar(self, _evento):
        if self._estado == "normal":
            self.focus_set()
            self._mudar(_apertado=True)

    def _soltar(self, evento):
        if self._apertado:
            self._mudar(_apertado=False)
            if 0 <= evento.x <= self.winfo_width() and 0 <= evento.y <= self.winfo_height():
                self.invoke()

    def _desenhar(self):
        self.delete("all")
        largura, altura = max(self.winfo_width(), self._rw), max(self.winfo_height(), self._rh)
        m, ativo = self.MARGEM, self._estado == "normal"
        if ativo:
            normal, sobre, apertado = ESTILOS_BOTAO[self.estilo]
            fundo = apertado if self._apertado else (sobre if self._sobre else normal)
            cor_texto = COR_BRANCO
        else:
            fundo, cor_texto = COR_BOTAO_DESABILITADO
        super().configure(cursor="hand2" if ativo else "arrow")
        if self._foco and ativo:
            retangulo_arredondado(self, 1, 1, largura - 1, altura - 1,
                                  (altura - 2) / 2 if self.raio is None else self.raio + m - 1,
                                  exato=self.raio is not None, fill="", outline=COR_TEXTO, width=2)
        retangulo_arredondado(self, m, m, largura - m, altura - m,
                              (altura - 2 * m) / 2 if self.raio is None else self.raio,
                              exato=self.raio is not None, fill=fundo, outline="")
        fonte = self._fonte()
        largura_texto = fonte.measure(self._texto)
        bloco = largura_texto + (self._imagem.width() + 8 if self._imagem else 0)
        x, y = (largura - bloco) / 2, altura / 2
        self.create_text(x, y, text=self._texto, font=fonte, fill=cor_texto, anchor="w")
        if self._imagem:
            self.create_image(x + largura_texto + 8, y, image=self._imagem, anchor="w")


class BotaoSom(tk.Canvas):
    """Liga e desliga todo o áudio do jogo, ao lado do seletor «Tamanho do texto».

    Segue o desenho dos campos do cabeçalho: moldura arredondada de raio 8, a mesma altura do
    seletor, fonte e contorno iguais. O estado aparece em ícone e palavra (não só em cor):
    alto-falante com ondas e «Som» quando ligado, alto-falante com X e «Mudo» quando desligado.

    Com o mouse, o botão não toma o foco: assim o Enter que avança a rodada não desliga o som
    por engano depois de um clique aqui. Pelo teclado (Tab até ele), Espaço ou Enter alternam."""
    RAIO = 8

    def __init__(self, pai, app, ligado, comando, referencia):
        super().__init__(pai, bg=COR_PAGINA, highlightthickness=0, bd=0, takefocus=True)
        self.app, self.comando, self.referencia = app, comando, referencia
        self.ligado = bool(ligado)
        self._sobre = self._apertado = self._foco = False
        self.compacto = False  # só o ícone, quando a janela é estreita demais para o texto
        self._largura = self._altura = 1
        self.bind("<Configure>", lambda _e: self._desenhar())
        self.bind("<Enter>", lambda _e: self._mudar(_sobre=True))
        self.bind("<Leave>", lambda _e: self._mudar(_sobre=False, _apertado=False))
        self.bind("<ButtonPress-1>", lambda _e: self._mudar(_apertado=True))
        self.bind("<ButtonRelease-1>", self._soltar)
        self.bind("<space>", lambda _e: self.invoke())
        for tecla in ("<Return>", "<KP_Enter>"):
            self.bind(tecla, self._enter)
        self.bind("<FocusIn>", lambda _e: self._mudar(_foco=True))
        self.bind("<FocusOut>", lambda _e: self._mudar(_foco=False))
        app.redimensionaveis.append(self)
        self.redimensionar()

    def redimensionar(self):
        fonte = self.app.fonte_texto
        self._lado = max(16, int(fonte.metrics("linespace") * 0.95))
        self._texto = max(fonte.measure("Som"), fonte.measure("Mudo"))  # largura fixa nos dois estados
        self._altura = max(self.referencia.winfo_reqheight(), fonte.metrics("linespace") + 10)
        self._largura = self.largura_completa() if not self.compacto else 10 + self._lado + 10
        super().configure(width=self._largura, height=self._altura)
        self._desenhar()

    def largura_completa(self):
        """Largura com ícone e palavra (a usada sempre que couber)."""
        return 12 + self._lado + 8 + self._texto + 12

    def definir_compacto(self, compacto):
        """Troca entre ícone + palavra e só o ícone. Devolve True se mudou."""
        if compacto == self.compacto:
            return False
        self.compacto = compacto
        self.redimensionar()
        return True

    def definir(self, ligado):
        self.ligado = bool(ligado)
        self._desenhar()

    def invoke(self):
        if self.comando:
            self.comando()

    def _mudar(self, **estado):
        for nome, valor in estado.items():
            setattr(self, nome, valor)
        self._desenhar()

    def _enter(self, _evento):
        self.invoke()
        return "break"  # o Enter não deve chegar à janela, onde ele avança a rodada

    def _soltar(self, evento):
        if self._apertado:
            self._mudar(_apertado=False)
            if 0 <= evento.x <= self.winfo_width() and 0 <= evento.y <= self.winfo_height():
                self.invoke()

    def _desenhar(self):
        self.delete("all")
        largura, altura = max(self.winfo_width(), self._largura), max(self.winfo_height(), self._altura)
        if self.ligado:
            fundo, contorno, cor = COR_ACENTO_CLARO, COR_ACENTO, COR_ACENTO_TEXTO
        else:
            fundo, contorno, cor = COR_BLOCO, (COR_ACENTO if self._sobre else COR_BORDA), COR_MUDO
        super().configure(cursor="hand2")
        retangulo_arredondado(self, 1, 1, largura - 1, altura - 1, self.RAIO, fill=fundo,
                              outline=contorno, width=1)
        if self._foco:
            retangulo_arredondado(self, 1, 1, largura - 1, altura - 1, self.RAIO, fill="",
                                  outline=COR_TEXTO, width=2)
        lado, x0, y0 = self._lado, (10 if self.compacto else 12), altura / 2 - self._lado / 2
        self._alto_falante(x0, y0, lado, cor)
        if not self.compacto:
            self.create_text(x0 + lado + 8, altura / 2, text="Som" if self.ligado else "Mudo",
                             anchor="w", font=self.app.fonte_texto, fill=cor)

    def _alto_falante(self, x0, y0, s, cor):
        def ponto(fx, fy):
            return (x0 + fx * s, y0 + fy * s)
        espessura = max(2, s / 9)
        self.create_polygon(*ponto(0.04, 0.38), *ponto(0.26, 0.38), *ponto(0.52, 0.16),
                            *ponto(0.52, 0.84), *ponto(0.26, 0.62), *ponto(0.04, 0.62),
                            fill=cor, outline=cor)
        if self.ligado:  # duas ondas saindo do alto-falante
            cx, cy = ponto(0.52, 0.5)
            for raio in (0.24, 0.44):
                self.create_arc(cx - raio * s, cy - raio * s, cx + raio * s, cy + raio * s,
                                start=-50, extent=100, style="arc", outline=cor, width=espessura)
        else:  # X no lugar das ondas
            for (ax, ay), (bx, by) in (((0.64, 0.36), (0.94, 0.64)), ((0.64, 0.64), (0.94, 0.36))):
                self.create_line(*ponto(ax, ay), *ponto(bx, by), fill=SELO_ERRO[1], width=espessura,
                                 capstyle="round")


class CartaoRedondo(tk.Frame):
    """Cartão de cantos arredondados. O conteúdo vai em .interno; o contorno é desenhado por um
    Canvas posto atrás dele, então o tamanho do cartão continua sendo o do conteúdo."""

    def __init__(self, pai, fill=COR_CARTAO, borda=COR_BORDA, raio=18, fundo=COR_PAGINA, exato=False):
        super().__init__(pai, bg=fundo, bd=0, highlightthickness=0)
        self.fill, self.borda, self.raio, self.exato = fill, borda, raio, exato
        recuo = int(raio * 0.3) + 1
        self.interno = tk.Frame(self, bg=fill)
        self.interno.pack(fill="both", expand=True, padx=recuo, pady=recuo)
        self._fundo = tk.Canvas(self, bg=fundo, highlightthickness=0, bd=0)
        self._fundo.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(self._fundo)  # fica atrás do conteúdo (Canvas.lower atuaria nos itens)
        self._fundo.bind("<Configure>", self._desenhar)

    def estilizar(self, fill=None, borda=None):
        self.fill = fill or self.fill
        self.borda = borda or self.borda
        self.interno.configure(bg=self.fill)
        self._desenhar()

    def _desenhar(self, _evento=None):
        c = self._fundo
        c.delete("all")
        largura, altura = c.winfo_width(), c.winfo_height()
        if largura > 4 and altura > 4:
            retangulo_arredondado(c, 1, 1, largura - 1, altura - 1, self.raio, exato=self.exato,
                                  fill=self.fill, outline=self.borda)


class RotuloRedondo(tk.Canvas):
    """Texto sobre uma faixa de cantos arredondados (selos, avisos, resultado). Com fill=None
    desenha só o texto. Aceita configure(text, tipo, fill, fg, wraplength...) e cget("text")."""

    def __init__(self, pai, app, text="", tipo=None, fill=None, fg=COR_TEXTO, font=None, padx=12,
                 pady=8, wraplength=0, raio=18, fundo=COR_CARTAO):
        super().__init__(pai, bg=fundo, highlightthickness=0, bd=0)
        self.app, self._texto, self.fill, self.fg = app, text, fill, fg
        if tipo:
            self.fill, self.fg = TIPOS_ROTULO[tipo]
        self.fonte, self.padx, self.pady = font or app.fonte_texto, padx, pady
        self.quebra, self.raio = wraplength, raio
        self._rw = self._rh = 1
        self.bind("<Configure>", lambda _e: self._desenhar())
        app.redimensionaveis.append(self)
        self.redimensionar()

    def redimensionar(self):
        if self._texto:
            item = self.create_text(0, 0, text=self._texto, font=self.fonte, anchor="nw",
                                    width=self.quebra or 0)
            x0, y0, x1, y1 = self.bbox(item)
            self.delete(item)
            self._rw, self._rh = int(x1 - x0) + 2 * self.padx, int(y1 - y0) + 2 * self.pady
        else:
            self._rw = self._rh = 1
        super().configure(width=self._rw, height=self._rh)
        self._desenhar()

    def configure(self, cnf=None, **opcoes):
        tipo = opcoes.pop("tipo", None)
        if tipo:
            opcoes["fill"], opcoes["fg"] = TIPOS_ROTULO[tipo]
        for chave, atributo in (("text", "_texto"), ("fill", "fill"), ("fg", "fg"), ("font", "fonte"),
                                ("padx", "padx"), ("pady", "pady"), ("wraplength", "quebra")):
            if chave in opcoes:
                setattr(self, atributo, opcoes.pop(chave))
        opcoes.pop("justify", None)
        if cnf or opcoes:
            super().configure(cnf, **opcoes)
        self.redimensionar()

    config = configure

    def cget(self, chave):
        return self._texto if chave == "text" else super().cget(chave)

    def _desenhar(self):
        self.delete("all")
        if not self._texto:
            return
        largura, altura = max(self.winfo_width(), self._rw), max(self.winfo_height(), self._rh)
        if self.fill:
            retangulo_arredondado(self, 1, 1, largura - 1, altura - 1,
                                  min((altura - 2) / 2, self.raio), fill=self.fill, outline=self.fill)
        self.create_text(self.padx, altura / 2, text=self._texto, font=self.fonte, fill=self.fg,
                         anchor="w", width=self.quebra or 0)


class CartaoRobo(tk.Canvas):
    """Opção de robô: um cartão arredondado e clicável que se comporta como um botão de rádio
    (state, invoke e cget("state") funcionam como em ttk.Radiobutton)."""
    PONTO = 22

    def __init__(self, pai, app, nome, cor, variavel, comando):
        super().__init__(pai, bg=COR_CARTAO, highlightthickness=0, bd=0, takefocus=True)
        self.app, self.nome, self.cor, self.variavel, self.comando = app, nome, cor, variavel, comando
        self._estado, self._foco = "normal", False
        self._rw = self._rh = 1
        self.bind("<Configure>", lambda _e: self._pintar())
        self.bind("<Button-1>", self._clicar)
        self.bind("<space>", self._clicar)
        for tecla in ("<Return>", "<KP_Enter>"):
            self.bind(tecla, self._enter)
        self.bind("<FocusIn>", lambda _e: self._foco_para(True))
        self.bind("<FocusOut>", lambda _e: self._foco_para(False))
        variavel.trace_add("write", lambda *_: self._pintar())
        app.redimensionaveis.append(self)
        self.redimensionar()

    def _foco_para(self, valor):
        self._foco = valor
        self._pintar()

    def redimensionar(self):
        negrito, selo = self.app.fonte_negrito, self.app.fonte_selo
        largura_nome = self.PONTO + 8 + negrito.measure(self.nome)
        largura_situacao = max(selo.measure(t) for t in ("Selecionado", "Seu robô", "Escolher", "Adversário"))
        self._linha1 = max(self.PONTO, negrito.metrics("linespace"))
        self._rw = max(largura_nome, largura_situacao) + 2 * 17
        self._rh = 3 + 11 + self._linha1 + 4 + selo.metrics("linespace") + 11 + 3
        super().configure(width=self._rw, height=self._rh)
        self._pintar()

    def _clicar(self, _evento=None):
        self.focus_set()
        self.invoke()

    def _enter(self, _evento):
        if self._estado == "normal":
            self.invoke()
            return "break"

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
        self.delete("all")
        escolhido, ativo = self.variavel.get() == self.nome, self._estado == "normal"
        largura, altura = max(self.winfo_width(), self._rw), max(self.winfo_height(), self._rh)
        super().configure(cursor="hand2" if ativo else "arrow")
        if self._foco:
            retangulo_arredondado(self, 1, 1, largura - 1, altura - 1, 20, fill="", outline=COR_TEXTO, width=2)
        retangulo_arredondado(self, 3, 3, largura - 3, altura - 3, 18,
                              fill=COR_ACENTO_CLARO if escolhido else COR_CARTAO,
                              outline=COR_ACENTO if escolhido else COR_BORDA, width=2 if escolhido else 1)
        y1 = 3 + 11 + self._linha1 / 2
        cx = 3 + 17 + self.PONTO / 2
        desenhar_robo(self, cx, y1, self.PONTO * 1.15, self.cor, fundo=COR_ACENTO_CLARO if escolhido else COR_CARTAO)
        self.create_text(cx + self.PONTO / 2 + 8, y1, text=self.nome, anchor="w", font=self.app.fonte_negrito,
                         fill=COR_TEXTO if (ativo or escolhido) else COR_MUDO)
        texto, cor_texto = {
            (True, True): ("Selecionado", COR_ACENTO_TEXTO),
            (True, False): ("Seu robô", COR_ACENTO_TEXTO),
            (False, True): ("Escolher", COR_MUDO),
            (False, False): ("Adversário", COR_MUDO),
        }[(escolhido, ativo)]
        y2 = 3 + 11 + self._linha1 + 4 + self.app.fonte_selo.metrics("linespace") / 2
        self.create_text(3 + 17, y2, text=texto, anchor="w", font=self.app.fonte_selo, fill=cor_texto)


