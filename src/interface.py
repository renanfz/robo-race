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
import queue
import threading
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, ttk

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
from widgets import (AreaRolavel, BotaoRedondo, CampoArredondado, CartaoRedondo, Icone,
                     CheckboxRedondo, RotuloRedondo, ValorPercentual, desenhar_robo,
                     retangulo_arredondado)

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
    "Turbo": "Avança 3 posições",
    "Escudo": "Protege contra obstáculos",
    "Foguete": "Avança 5 posições",
    "Rebobinar": "Recurso especial",
    "Pulso": "Bloqueia um inimigo na próxima rodada",
}
NOMES_VISUAIS_ROBOS = {"Azul": "Garpet", "Vermelho": "Strange", "Verde": "Donks"}
TEMAS_PISTA = {
    "transformers": ("Transformers", "transformers_track.png"),
    "mortal_kombat": ("Mortal Kombat", "mortal_kombat_track.png"),
    "vice_city": ("Vice City", "vice_city_track.png"),
}


def _restaurar_temas(dados, vitorias):
    salvos = dados.get("temas_desbloqueados", [])
    desbloqueados = ({t for t in salvos if isinstance(t, str) and t in TEMAS_PISTA}
                      if isinstance(salvos, list) else set()) | {"transformers"}
    if vitorias >= 25:
        desbloqueados.add("mortal_kombat")
    equipado = dados.get("tema_equipado", "transformers")
    return desbloqueados, (equipado if isinstance(equipado, str) and equipado in desbloqueados
                            else "transformers")
ARQUIVOS_PERSONAGENS_SELECAO = {
    "Azul": "garpet.png",
    "Vermelho": "strange.png",
    "Verde": "donks.png",
}
ARQUIVOS_CARROS_PISTA = {
    "Azul": "optimus_carro.png",
    "Vermelho": "megatron_carro.png",
    "Verde": "bumblebee_carro.png",
}
COSMETICOS = {
    "padrao": {"nome": "Moldura Padrão", "raridade": "Comum", "preco": 0, "cor": "#FF4F9A",
               "descricao": "A aparência clássica do seu card."},
    "trom": {"nome": "Moldura Trom", "raridade": "Épica", "preco": 400, "cor": "#FF344A",
             "descricao": "Uma moldura luminosa para o seu card.", "arquivo": "moldura_trom.png"},
    "campeao": {"nome": "Moldura Campeão", "raridade": "Lendária", "preco": 700, "cor": "#FFC342",
                "descricao": "Uma moldura exclusiva para destacar seu perfil nas corridas.",
                "arquivo": "moldura_campeao.png"},
    "vice_city": {"nome": "Moldura Vice City", "raridade": "Lendária", "preco": 600, "cor": "#FF4FBD",
                  "descricao": "O brilho de Vice City no seu card.", "arquivo": "moldura_vice_city.png"},
    "autobots": {"nome": "Moldura AutoBots", "raridade": "Épica", "preco": 400, "cor": "#FF4646",
                 "descricao": "Uma moldura para os AutoBots.", "arquivo": "moldura_autobots.png"},
    "glacial": {"nome": "Moldura Glacial", "raridade": "Épica", "preco": 400, "cor": "#49BFFF",
                "descricao": "Um visual glacial para o seu card.", "arquivo": "moldura_glacial.png"},
    "neon": {"nome": "Moldura Neon", "raridade": "Rara", "preco": 300, "cor": "#00C8FF",
             "descricao": "Um brilho neon para o seu card."},
    "eletrica": {"nome": "Moldura Elétrica", "raridade": "Épica", "preco": 350, "cor": "#BD55FF",
                 "descricao": "Energia elétrica em cada corrida."},
    "chama": {"nome": "Moldura Chama", "raridade": "Épica", "preco": 400, "cor": "#FF5639",
              "descricao": "Um contorno ardente para o seu card."},
}

ARQUIVOS_ICONES_BENEFICIOS = {
    "Turbo": "nitro.png",
    "Escudo": "shield.png",
    "Foguete": "rocket.png",
    "Rebobinar": "time.png",
    "Pulso": "pulse.png",
}
COR_FUNDO_CARTAO_LOJA = "#1E293B"
COR_ROSA_LOJA = "#FF4F9A"
COR_ROSA_CONFIG = "#FF4F9A"
COR_PAINEL_CONFIG = "#111C2D"
ESCALA_CONFIGURACOES = 0.8
MODOS_EXIBICAO = ("Janela maximizada", "Tela cheia", "Modo janela")
ARQUIVOS_ICONES_CONFIGURACOES = {
    "Áudio": "audio.png",
    "Vídeo": "monitor.png",
    "Jogo": "control.png",
    "Restaurar padrões": "retry.png",
}


def _percentual_config(valor, padrao):
    try:
        percentual = int(round(float(valor)))
    except (TypeError, ValueError):
        return padrao
    return min(100, max(0, percentual))


def _px_configuracoes(valor):
    return max(1, round(valor * ESCALA_CONFIGURACOES))


class SliderArredondado(tk.Canvas):
    """Slider compacto com trilho e indicador circulares, ligado à variável Tk existente."""

    def __init__(self, pai, variable, command, background, trough, fill, length=260,
                 escala_visual=1.0):
        self._escala_visual = escala_visual
        super().__init__(pai, height=max(1, round(40 * escala_visual)), bg=background, bd=0, highlightthickness=0,
                         takefocus=True, cursor="hand2")
        self.variable = variable
        self.command = command
        self.trough = trough
        self.fill = fill
        self.length = length
        self.bind("<Configure>", self._desenhar)
        self.bind("<Button-1>", self._ao_clicar)
        self.bind("<B1-Motion>", self._ao_arrastar)
        self.bind("<Left>", lambda _evento: self._ajustar(-1))
        self.bind("<Right>", lambda _evento: self._ajustar(1))
        self._trace = self.variable.trace_add("write", self._variavel_alterada)
        self.bind("<Destroy>", self._ao_destruir, add="+")
        self.after_idle(self._desenhar)

    def _valor(self):
        try:
            return max(0.0, min(100.0, float(self.variable.get())))
        except (tk.TclError, TypeError, ValueError):
            return 0.0

    def _desenhar(self, _evento=None):
        if not self.winfo_exists():
            return
        largura = max(1, self.winfo_width())
        altura = max(1, self.winfo_height())
        raio = max(2, round(15 * self._escala_visual))
        x0, x1 = raio, max(raio + 1, largura - raio)
        centro_y = altura / 2
        centro_x = x0 + (x1 - x0) * self._valor() / 100
        self.delete("all")
        espessura = max(2, round(7 * self._escala_visual))
        retangulo_arredondado(self, x0, centro_y - espessura, x1, centro_y + espessura, espessura,
                              fill=self.trough, outline="")
        if centro_x > x0:
            retangulo_arredondado(self, x0, centro_y - espessura, centro_x, centro_y + espessura, espessura,
                                  fill=self.fill, outline="")
        self.create_oval(centro_x - raio, centro_y - raio, centro_x + raio, centro_y + raio,
                         fill="#FFFFFF", outline=self.fill, width=2)

    def _definir_por_x(self, x):
        largura = max(1, self.winfo_width())
        recuo = max(2, round(15 * self._escala_visual))
        x0, x1 = recuo, max(recuo + 1, largura - recuo)
        valor = max(0.0, min(100.0, (x - x0) * 100 / (x1 - x0)))
        if abs(self._valor() - valor) < 0.05:
            return
        self.variable.set(valor)
        self.command(str(valor))

    def _ao_clicar(self, evento):
        self.focus_set()
        self._definir_por_x(evento.x)

    def _ao_arrastar(self, evento):
        self._definir_por_x(evento.x)

    def _ajustar(self, delta):
        valor = max(0.0, min(100.0, self._valor() + delta))
        if valor != self._valor():
            self.variable.set(valor)
            self.command(str(valor))
        return "break"

    def _variavel_alterada(self, *_args):
        self._desenhar()

    def _ao_destruir(self, evento):
        if evento.widget is self and self._trace:
            try:
                self.variable.trace_remove("write", self._trace)
            except tk.TclError:
                pass
            self._trace = None


class RoboRaceApp:
    def __init__(self, raiz, persistir=False, iniciar_maximizada=False, mostrar_inicio=False):
        self.raiz = raiz
        self.partida = None
        self.dialogo = None
        self.botoes_beneficio, self.status_beneficio = {}, {}
        self.canvas_loja = None
        self.conteudo_loja = None
        self.barra_loja = None
        self.cartoes_beneficio = {}
        self._after_altura_cartoes_loja = None
        self._ultima_posicao_card_pulso = None
        self._animacao_pulso = None
        self.janela_loja = None
        self._foco_antes_loja = None
        self._partida_recompensada = None
        self._recompensa_da_partida = None
        self._imagens_beneficio = {}
        self._imagens_configuracoes = {}
        self._ajuda = None
        self.nome_personalizado = ""
        self._nomes_personalizados = {}
        self._nome_confirmado_selecao = False
        self._tela_selecao_ativa = False
        self._inicio_habilitado = mostrar_inicio
        self._video_menu_path = None
        self._video_menu_thread = None
        self._video_menu_stop = None
        self._video_menu_frames = queue.Queue(maxsize=1)
        self._video_menu_size = (1, 1)
        self._video_menu_fps = 30.0
        self._video_menu_error = None
        self._after_video_menu = None
        self._after_restart_video_menu = None
        self._after_salvar_config = None
        self._video_menu_photo = None
        self._video_menu_photo_size = None
        self._video_menu_frame_estatico = None
        self._item_fundo_inicio = None
        self._popups_navegacao = {}
        self._corpos_popups_navegacao = {}
        self._popup_resultado = None
        self._resultado_partida_exibida = None
        self._after_sons_resultado = set()
        self._popup_zerar_estatisticas = None
        self._after_regiao_popup_configuracoes = None
        self._erro_regiao_popup_configuracoes = None
        self._dimensoes_regiao_popup_configuracoes = None
        self._after_regiao_popup = {}
        self._erro_regiao_popup = {}
        self._dimensoes_regiao_popup = {}
        self.moedas_vitoria = 0  # separado dos créditos temporários das partidas
        self.var_moedas_vitoria = tk.StringVar(master=raiz, value="0")
        self.redimensionaveis = []
        self._rotulos_com_quebra = []
        self._quebras = {}
        self._altura_pista = None
        self._imagem_pista_original = None
        self._imagem_pista_tk = None
        self._tamanho_imagem_pista = None
        self._carros_originais = {}
        self._carros_tk = {}
        self._larguras_carros = {}
        self._modo = None
        self._anim = None          # posições (decimais) mostradas durante a animação da pista
        self._id_anim = None
        self._geo = {}             # nome -> (y_faixa, x_chegada, x_largada, raio) da pista desenhada
        self._id_aviso = None
        # Persistência (só quando pedida: o main.py liga; os testes não mexem no disco)
        self._persistir = persistir
        dados = persistencia.carregar() if persistir else {}
        self._dados_config = dict(dados)
        adquiridos = dados.get("cosmeticos_adquiridos", [])
        self.cosmeticos_adquiridos = ({c for c in adquiridos if isinstance(c, str) and c in COSMETICOS}
                                      if isinstance(adquiridos, list) else set()) | {"padrao"}
        equipado = dados.get("cosmetico_equipado", "padrao")
        self.cosmetico_equipado = equipado if isinstance(equipado, str) and equipado in self.cosmeticos_adquiridos else "padrao"
        self._cosmetico_selecionado = "padrao"
        try:
            saldo_vitorias = max(0, int(dados.get("moedas_vitoria", 0)))
        except (AttributeError, TypeError, ValueError):
            saldo_vitorias = 0
        self.moedas_vitoria = saldo_vitorias
        self.var_moedas_vitoria.set(str(saldo_vitorias))
        self.estatisticas = EstatisticasGerais()
        self.estatisticas.de_dict(dados.get("estatisticas"))
        self.temas_desbloqueados, self.tema_equipado = _restaurar_temas(dados, self.estatisticas.vitorias)
        tamanho = dados.get("tamanho_texto")
        self._tamanho_texto_inicial = (tamanho if tamanho in TAMANHOS_DE_TEXTO else TAMANHO_INICIAL)
        audio = dados.get("audio_ativo")
        self.audio_ativo = audio if isinstance(audio, bool) else True
        self.volume_musica = _percentual_config(dados.get("volume_musica"),
                                                round(sons.VOLUME_MUSICA * 100))
        self.volume_efeitos = _percentual_config(dados.get("volume_efeitos"),
                                                 round(sons.VOLUME_EFEITOS * 100))
        self._modo_exibicao_padrao = ("Janela maximizada" if iniciar_maximizada else "Modo janela")
        modo_salvo = dados.get("modo_exibicao")
        self.modo_exibicao = modo_salvo if modo_salvo in MODOS_EXIBICAO else self._modo_exibicao_padrao
        animacoes = dados.get("animacoes_menu")
        self.animacoes_menu = animacoes if isinstance(animacoes, bool) else True
        confirmar_saida = dados.get("confirmar_saida_partida")
        self.confirmar_saida_partida = confirmar_saida if isinstance(confirmar_saida, bool) else True
        sons.definir_volume_musica(self.volume_musica / 100)
        sons.definir_volume_efeitos(self.volume_efeitos / 100)
        sons.definir_ativo(self.audio_ativo)
        raiz.title("SpeedPulse — corrida e desafios de programação")
        if self.modo_exibicao in ("Janela maximizada", "Tela cheia"):
            raiz.geometry(f"{raiz.winfo_screenwidth()}x{raiz.winfo_screenheight()}+0+0")
        else:
            raiz.geometry(f"1100x{min(900, raiz.winfo_screenheight() - 80)}")
        raiz.minsize(480, 360)
        raiz.configure(bg=COR_PAGINA)
        self._preparar_fontes()
        self._montar()
        sem_bordas(raiz)
        self._aplicar_modo_exibicao()
        self.aplicar_tamanho(tamanho if tamanho in TAMANHOS_DE_TEXTO else TAMANHO_INICIAL)
        raiz.bind("<Return>", self.avancar)
        raiz.bind("<KP_Enter>", self.avancar)
        self._ligar_atalhos()
        if persistir:
            raiz.protocol("WM_DELETE_WINDOW", self.fechar_app)
        self.atualizar()
        if mostrar_inicio:
            self._exibir_tela_inicio()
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
        self.fonte_titulo_selecao = tkfont.Font(
            family=familia, size=max(14, self.fonte_titulo.cget("size") - 6), weight="bold")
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
        estilo.configure("Selecao.TFrame", background="#0B1220")
        estilo.configure("TLabel", background=COR_CARTAO, foreground=COR_TEXTO)
        estilo.configure("Pagina.TLabel", background=COR_PAGINA, foreground=COR_MUDO)
        estilo.configure("Campo.TLabel", foreground=COR_MUDO)
        estilo.configure("Negrito.TLabel", font=self.fonte_negrito)
        estilo.configure("SelecaoTitulo.TLabel", background="#0B1220", foreground="#FFFFFF",
                         font=self.fonte_titulo_selecao)
        estilo.configure("SelecaoTexto.TLabel", background="#0B1220", foreground="#CBD5E1")
        estilo.configure("SelecaoNegrito.TLabel", background="#0B1220", foreground="#FFFFFF",
                         font=self.fonte_negrito)
        estilo.configure("CartaoTitulo.TLabel", font=self.fonte_cartao, foreground=COR_TEXTO)
        # Os cartões da loja usam COR_BLOCO; estilos globais de TLabel pintavam pequenos
        # retângulos COR_CARTAO atrás de cada linha de texto.
        estilo.configure("LojaTitulo.TLabel", background=COR_FUNDO_CARTAO_LOJA, foreground=COR_BRANCO,
                         font=self.fonte_cartao)
        estilo.configure("LojaNegrito.TLabel", background=COR_FUNDO_CARTAO_LOJA, foreground=COR_BRANCO,
                         font=self.fonte_negrito)
        estilo.configure("LojaCampo.TLabel", background=COR_FUNDO_CARTAO_LOJA, foreground=COR_MUDO)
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
        estilo.configure("Selecao.TEntry", background="#1E293B", fieldbackground="#1E293B",
                         foreground="#FFFFFF", borderwidth=0, bordercolor="#1E293B",
                         lightcolor="#1E293B", darkcolor="#1E293B", relief="flat", padding=(4, 4))
        estilo.map("Selecao.TEntry", fieldbackground=[("disabled", "#334155")],
                   foreground=[("disabled", "#CBD5E1")])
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
        estilo.configure("Settings.TFrame", background="#0B1220")
        estilo.configure("Settings.TLabel", background=COR_PAINEL_CONFIG, foreground="#FFFFFF",
                         font=("Roboto", _px_configuracoes(12)))
        estilo.configure("SettingsSecondary.TLabel", background=COR_PAINEL_CONFIG, foreground="#CBD5E1",
                         font=("Roboto", _px_configuracoes(11)))
        estilo.configure("SettingsCard.TLabel", background=COR_PAINEL_CONFIG, foreground="#FFFFFF",
                         font=("Roboto", _px_configuracoes(18)))
        estilo.configure("SettingsCardTitle.TLabel", background=COR_PAINEL_CONFIG, foreground="#FFFFFF",
                         font=("Roboto", _px_configuracoes(22), "bold"))
        estilo.configure("SettingsGear.TLabel", background="#0B1220", foreground=COR_ROSA_CONFIG,
                         font=("Segoe UI Symbol", _px_configuracoes(36)))
        estilo.configure("Settings.TCheckbutton", background=COR_PAINEL_CONFIG, foreground="#CBD5E1",
                         font=("Roboto", _px_configuracoes(18)),
                         padding=(_px_configuracoes(4), _px_configuracoes(8)))
        estilo.map("Settings.TCheckbutton", background=[("active", COR_PAINEL_CONFIG)],
                   foreground=[("disabled", "#64748B"), ("active", "#FFFFFF")],
                   indicatorcolor=[("selected", COR_ROSA_CONFIG), ("active", "#FF78B4"),
                                   ("!selected", "#334155")])
        estilo.configure("Settings.TRadiobutton", background=COR_PAINEL_CONFIG, foreground="#CBD5E1",
                         font=("Roboto", _px_configuracoes(17)),
                         padding=(_px_configuracoes(4), _px_configuracoes(12)))
        estilo.map("Settings.TRadiobutton", background=[("active", "#1E293B")],
                   foreground=[("active", "#FFFFFF")],
                   indicatorcolor=[("selected", COR_ROSA_CONFIG), ("active", "#FF78B4"),
                                   ("!selected", "#334155")])
        estilo.configure("Settings.Horizontal.TScale", background=COR_PAINEL_CONFIG,
                         troughcolor="#334155", sliderlength=20, sliderthickness=16)
        estilo.map("Settings.Horizontal.TScale", background=[("active", COR_ROSA_CONFIG)])

    def aplicar_tamanho(self, nome):
        """Desafio 05: muda a fonte de todo o programa (pista, painéis, relatórios, controles)."""
        tamanho = TAMANHOS_DE_TEXTO[nome]
        for fonte in self._fontes_do_sistema:
            fonte.configure(size=tamanho)
        self.fonte_negrito.configure(size=tamanho)
        if hasattr(self, "fonte_configuracoes"):
            self.fonte_configuracoes.configure(
                size=max(1, round((tamanho + 6) * ESCALA_CONFIGURACOES)))
        self.fonte_cartao.configure(size=tamanho + 2)
        self.fonte_principal.configure(size=tamanho + 2)
        self.fonte_titulo.configure(size=tamanho + 10)
        self.fonte_titulo_selecao.configure(size=max(14, tamanho + 4))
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
        if hasattr(self, "var_tamanho_config"):
            self.var_tamanho_config.set(nome if nome in ("Pequeno", "Médio", "Grande") else "Grande")
        for campo in (getattr(self, "entrada_nome_selecao", None),
                      getattr(self, "entrada_semente_selecao", None),
                      getattr(self, "combo_tamanho_popup", None)):
            if campo is not None:
                campo.atualizar_medidas()
        self.raiz.after_idle(self._reajustar)

    def _reajustar(self):
        self.area.ajustar()
        for nome in getattr(self, "cartoes_resumo", {}):
            self._desenhar_resumo_robo(nome)
        self.desenhar_pista()
        self._desenhar_barra_estatisticas()

    # ----- blocos reutilizados -----
    def _cartao(self, pai, titulo, icone=None):
        """Cartão branco de cantos arredondados com título. Devolve (cartão, área interna, cabeçalho)."""
        externo = CartaoRedondo(pai, fundo=COR_PAGINA)
        cabecalho = ttk.Frame(externo.interno, padding=(10, 8, 10, 0))
        cabecalho.pack(fill="x")
        cabecalho.columnconfigure(2, weight=1)
        if icone:
            Icone(cabecalho, icone, COR_ACENTO, self).grid(row=0, column=0, padx=(0, 8))
        ttk.Label(cabecalho, text=titulo, style="CartaoTitulo.TLabel").grid(row=0, column=1, sticky="w")
        interno = ttk.Frame(externo.interno, padding=(10, 6, 10, 10))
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
        if self._ajustar_texto_botao_principal(largura_base):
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

    def _ajustar_texto_botao_principal(self, largura_base):
        botao = getattr(self, "botao_principal", None)
        if botao is None:
            return False
        estreito = largura_base < 360
        p = self.partida
        if p is not None and p.finalizada:
            texto = "Encerrada" if estreito else "Corrida encerrada"
        elif estreito:
            texto = "Avançar" if p is not None else "Iniciar"
        else:
            texto = "Iniciar corrida (Enter)" if p is None else "Avançar rodada (Enter)"
        if botao.cget("text") == texto:
            return False
        botao.configure(text=texto)
        return True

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
        self.area.permitir_rolagem_horizontal = False
        self.area.grid(row=0, column=0, sticky="nsew")
        c = self.area.conteudo
        # Estado de seleção compartilhado com a partida; os campos visíveis existem
        # somente na tela Selecionar Personagem.
        self.var_robo = tk.StringVar(master=self.raiz, value="")
        self.var_nome_robo = tk.StringVar(master=self.raiz, value="")
        self.var_semente = tk.StringVar(master=self.raiz, value="")
        self.cabecalho = ttk.Frame(c, style="Pagina.TFrame", padding=(12, 8, 12, 8))
        self.bloco_topo = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_topo.columnconfigure(0, weight=1)
        self.bloco_acoes = ttk.Frame(c, style="Pagina.TFrame")
        self.bloco_acoes.columnconfigure(0, weight=1)
        self._popup_estatisticas, corpo_estatisticas = self._criar_popup_navegacao(
            "estatisticas", "Estatísticas", 900, 650)
        largura_base = min(980, max(560, int(self.raiz.winfo_screenwidth() * .64)))
        altura_base = min(800, max(440, int(self.raiz.winfo_screenheight() * .79)))
        largura_config = _px_configuracoes(largura_base)
        altura_config = _px_configuracoes(altura_base)
        self._largura_popup_configuracoes = largura_config
        self._popup_configuracoes, corpo_configuracoes = self._criar_popup_navegacao(
            "configuracoes", "Configurações", largura_config, altura_config)
        self._personalizar_cabecalho_configuracoes(corpo_configuracoes)
        self.area_configuracoes = ttk.Frame(corpo_configuracoes, style="Pagina.TFrame")
        self.area_configuracoes.pack(fill="both", expand=True)
        self.bloco_abas = ttk.Frame(corpo_estatisticas, style="Pagina.TFrame")
        self.bloco_abas.grid(row=0, column=0, sticky="nsew")
        corpo_estatisticas.columnconfigure(0, weight=1)
        corpo_estatisticas.rowconfigure(0, weight=1)
        self._montar_cabecalho(self.cabecalho)
        self._montar_configuracoes_popup()
        self._montar_resumo_robos(self.bloco_topo)
        self._montar_pista(self.bloco_topo)
        self._montar_painel(self.bloco_acoes)
        self._montar_desafio(self.bloco_acoes)
        self._montar_beneficios(self.bloco_acoes)
        self._montar_tela_selecao(c)
        self._montar_tela_inicio()
        self._montar_abas(self.bloco_abas)
        self._modo = "duas"
        self._dispor("duas")

    def _dispor(self, modo):
        """Duas colunas em janelas largas (pista e abas à esquerda, ações à direita);
        uma só coluna, na ordem do jogo, em janelas estreitas."""
        c = self.area.conteudo
        if getattr(self, "_tela_selecao_ativa", False) and hasattr(self, "tela_selecao"):
            c.columnconfigure(0, weight=1, uniform="")
            c.columnconfigure(1, weight=0, uniform="", minsize=0)
            c.rowconfigure(0, weight=1)
            for linha in range(1, 4):
                c.rowconfigure(linha, weight=0)
            for bloco in (self.cabecalho, self.bloco_topo, self.bloco_acoes):
                bloco.grid_remove()
            self.tela_selecao.grid(row=0, column=0, columnspan=2,
                                   sticky="nsew", padx=0, pady=12)
            return
        for bloco in (self.cabecalho, self.bloco_topo, self.bloco_acoes):
            bloco.grid_forget()
        for coluna in (0, 1):
            c.columnconfigure(coluna, weight=0, uniform="", minsize=0)
        for linha in range(4):
            c.rowconfigure(linha, weight=0)
        if hasattr(self, "tela_selecao"):
            self.tela_selecao.grid_remove()
        if modo == "duas":
            self.ajustes.grid(row=0, column=3, rowspan=2, columnspan=1, sticky="e", pady=0)
        else:  # em janelas estreitas o seletor desce para uma segunda linha
            self.ajustes.grid(row=2, column=0, rowspan=1, columnspan=4, sticky="w", pady=(10, 0))
        if hasattr(self, "cards_resumo"):
            for coluna in range(3):
                self.resumo_robos.columnconfigure(coluna, weight=0, uniform="")
            for i, cartao in enumerate(self.cards_resumo):
                cartao.grid(row=0, column=i, sticky="new", padx=5, pady=(11, 0))
                self.resumo_robos.columnconfigure(i, weight=1, uniform="resumo")
            self.resumo_robos.rowconfigure(0, weight=0)
        if modo == "duas":
            c.columnconfigure(0, weight=3, uniform="pagina")
            c.columnconfigure(1, weight=2, uniform="pagina")
            self.cabecalho.grid(row=0, column=0, columnspan=2, sticky="ew")
            self.bloco_topo.grid(row=1, column=0, sticky="nsew", padx=(12, 6))
            self.bloco_acoes.grid(row=1, column=1, rowspan=2, sticky="nsew", padx=(6, 12), pady=0)
        else:
            c.columnconfigure(0, weight=1)
            self.cabecalho.grid(row=0, column=0, sticky="ew")
            self.bloco_topo.grid(row=1, column=0, sticky="nsew", padx=8)
            self.bloco_acoes.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))
        if hasattr(self, "blocos_painel"):
            self._dispor_painel_corrida(modo)
        if getattr(self, "_tela_selecao_ativa", False):
            self.tela_selecao.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=0, pady=12)

    def _montar_popup_resultado(self):
        """Cria a janela de resultado, reutilizada nas próximas corridas."""
        janela = self._popup_resultado = tk.Toplevel(self.raiz)
        janela.withdraw()
        janela.overrideredirect(True)
        janela.configure(bg="#0B1220")
        janela.transient(self.raiz)
        largura = min(janela.winfo_screenwidth(), round(min(920, max(680, janela.winfo_screenwidth() * .68)) * .7))
        altura = min(janela.winfo_screenheight(), round(min(760, max(570, janela.winfo_screenheight() * .86)) * .7))
        self._tamanho_base_popup_resultado = (largura, altura)
        janela.geometry(f"{largura}x{altura}")
        sem_bordas(janela)
        janela.bind("<Configure>",
                    lambda evento, w=janela: self._programar_regiao_popup(evento, "resultado", w),
                    add="+")
        janela.bind("<Configure>", self._ajustar_quebra_popup_resultado, add="+")
        janela.bind("<Escape>", lambda _evento: self._resultado_menu_inicial())
        janela.protocol("WM_DELETE_WINDOW", self._resultado_menu_inicial)

        moldura = CartaoRedondo(janela, fill="#0B1220", borda="#5429A8", raio=24,
                                fundo="#0B1220", exato=True)
        moldura.pack(fill="both", expand=True, padx=2, pady=2)
        painel = moldura.interno
        painel.configure(padx=22, pady=15)

        # Reserva a área do emblema superior; os arquivos de ícones serão integrados depois.
        reserva_emblema = tk.Frame(painel, bg="#0B1220", height=62)
        reserva_emblema.pack(fill="x")
        reserva_emblema.pack_propagate(False)

        familia = self.fonte_principal.cget("family")
        self._fonte_titulo_resultado = tkfont.Font(
            root=self.raiz, family=familia, size=29, weight="bold")
        self._fonte_mensagem_resultado = tkfont.Font(
            root=self.raiz, family=familia, size=14)
        self._fonte_valor_resultado = tkfont.Font(
            root=self.raiz, family=familia, size=20, weight="bold")

        self._titulo_resultado = tk.Label(
            painel, text="", bg="#0B1220", fg="#FFD54F",
            font=self._fonte_titulo_resultado, anchor="center")
        self._titulo_resultado.pack(fill="x", pady=(0, 6))
        self._mensagem_resultado = tk.Label(
            painel, text="", bg="#0B1220", fg="#E2E8F0",
            font=self._fonte_mensagem_resultado, anchor="center", justify="center",
            wraplength=max(1, largura - 84))
        self._mensagem_resultado.pack(fill="x", pady=(0, 18))

        linha_paineis = tk.Frame(painel, bg="#0B1220")
        linha_paineis.pack(fill="x", pady=(0, 18))
        for coluna in (0, 1):
            linha_paineis.columnconfigure(coluna, weight=1, uniform="resultado")
        self._cartao_colocacao_resultado = CartaoRedondo(
            linha_paineis, fill="#111C2D", borda="#FFD54F", raio=17,
            fundo="#0B1220", exato=True)
        self._cartao_colocacao_resultado.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._cartao_recompensa_resultado = CartaoRedondo(
            linha_paineis, fill="#111C2D", borda="#7C3AED", raio=17,
            fundo="#0B1220", exato=True)
        self._cartao_recompensa_resultado.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        from PIL import Image, ImageTk
        filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        self._icones_resultado = {}
        for nome in ("trofeu", "moedas"):
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "assets", "resultado", f"{nome}.png")
            with Image.open(caminho) as arquivo:
                imagem = arquivo.convert("RGBA")
                imagem.thumbnail((27, 27), filtro)
                self._icones_resultado[nome] = ImageTk.PhotoImage(imagem, master=self.raiz)
        for cartao, rotulo, campo, icone in (
                (self._cartao_colocacao_resultado, "CLASSIFICAÇÃO", "_valor_colocacao_resultado", "trofeu"),
                (self._cartao_recompensa_resultado, "RECOMPENSA", "_valor_recompensa_resultado", "moedas")):
            conteudo = cartao.interno
            conteudo.configure(padx=12, pady=12)
            tk.Label(conteudo, text=rotulo, bg="#111C2D", fg="#CBD5E1",
                     font=self.fonte_negrito).pack(pady=(0, 6))
            linha_valor = tk.Frame(conteudo, bg="#111C2D")
            linha_valor.pack()
            reserva_icone = tk.Frame(linha_valor, bg="#111C2D", width=27, height=27)
            reserva_icone.pack(side="left", padx=(0, 6))
            reserva_icone.pack_propagate(False)
            tk.Label(reserva_icone, image=self._icones_resultado[icone], bg="#111C2D",
                     bd=0, highlightthickness=0).pack(expand=True)
            setattr(self, campo, tk.Label(
                linha_valor, text="", bg="#111C2D", fg="#FFD54F",
                font=self._fonte_valor_resultado))
            getattr(self, campo).pack(side="left")

        barra = tk.Canvas(painel, height=21, bg="#0B1220", bd=0, highlightthickness=0)
        barra.pack(fill="x", pady=(0, 20))
        barra.bind("<Configure>", lambda evento, c=barra:
                   (c.delete("all"), retangulo_arredondado(
                       c, 0, 2, evento.width, evento.height - 2, 10,
                       fill="#7C3AED", outline="")), add="+")

        botoes = tk.Frame(painel, bg="#0B1220")
        botoes.pack(fill="x")
        for coluna in (0, 1):
            botoes.columnconfigure(coluna, weight=1, uniform="acoes_resultado")
        self.botao_nova_resultado = BotaoRedondo(
            botoes, self, "Nova Partida", self._resultado_nova_partida, "principal",
            grande=True, raio=13, cores=("#7C3AED", "#8B5CF6", "#6D28D9"),
            animar_hover=True, altura_minima=48)
        self.botao_nova_resultado.grid(
                row=0, column=0, sticky="ew", padx=(0, 10))
        self.botao_menu_resultado = BotaoRedondo(
            botoes, self, "Menu Inicial", self._resultado_menu_inicial, "neutro",
            grande=True, raio=13, cores=("#263449", "#3B4B63", "#1E293B"),
            animar_hover=True, altura_minima=48)
        self.botao_menu_resultado.grid(
                row=0, column=1, sticky="ew", padx=(10, 0))

    def _ajustar_quebra_popup_resultado(self, evento):
        if evento.widget is self._popup_resultado and hasattr(self, "_mensagem_resultado"):
            self._mensagem_resultado.configure(wraplength=max(1, evento.width - 84))

    def _mostrar_popup_resultado(self, partida):
        if partida is None or not partida.finalizada:
            return
        if self._resultado_partida_exibida is partida:
            return
        recompensa = self._recompensa_da_partida
        if partida is not self._partida_recompensada or not recompensa:
            return
        # A raiz começa oculta em main.py. No Windows, criar o transient nesse
        # momento pode deixá-lo preso em 1x1, mesmo após deiconify().
        if self._popup_resultado is None or not self._popup_resultado.winfo_exists():
            self._montar_popup_resultado()
        colocacao = recompensa["colocacao"]
        nome = partida.nome_de(partida.jogador)
        resultado = partida.resultado
        vitoria = resultado == "Vitória"
        empate = resultado == "Empate"
        cor = "#FBBF24" if empate else "#FFD54F" if vitoria else "#FF4F7B"
        self._titulo_resultado.configure(
            text="EMPATE!" if empate else "VITÓRIA!" if vitoria else "DERROTA!", fg=cor)
        self._mensagem_resultado.configure(
            text=(f"{nome}, você empatou a corrida!" if empate else
                  f"Parabéns, {nome}! Você venceu a corrida!" if vitoria else
                  f"Não foi dessa vez, {nome}! Tente novamente."))
        self._valor_colocacao_resultado.configure(
            text=f"{colocacao}º Lugar", fg=cor)
        self._valor_recompensa_resultado.configure(
            text=f"+{recompensa['moedas']} moedas", fg="#C4B5FD")
        self._cartao_colocacao_resultado.estilizar(borda=cor)
        janela = self._popup_resultado
        largura, altura = self._tamanho_base_popup_resultado
        janela.geometry(f"{largura}x{altura}")
        janela.update_idletasks()
        self._centralizar_popup(janela)
        janela.update_idletasks()
        if vitoria:
            largura = min(largura, max(1, janela.winfo_screenwidth() - 24))
            altura = min(altura, max(1, janela.winfo_screenheight() - 24))
            x = self.raiz.winfo_rootx() + (self.raiz.winfo_width() - largura) // 2
            y = self.raiz.winfo_rooty() + (self.raiz.winfo_height() - altura) // 2
            x = max(0, min(x, janela.winfo_screenwidth() - largura))
            y = max(0, min(y, janela.winfo_screenheight() - altura))
            janela.geometry(f"{largura}x{max(1, altura - 10)}{x:+d}{y:+d}")
            janela.update_idletasks()
        self._aplicar_regiao_popup("resultado", janela, permitir_oculta=True)
        janela.deiconify()
        janela.state("normal")
        janela.lift()
        janela.focus_force()
        janela.update_idletasks()
        if janela.winfo_viewable():
            self._resultado_partida_exibida = partida

    def _ocultar_popup_resultado(self):
        janela = getattr(self, "_popup_resultado", None)
        if janela is not None:
            try:
                if janela.winfo_exists():
                    janela.withdraw()
            except tk.TclError:
                pass

    def _resultado_nova_partida(self):
        self._ocultar_popup_resultado()
        self.nova_partida()

    def _resultado_menu_inicial(self):
        self._ocultar_popup_resultado()
        if self._inicio_habilitado:
            self._exibir_tela_inicio()
        else:
            self.partida = None
            self._partida_recompensada = None
            self._recompensa_da_partida = None
            self.nome_personalizado = ""
            self.var_robo.set("")
            self.var_nome_robo.set("")
            self.atualizar()

    def _montar_menu_lateral(self):
        menu = self.menu_lateral = ttk.Frame(self.raiz, style="Pagina.TFrame", padding=(12, 18))
        menu.grid(row=0, column=0, sticky="nsew")
        menu.grid_propagate(False)
        menu.configure(width=200)
        ttk.Label(menu, text="MENU", style="Negrito.TLabel").pack(anchor="w", pady=(0, 12))
        self.botoes_menu = {}
        for texto, acao, estilo in (
                ("Jogar", self._abrir_selecao_robo, "principal"),
                ("Loja", self.abrir_loja, "neutro"),
                ("Estatísticas", self._abrir_estatisticas, "neutro"),
                ("Configurações", self._abrir_configuracoes, "neutro")):
            botao = BotaoRedondo(menu, self, texto, acao, estilo)
            botao.pack(fill="x", pady=5)
            self.botoes_menu[texto] = botao

    def _montar_configuracoes_popup(self):
        """Constrói as três abas no pop-up único já usado pelo botão Configurações."""
        self.var_volume_musica = tk.DoubleVar(master=self.raiz, value=self.volume_musica)
        self.var_volume_efeitos = tk.DoubleVar(master=self.raiz, value=self.volume_efeitos)
        self.var_percentual_musica = tk.StringVar(master=self.raiz, value=f"{self.volume_musica}%")
        self.var_percentual_efeitos = tk.StringVar(master=self.raiz, value=f"{self.volume_efeitos}%")
        tamanho_radio = self.var_tamanho.get()
        self.var_tamanho_config = tk.StringVar(
            master=self.raiz, value=tamanho_radio if tamanho_radio in ("Pequeno", "Médio", "Grande")
            else "Grande")
        self.var_silenciar = tk.BooleanVar(master=self.raiz, value=not self.audio_ativo)
        self.var_modo_exibicao = tk.StringVar(master=self.raiz, value=self.modo_exibicao)
        self.var_animacoes_menu = tk.BooleanVar(master=self.raiz, value=self.animacoes_menu)
        self.var_confirmar_saida = tk.BooleanVar(master=self.raiz, value=self.confirmar_saida_partida)

        self.area_configuracoes.configure(style="Settings.TFrame")
        self.area_configuracoes.columnconfigure(0, weight=1)
        self.area_configuracoes.rowconfigure(1, weight=1)
        abas = ttk.Frame(self.area_configuracoes, style="Settings.TFrame")
        abas.grid(row=0, column=0, sticky="ew", pady=(0, _px_configuracoes(12)))
        for coluna in range(3):
            abas.columnconfigure(coluna, weight=1, uniform="config_abas")
        self._paginas_configuracoes = {}
        self._botoes_abas_config = {}
        for indice, nome in enumerate(("Áudio", "Vídeo", "Jogo")):
            pagina = ttk.Frame(self.area_configuracoes, style="Settings.TFrame")
            pagina.grid(row=1, column=0, sticky="nsew")
            self._paginas_configuracoes[nome] = pagina
            botao = BotaoRedondo(
                abas, self, nome, lambda n=nome: self._selecionar_aba_configuracoes(n),
                "neutro", image=self._icone_configuracoes(nome), compacto=False,
                raio=14, fundo="#0B1220",
                cores=("#1E293B", COR_ROSA_CONFIG, "#E83D86"), animar_hover=True,
                image_position="left", altura_minima=_px_configuracoes(72),
                escala_visual=ESCALA_CONFIGURACOES)
            self._usar_fonte_roboto_config(botao)
            botao.grid(row=0, column=indice, sticky="ew",
                       padx=(0 if indice == 0 else _px_configuracoes(6), 0))
            self._botoes_abas_config[nome] = botao

        self._montar_aba_audio(self._paginas_configuracoes["Áudio"])
        self._montar_aba_video(self._paginas_configuracoes["Vídeo"])
        self._montar_aba_jogo(self._paginas_configuracoes["Jogo"])
        acoes = ttk.Frame(self.area_configuracoes, style="Settings.TFrame")
        acoes.grid(row=2, column=0, sticky="ew", pady=(_px_configuracoes(12), 0))
        botao_padroes = BotaoRedondo(
            acoes, self, "Restaurar padrões", self._restaurar_configuracoes,
            "neutro", image=self._icone_configuracoes("Restaurar padrões"),
            compacto=True, raio=12, fundo="#0B1220",
            cores=("#334155", COR_ROSA_CONFIG, "#E83D86"), animar_hover=True,
            image_position="left", altura_minima=_px_configuracoes(72),
            largura_minima=max(_px_configuracoes(280),
                               int(self._largura_popup_configuracoes * .43)),
            escala_visual=ESCALA_CONFIGURACOES)
        self._usar_fonte_roboto_config(botao_padroes)
        botao_padroes.pack(side="left")
        botao_fechar = BotaoRedondo(
            acoes, self, "Fechar", lambda: self._fechar_popup_navegacao("configuracoes"),
            "principal", compacto=True, raio=12, fundo="#0B1220",
            cores=(COR_ROSA_CONFIG, "#FF78B4", "#E83D86"), animar_hover=True,
            altura_minima=_px_configuracoes(72),
            largura_minima=max(_px_configuracoes(190),
                               int(self._largura_popup_configuracoes * .32)),
            escala_visual=ESCALA_CONFIGURACOES)
        self._usar_fonte_roboto_config(botao_fechar)
        botao_fechar.pack(side="right")
        self._selecionar_aba_configuracoes("Áudio")

    def _icone_configuracoes(self, destino):
        imagem = self._imagens_configuracoes.get(destino)
        if imagem is None:
            arquivo = ARQUIVOS_ICONES_CONFIGURACOES[destino]
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "assets", "configuracoes", arquivo)
            from PIL import Image, ImageTk
            with Image.open(caminho) as original:
                original = original.convert("RGBA")
                dimensoes = (_px_configuracoes(original.width),
                             _px_configuracoes(original.height))
                reduzida = original.resize(dimensoes, Image.Resampling.LANCZOS)
                imagem = ImageTk.PhotoImage(reduzida, master=self.raiz)
            self._imagens_configuracoes[destino] = imagem
        return imagem

    def _personalizar_cabecalho_configuracoes(self, corpo):
        quadro = corpo.master
        cabecalho = quadro.grid_slaves(row=0, column=0)[0]
        rotulo = next(w for w in cabecalho.winfo_children() if isinstance(w, ttk.Label))
        botao_fechar = next(w for w in cabecalho.winfo_children() if isinstance(w, BotaoRedondo))
        rotulo.configure(text="CONFIGURAÇÕES",
                         font=("Roboto", _px_configuracoes(30), "bold", "italic"),
                         foreground="#FFFFFF")
        rotulo.grid_configure(column=1, sticky="w")
        cabecalho.columnconfigure(1, weight=1)
        tk.Frame(cabecalho, bg=COR_ROSA_CONFIG, width=_px_configuracoes(8),
                 height=_px_configuracoes(46)).grid(
            row=0, column=0, sticky="ns", padx=(0, _px_configuracoes(12)))
        ttk.Label(cabecalho, text="⚙", style="SettingsGear.TLabel").grid(
            row=0, column=2, padx=(_px_configuracoes(12), _px_configuracoes(16)))
        botao_fechar.grid_configure(column=3, padx=(0, _px_configuracoes(2)))
        botao_fechar._cores_personalizadas = ("#0B1220", "#1E293B", "#0B1220")
        botao_fechar._animar_hover = True
        botao_fechar._cor_fundo_animada = "#0B1220"
        self._usar_fonte_roboto_config(botao_fechar)
        botao_fechar._desenhar()

    def _usar_fonte_roboto_config(self, botao):
        if not hasattr(self, "fonte_configuracoes"):
            self.fonte_configuracoes = tkfont.Font(
                root=self.raiz, family="Roboto",
                size=max(1, round((self.fonte_negrito.actual("size") + 6) * ESCALA_CONFIGURACOES)),
                weight="bold")
        botao._fonte = lambda: self.fonte_configuracoes
        botao.redimensionar()

    def _criar_cartao_configuracoes(self, pai, titulo=None):
        cartao = CartaoRedondo(pai, fill=COR_PAINEL_CONFIG, borda="#334155",
                               raio=_px_configuracoes(20),
                               fundo="#0B1220")
        cartao.pack(fill="both", expand=True)
        conteudo = cartao.interno
        conteudo.configure(padx=_px_configuracoes(32), pady=_px_configuracoes(26))
        if titulo:
            ttk.Label(conteudo, text=titulo, style="SettingsCardTitle.TLabel").pack(
                anchor="w", pady=(0, _px_configuracoes(14)))
        return conteudo

    def _montar_controle_volume(self, pai, titulo, variavel, percentual, comando):
        linha = tk.Frame(pai, bg=COR_PAINEL_CONFIG)
        linha.pack(fill="x", pady=(0, _px_configuracoes(14)))
        linha.columnconfigure(0, weight=1)
        linha.columnconfigure(1, minsize=_px_configuracoes(120))
        ttk.Label(linha, text=titulo, style="SettingsCardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w",
            pady=(0, _px_configuracoes(12)))
        escala = SliderArredondado(linha, variable=variavel, command=comando,
                                   background=COR_PAINEL_CONFIG, trough="#334155",
                                   fill=COR_ROSA_CONFIG, length=_px_configuracoes(260),
                                   escala_visual=ESCALA_CONFIGURACOES)
        escala.grid(row=1, column=0, sticky="ew", padx=(0, _px_configuracoes(28)))
        valor = ValorPercentual(linha, self, percentual, self.fonte_configuracoes,
                                background=COR_PAINEL_CONFIG,
                                width=_px_configuracoes(120), height=_px_configuracoes(54),
                                escala_visual=ESCALA_CONFIGURACOES)
        valor.grid(row=1, column=1, sticky="e")
        return escala

    def _montar_aba_audio(self, pagina):
        conteudo = self._criar_cartao_configuracoes(pagina)
        self.escala_volume_musica = self._montar_controle_volume(
            conteudo, "Volume da música", self.var_volume_musica,
            self.var_percentual_musica, self._ao_mudar_volume_musica)
        tk.Frame(conteudo, bg="#334155", height=_px_configuracoes(1)).pack(
            fill="x", pady=(0, _px_configuracoes(22)))
        self.escala_volume_efeitos = self._montar_controle_volume(
            conteudo, "Efeitos sonoros", self.var_volume_efeitos,
            self.var_percentual_efeitos, self._ao_mudar_volume_efeitos)
        tk.Frame(conteudo, bg="#334155", height=_px_configuracoes(1)).pack(
            fill="x", pady=(0, _px_configuracoes(18)))
        self.checkbox_silenciar = CheckboxRedondo(
            conteudo, self, "Silenciar todos os sons", self.var_silenciar,
            self._ao_alternar_silencio, self.fonte_configuracoes,
            background=COR_PAINEL_CONFIG, size=_px_configuracoes(46),
            accent=COR_ROSA_CONFIG, escala_visual=ESCALA_CONFIGURACOES)
        self.checkbox_silenciar.pack(anchor="w")

    def _montar_aba_video(self, pagina):
        conteudo = self._criar_cartao_configuracoes(pagina)
        ttk.Label(conteudo, text="Modo de exibição", style="SettingsCardTitle.TLabel").pack(
            anchor="w", pady=(0, _px_configuracoes(8)))
        linha = tk.Frame(conteudo, bg=COR_PAINEL_CONFIG)
        linha.pack(fill="x", pady=(0, _px_configuracoes(18)))
        linha.columnconfigure((0, 1, 2), weight=1, uniform="modos_config")
        for indice, modo in enumerate(MODOS_EXIBICAO):
            ttk.Radiobutton(linha, text=modo, value=modo, variable=self.var_modo_exibicao,
                            command=self._ao_mudar_modo_exibicao,
                            style="Settings.TRadiobutton").grid(
                row=0, column=indice, sticky="w", padx=(0, _px_configuracoes(8)))
        tk.Frame(conteudo, bg="#334155", height=_px_configuracoes(1)).pack(
            fill="x", pady=(0, _px_configuracoes(18)))
        self.checkbox_animacoes_menu = CheckboxRedondo(
            conteudo, self, "Animações do menu", self.var_animacoes_menu,
            self._ao_alternar_animacoes_menu, self.fonte_configuracoes,
            background=COR_PAINEL_CONFIG, size=_px_configuracoes(36),
            accent=COR_ROSA_CONFIG, escala_visual=ESCALA_CONFIGURACOES)
        self.checkbox_animacoes_menu.pack(anchor="w")
        ttk.Label(conteudo,
                  text="Desativado: mantém o último quadro do vídeo como fundo estático.",
                  style="SettingsSecondary.TLabel",
                  wraplength=_px_configuracoes(700)).pack(
            anchor="w", padx=(_px_configuracoes(30), 0),
            pady=(0, _px_configuracoes(4)))

    def _montar_aba_jogo(self, pagina):
        conteudo = self._criar_cartao_configuracoes(pagina)
        ttk.Label(conteudo, text="Tamanho da fonte", style="SettingsCardTitle.TLabel").pack(
            anchor="w", pady=(0, _px_configuracoes(8)))
        linha = tk.Frame(conteudo, bg=COR_PAINEL_CONFIG)
        linha.pack(fill="x", pady=(0, _px_configuracoes(18)))
        linha.columnconfigure((0, 1, 2), weight=1, uniform="tamanhos_config")
        for indice, (rotulo, valor) in enumerate((
                ("Pequena", "Pequeno"), ("Média", "Médio"), ("Grande", "Grande"))):
            ttk.Radiobutton(linha, text=rotulo, value=valor, variable=self.var_tamanho_config,
                            command=self._ao_mudar_tamanho_config,
                            style="Settings.TRadiobutton").grid(
                row=0, column=indice, sticky="w", padx=(0, _px_configuracoes(8)))
        tk.Frame(conteudo, bg="#334155", height=_px_configuracoes(1)).pack(
            fill="x", pady=(0, _px_configuracoes(18)))
        self.checkbox_confirmar_saida = CheckboxRedondo(
            conteudo, self, "Confirmar antes de sair da partida", self.var_confirmar_saida,
            self._ao_alternar_confirmacao_saida, self.fonte_configuracoes,
            background=COR_PAINEL_CONFIG, size=_px_configuracoes(36),
            accent=COR_ROSA_CONFIG, escala_visual=ESCALA_CONFIGURACOES)
        self.checkbox_confirmar_saida.pack(anchor="w")

    def _selecionar_aba_configuracoes(self, nome):
        for chave, pagina in self._paginas_configuracoes.items():
            if chave == nome:
                pagina.tkraise()
            botao = self._botoes_abas_config[chave]
            cores = ((COR_ROSA_CONFIG, "#FF78B4", "#E83D86") if chave == nome else
                     ("#1E293B", COR_ROSA_CONFIG, "#E83D86"))
            botao._cores_personalizadas = cores
            botao._cor_fundo_animada = cores[0]
            botao._desenhar()
        self.aba_configuracoes_ativa = nome

    def _ao_mudar_volume_musica(self, valor):
        self.volume_musica = _percentual_config(valor, self.volume_musica)
        self.var_percentual_musica.set(f"{self.volume_musica}%")
        sons.definir_volume_musica(self.volume_musica / 100)
        self._agendar_salvar_config()

    def _ao_mudar_volume_efeitos(self, valor):
        self.volume_efeitos = _percentual_config(valor, self.volume_efeitos)
        self.var_percentual_efeitos.set(f"{self.volume_efeitos}%")
        sons.definir_volume_efeitos(self.volume_efeitos / 100)
        self._agendar_salvar_config()

    def _ao_alternar_silencio(self):
        self.audio_ativo = not self.var_silenciar.get()
        sons.definir_ativo(self.audio_ativo)
        self._sincronizar_musica()
        self._salvar_config()

    def _ao_mudar_modo_exibicao(self):
        valor = self.var_modo_exibicao.get()
        if valor not in MODOS_EXIBICAO:
            valor = self._modo_exibicao_padrao
            self.var_modo_exibicao.set(valor)
        self.modo_exibicao = valor
        self._aplicar_modo_exibicao()
        self._salvar_config()

    def _aplicar_modo_exibicao(self):
        try:
            largura_tela, altura_tela = (self.raiz.winfo_screenwidth(),
                                         self.raiz.winfo_screenheight())
            self.raiz.attributes("-fullscreen", False)
            if self.modo_exibicao == "Tela cheia":
                # A janela segue sem decoração nativa; ocupar a tela inteira também cobre
                # a barra do sistema, ao contrário da opção maximizada.
                self.raiz.geometry(f"{largura_tela}x{altura_tela}+0+0")
            elif self.modo_exibicao == "Janela maximizada":
                x, y, largura, altura = 0, 0, largura_tela, altura_tela
                if os.name == "nt":
                    try:
                        import ctypes
                        from ctypes import wintypes
                        area = wintypes.RECT()
                        if ctypes.windll.user32.SystemParametersInfoW(
                                0x0030, 0, ctypes.byref(area), 0):
                            x, y = area.left, area.top
                            largura, altura = area.right - area.left, area.bottom - area.top
                    except (AttributeError, OSError):
                        pass
                self.raiz.geometry(f"{largura}x{altura}+{x}+{y}")
            else:
                largura = min(1100, max(480, largura_tela - 40))
                altura = min(900, max(360, altura_tela - 80))
                x, y = (largura_tela - largura) // 2, (altura_tela - altura) // 2
                self.raiz.geometry(f"{largura}x{altura}+{x}+{y}")
            popup = getattr(self, "_popup_configuracoes", None)
            if popup is not None and popup.winfo_exists() and popup.winfo_viewable():
                self.raiz.after_idle(lambda: self._centralizar_popup(popup))
        except tk.TclError:
            pass

    def _ao_alternar_animacoes_menu(self):
        self.animacoes_menu = self.var_animacoes_menu.get()
        if self.animacoes_menu:
            if self.tela_inicio.winfo_ismapped():
                self._iniciar_video_menu()
        elif self._video_menu_photo is not None:
            self._parar_video_menu()
        self._salvar_config()

    def _ao_alternar_confirmacao_saida(self):
        self.confirmar_saida_partida = self.var_confirmar_saida.get()
        self._salvar_config()

    def _restaurar_configuracoes(self):
        # A confirmação deste controle usa callback, sem wait_window() aninhado. O
        # grab é liberado antes de aplicar as preferências para evitar capturar
        # cliques após fechar o diálogo (inclusive em restaurações consecutivas).
        self._confirmar_restauracao_configuracoes()

    def _confirmar_restauracao_configuracoes(self):
        anterior = getattr(self, "_popup_restaurar_config", None)
        if anterior is not None and anterior.winfo_exists():
            anterior.lift()
            anterior.focus_force()
            return
        janela = tk.Toplevel(self._popup_configuracoes)
        janela.withdraw()
        self._popup_restaurar_config = janela
        sem_bordas(janela)
        janela.transient(self._popup_configuracoes)
        janela.configure(bg=COR_PAGINA)
        janela.resizable(False, False)
        quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=18)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text="Restaurar padrões", style="Titulo.TLabel").pack(
            anchor="w", pady=(0, 8))
        ttk.Label(quadro, text="Deseja restaurar todas as configurações padrão?",
                  style="Campo.TLabel", wraplength=380).pack(anchor="w", pady=(0, 16))
        botoes = ttk.Frame(quadro, style="Pagina.TFrame")
        botoes.pack(fill="x")
        estado = {"fechado": False}

        def fechar(restaurar=False):
            if estado["fechado"]:
                return
            estado["fechado"] = True
            try:
                if janela.grab_current() == janela:
                    janela.grab_release()
            except tk.TclError:
                pass
            try:
                janela.destroy()
            except tk.TclError:
                pass
            self._popup_restaurar_config = None
            if self._popup_configuracoes.winfo_exists():
                self._popup_configuracoes.lift()
                self._popup_configuracoes.focus_force()
            if restaurar:
                self._aplicar_configuracoes_padrao()

        BotaoRedondo(botoes, self, "Sim", lambda: fechar(True), "sucesso").pack(
            side="right", padx=(8, 0))
        BotaoRedondo(botoes, self, "Não", fechar, "neutro").pack(side="right")
        janela.bind("<Escape>", lambda _evento: fechar())
        janela.protocol("WM_DELETE_WINDOW", fechar)
        posicionar(janela, self._popup_configuracoes)
        janela.deiconify()
        janela.lift()
        janela.focus_force()
        janela.grab_set()

    def _aplicar_configuracoes_padrao(self):
        self.volume_musica = round(sons.VOLUME_MUSICA * 100)
        self.volume_efeitos = round(sons.VOLUME_EFEITOS * 100)
        self.audio_ativo = True
        self.modo_exibicao = self._modo_exibicao_padrao
        self.animacoes_menu = True
        self.confirmar_saida_partida = True
        self.var_volume_musica.set(self.volume_musica)
        self.var_volume_efeitos.set(self.volume_efeitos)
        self.var_percentual_musica.set(f"{self.volume_musica}%")
        self.var_percentual_efeitos.set(f"{self.volume_efeitos}%")
        self.var_silenciar.set(False)
        self.var_modo_exibicao.set(self.modo_exibicao)
        self.var_animacoes_menu.set(True)
        self.var_confirmar_saida.set(True)
        self.aplicar_tamanho(TAMANHO_INICIAL)
        sons.definir_volume_musica(self.volume_musica / 100)
        sons.definir_volume_efeitos(self.volume_efeitos / 100)
        sons.definir_ativo(True)
        self._sincronizar_musica()
        self._ao_alternar_animacoes_menu()
        self._aplicar_modo_exibicao()
        self._salvar_config()

    def _montar_tela_inicio(self):
        """Tela de apresentação em tela cheia, sobreposta à interface de corrida existente."""
        self.tela_inicio = tk.Frame(self.raiz, bg="#07111F", bd=0, highlightthickness=0)
        self.tela_inicio.grid_rowconfigure(0, weight=1)
        self.tela_inicio.grid_columnconfigure(0, weight=1)
        self.canvas_inicio = tk.Canvas(self.tela_inicio, bg="#07111F", bd=0,
                                       highlightthickness=0, takefocus=False)
        self.canvas_inicio.grid(row=0, column=0, sticky="nsew")
        self.canvas_inicio.bind("<Configure>", self._desenhar_tela_inicio)
        self.tela_inicio.bind("<Map>", self._menu_inicio_mapeado, add="+")
        self.tela_inicio.bind("<Unmap>", self._menu_inicio_desmapeado, add="+")
        caminho_video = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "assets", "menu_inicio", "lamborghini.mp4")
        if os.path.isfile(caminho_video):
            try:
                import imageio_ffmpeg  # noqa: F401
                self._video_menu_path = caminho_video
            except ImportError:
                self._video_menu_path = None

    def _decodificar_video_menu(self, parar, caminho):
        import imageio_ffmpeg
        from PIL import Image
        while not parar.is_set():
            leitor = None
            tamanho = self._video_menu_size
            if tamanho[0] < 2 or tamanho[1] < 2:
                parar.wait(0.03)
                continue
            filtro = (f"scale={tamanho[0]}:{tamanho[1]}:force_original_aspect_ratio=increase:"
                      f"flags=lanczos,crop={tamanho[0]}:{tamanho[1]}")
            try:
                leitor = imageio_ffmpeg.read_frames(
                    caminho, pix_fmt="rgb24",
                    input_params=["-stream_loop", "-1", "-re"],
                    output_params=["-vf", filtro, "-an"])
                metadados = next(leitor)
                tamanho_quadro = tuple(metadados["size"])
                self._video_menu_fps = max(1.0, float(metadados.get("fps") or 30.0))
                while not parar.is_set():
                    pixels = next(leitor)
                    if self._video_menu_size != tamanho:
                        break
                    quadro = Image.frombytes("RGB", tamanho_quadro, pixels)
                    if parar.is_set():
                        break
                    try:
                        self._video_menu_frames.put_nowait((quadro, tamanho))
                    except queue.Full:
                        try:
                            self._video_menu_frames.get_nowait()
                        except queue.Empty:
                            pass
                        try:
                            self._video_menu_frames.put_nowait((quadro, tamanho))
                        except queue.Full:
                            pass
            except (OSError, ValueError, StopIteration, RuntimeError) as erro:
                if not parar.is_set():
                    self._video_menu_error = str(erro)
                break
            finally:
                if leitor is not None:
                    leitor.close()

    def _iniciar_video_menu(self):
        if not self.animacoes_menu:
            if self._video_menu_frame_estatico is not None and self.tela_inicio.winfo_ismapped():
                self._mostrar_quadro_estatico_menu()
                return
            if self._video_menu_frame_estatico is not None:
                return
            # Na primeira inicialização desativada, ainda precisamos decodificar um quadro
            # para compor o fundo estático; _atualizar_video_menu encerra após recebê-lo.
        if (self._video_menu_path is None or not self.tela_inicio.winfo_ismapped()
                or self._after_video_menu is not None):
            return
        if self._video_menu_thread is not None and self._video_menu_thread.is_alive():
            if self._video_menu_stop is not None and self._video_menu_stop.is_set():
                if self._after_restart_video_menu is None:
                    self._after_restart_video_menu = self.raiz.after(50, self._tentar_reiniciar_video_menu)
            else:
                self._after_video_menu = self.raiz.after(16, self._atualizar_video_menu)
            return
        parar = threading.Event()
        self._video_menu_stop = parar
        self._video_menu_error = None
        self._limpar_fila_video_menu()
        self._video_menu_thread = threading.Thread(
            target=self._decodificar_video_menu, args=(parar, self._video_menu_path),
            name="SpeedPulseMenuVideo", daemon=True)
        self._video_menu_thread.start()
        self._after_video_menu = self.raiz.after(16, self._atualizar_video_menu)

    def _tentar_reiniciar_video_menu(self):
        self._after_restart_video_menu = None
        self._iniciar_video_menu()

    def _atualizar_video_menu(self):
        self._after_video_menu = None
        if (self._video_menu_stop is None or self._video_menu_stop.is_set()
                or not self.tela_inicio.winfo_ismapped() or not self.canvas_inicio.winfo_exists()):
            return
        canvas = self.canvas_inicio
        quadro_atual = None
        try:
            while True:
                quadro_atual = self._video_menu_frames.get_nowait()
        except queue.Empty:
            pass
        if quadro_atual is not None and self._item_fundo_inicio is not None:
            quadro, tamanho = quadro_atual
            tamanho_atual = (max(1, canvas.winfo_width()), max(1, canvas.winfo_height()))
            if tamanho == tamanho_atual:
                from PIL import ImageTk
                foto = ImageTk.PhotoImage(quadro, master=self.raiz)
                canvas.itemconfigure(self._item_fundo_inicio, image=foto)
                self._video_menu_photo = foto
                self._video_menu_photo_size = tamanho
                self._video_menu_frame_estatico = quadro.copy()
        if not self.animacoes_menu and self._video_menu_photo is not None:
            self._parar_video_menu()
            return
        if self._video_menu_error is not None:
            self._video_menu_path = None
            self._parar_video_menu()
            if self._item_fundo_inicio is not None:
                if self._video_menu_frame_estatico is not None:
                    self._mostrar_quadro_estatico_menu()
                else:
                    self._video_menu_photo = None
                    self._video_menu_photo_size = None
                    canvas.itemconfigure(self._item_fundo_inicio, image="")
            return
        if (self._video_menu_thread is not None and not self._video_menu_thread.is_alive()
                and self._video_menu_stop is not None and not self._video_menu_stop.is_set()):
            # Mudanças de resolução encerram o leitor atual; reabri-lo aqui mantém o
            # vídeo contínuo usando o tamanho novo do canvas, sem criar outro loop Tk.
            self._iniciar_video_menu()
            return
        intervalo = max(5, round(500 / max(1.0, self._video_menu_fps)))
        self._after_video_menu = self.raiz.after(intervalo, self._atualizar_video_menu)

    def _limpar_fila_video_menu(self):
        while True:
            try:
                self._video_menu_frames.get_nowait()
            except queue.Empty:
                break

    def _parar_video_menu(self):
        for atributo in ("_after_video_menu", "_after_restart_video_menu"):
            after_id = getattr(self, atributo, None)
            if after_id is not None:
                try:
                    self.raiz.after_cancel(after_id)
                except tk.TclError:
                    pass
                setattr(self, atributo, None)
        if self._video_menu_stop is not None:
            self._video_menu_stop.set()
        self._limpar_fila_video_menu()

    def _menu_inicio_mapeado(self, _evento=None):
        self._iniciar_video_menu()

    def _menu_inicio_desmapeado(self, _evento=None):
        self._parar_video_menu()
        self._video_menu_photo = None
        self._video_menu_photo_size = None

    def _mostrar_quadro_estatico_menu(self):
        if (self._video_menu_frame_estatico is None or self._item_fundo_inicio is None
                or not self.canvas_inicio.winfo_exists()):
            return
        from PIL import Image, ImageOps, ImageTk
        largura = max(1, self.canvas_inicio.winfo_width())
        altura = max(1, self.canvas_inicio.winfo_height())
        quadro = ImageOps.fit(self._video_menu_frame_estatico, (largura, altura),
                              method=Image.Resampling.LANCZOS)
        foto = ImageTk.PhotoImage(quadro, master=self.raiz)
        self.canvas_inicio.itemconfigure(self._item_fundo_inicio, image=foto)
        self._video_menu_photo = foto
        self._video_menu_photo_size = (largura, altura)

    def _desenhar_tela_inicio(self, _evento=None):
        canvas = getattr(self, "canvas_inicio", None)
        if canvas is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        self._item_fundo_inicio = None
        self._animacoes_hover_menu = {}
        self._progresso_hover_menu = {}
        self._hover_menu_inicio_atual = None
        largura, altura = max(1, canvas.winfo_width()), max(1, canvas.winfo_height())
        self._video_menu_size = (largura, altura)
        if self._video_menu_photo is not None and self._video_menu_photo_size == self._video_menu_size:
            fundo = self._video_menu_photo
        elif self._video_menu_frame_estatico is not None:
            from PIL import Image, ImageOps, ImageTk
            quadro = ImageOps.fit(self._video_menu_frame_estatico, self._video_menu_size,
                                  method=Image.Resampling.LANCZOS)
            fundo = ImageTk.PhotoImage(quadro, master=self.raiz)
            self._video_menu_photo = fundo
            self._video_menu_photo_size = self._video_menu_size
        else:
            fundo = None
        # O item vazio preserva o espaço de renderização atrás do menu; o Canvas permanece
        # preto até o decodificador entregar um quadro válido do vídeo.
        self._item_fundo_inicio = canvas.create_image(
            largura / 2, altura / 2, image=fundo or "", anchor="center", tags="background")
        self._desenhar_logo_inicio(canvas, largura, altura)
        self._desenhar_botoes_inicio(canvas, largura, altura)

    def _desenhar_logo_inicio(self, canvas, largura, altura):
        x, y = largura * .055, altura * .065
        tamanho = max(30, min(64, int(altura * .075)))
        familia = escolher_familia(self.raiz)
        largura_menu = min(max(310, largura * .30), 470)
        inicio_menu = largura - largura_menu - max(32, largura * .055)
        largura_disponivel = max(1, inicio_menu - x - 18)
        metrica_pulse = tkfont.Font(root=self.raiz, family=familia, size=tamanho,
                                    weight="bold", slant="italic")
        espaco_pulse = max(1, round(tamanho * .025))
        margem_x = max(4, round(tamanho * .12))
        largura_pulse = sum(metrica_pulse.measure(letra) for letra in "PULSE") + espaco_pulse * 4
        if largura_pulse + margem_x * 2 > largura_disponivel:
            tamanho = max(18, round(tamanho * largura_disponivel /
                                    (largura_pulse + margem_x * 2)))
            metrica_pulse.configure(size=tamanho)
            espaco_pulse = max(1, round(tamanho * .025))
            margem_x = max(4, round(tamanho * .12))
            largura_pulse = sum(metrica_pulse.measure(letra) for letra in "PULSE") + espaco_pulse * 4
        tamanho_speed = max(16, round(tamanho * .80))
        metrica_speed = tkfont.Font(root=self.raiz, family=familia, size=tamanho_speed,
                                    weight="bold")
        espaco_speed = max(0, round(tamanho_speed * .015))
        largura_speed = sum(metrica_speed.measure(letra) for letra in "SPEED") + espaco_speed * 4
        if largura_speed > largura_disponivel:
            tamanho_speed = max(14, round(tamanho_speed * largura_disponivel /
                                          largura_speed))
            metrica_speed.configure(size=tamanho_speed)
            espaco_speed = max(0, round(tamanho_speed * .015))
        fonte_speed = (familia, tamanho_speed, "bold")
        fonte_pulse = (familia, tamanho, "bold italic")
        pulso_y = y + metrica_speed.metrics("linespace") + max(6, round(tamanho * .08))
        altura_pulse = metrica_pulse.metrics("linespace")
        margem_y = max(3, round(tamanho * .06))
        raio = min(12, max(4, round((altura_pulse + 2 * margem_y) * .09)))

        def desenhar_letras(texto, y_texto, fonte, metrica, espacamento, cor, tags):
            cursor_x = x
            for letra in texto:
                canvas.create_text(cursor_x, y_texto, text=letra, fill=cor, anchor="nw",
                                   font=fonte, tags=tags)
                cursor_x += metrica.measure(letra) + espacamento

        desenhar_letras("SPEED", y, fonte_speed, metrica_speed, espaco_speed,
                        "#000000", ("logo", "logo_speed"))
        retangulo_arredondado(
            canvas, x - margem_x, pulso_y - margem_y,
            x + largura_pulse + margem_x, pulso_y + altura_pulse + margem_y,
            raio, exato=True, fill="#FF2D8D", outline="", tags=("logo", "logo_pulse_background"))
        desenhar_letras("PULSE", pulso_y, fonte_pulse, metrica_pulse, espaco_pulse,
                        "#FFFFFF", ("logo", "logo_pulse"))

    def _desenhar_botoes_inicio(self, canvas, largura, altura):
        labels = (("play", "JOGAR", self._acao_inicio_jogar),
                  ("store", "LOJA", self._abrir_loja_cosmeticos),
                  ("temas", "TEMAS", self._abrir_temas),
                  ("estatisticas", "ESTATÍSTICAS", self._abrir_estatisticas),
                  ("settings", "CONFIGURAÇÕES", self._abrir_configuracoes),
                  ("quit", "SAIR", self.fechar_app))
        bw = min(max(310, largura * .30), 470)
        bh = max(58, min(78, altura * .085))
        gap = max(12, altura * .018)
        x1 = largura - bw - max(32, largura * .055)
        altura_menu = len(labels)*bh + (len(labels)-1)*gap
        y0 = min(max(altura * .29, (altura - altura_menu) / 2),
                 max(0, altura - altura_menu - 24))
        imagens = self._imagens_menu_inicio()
        regioes = []
        for i, (icone, texto, acao) in enumerate(labels):
            y1 = y0 + i * (bh + gap)
            x0 = x1
            centro_icone_x = x0 + 17
            item_icone = canvas.create_image(centro_icone_x, y1 + bh/2, image=imagens[icone],
                                tags=(f"menu_button_{i}", f"menu_icon_{i}", "menu_button"))
            caixa_icone = canvas.bbox(item_icone)
            item_texto = canvas.create_text(caixa_icone[2] + 14, y1 + bh/2, text=texto,
                               anchor="w", fill="#FFFFFF",
                               font=("Roboto", max(14, int(bh*.24)), "bold italic"),
                               tags=(f"menu_button_{i}", f"menu_text_{i}", "menu_button"))
            caixa_texto = canvas.bbox(item_texto)
            regioes.append((caixa_icone[0], y1, caixa_texto[2], y1 + bh, acao))
        self._regioes_menu_inicio = regioes
        canvas.bind("<Motion>", self._mover_mouse_menu_inicio)
        canvas.bind("<Leave>", self._sair_menu_inicio)
        canvas.bind("<Button-1>", self._clicar_menu_inicio)
        canvas.create_text(x1 + bw, min(altura - 22, y0 + len(labels)*(bh+gap) + 8),
                           text="SPEEDPULSE  •  CORRIDA E DESAFIOS", anchor="se",
                           fill="#A8BDD2", font=(escolher_familia(self.raiz), 10, "bold"))

    def _imagens_menu_inicio(self):
        imagens = getattr(self, "_cache_imagens_menu_inicio", None)
        if imagens is None:
            from PIL import Image, ImageDraw, ImageTk
            imagens, hover = {}, {}
            pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "assets", "menu_inicio", "icones")
            for nome in ("play", "store", "temas", "estatisticas", "settings", "quit"):
                if nome == "temas":
                    imagem = Image.new("RGBA", (136, 136))
                    desenho = ImageDraw.Draw(imagem)
                    desenho.ellipse((16, 16, 120, 120), outline="white", width=12)
                    for x, y in ((39, 45), (65, 33), (91, 45), (38, 75)):
                        desenho.ellipse((x-6, y-6, x+6, y+6), fill="white")
                    desenho.ellipse((65, 74, 105, 114), fill="white")
                    desenho.ellipse((76, 85, 94, 103), fill=(0, 0, 0, 0))
                else:
                    caminho = os.path.join(pasta, f"{nome}.png")
                    with Image.open(caminho) as origem:
                        imagem = origem.convert("RGBA")
                imagem.thumbnail((34, 34), Image.Resampling.LANCZOS)
                imagens[nome] = ImageTk.PhotoImage(imagem, master=self.raiz)
                original_rgb = imagem.convert("RGB")
                alfa = imagem.getchannel("A")
                hover[nome] = []
                for passo in range(7):
                    rosa = Image.new("RGB", imagem.size, "#FF4F9A")
                    cor = Image.blend(original_rgb, rosa, passo / 6)
                    destaque = cor.convert("RGBA")
                    destaque.putalpha(alfa)
                    hover[nome].append(ImageTk.PhotoImage(destaque, master=self.raiz))
            self._cache_imagens_menu_inicio = imagens
            self._cache_imagens_menu_inicio_hover = hover
        return imagens

    def _indice_menu_inicio_em(self, x, y):
        for indice, (x0, y0, x1, y1, _acao) in enumerate(
                getattr(self, "_regioes_menu_inicio", ())):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return indice
        return None

    def _mover_mouse_menu_inicio(self, evento):
        indice = self._indice_menu_inicio_em(evento.x, evento.y)
        anterior = getattr(self, "_hover_menu_inicio_atual", None)
        if indice == anterior:
            return
        if anterior is not None:
            self._hover_inicio(f"menu_button_{anterior}", False)
        self._hover_menu_inicio_atual = indice
        if indice is not None:
            self._hover_inicio(f"menu_button_{indice}", True)

    def _sair_menu_inicio(self, _evento=None):
        anterior = getattr(self, "_hover_menu_inicio_atual", None)
        if anterior is not None:
            self._hover_inicio(f"menu_button_{anterior}", False)
        self._hover_menu_inicio_atual = None
        self.canvas_inicio.configure(cursor="")

    def _clicar_menu_inicio(self, evento):
        indice = self._indice_menu_inicio_em(evento.x, evento.y)
        if indice is not None:
            acao = self._regioes_menu_inicio[indice][4]
            self.raiz.after_idle(acao)
            return "break"

    def _hover_inicio(self, tag, ativo):
        canvas = self.canvas_inicio
        if not canvas.winfo_exists():
            return
        index = tag.rsplit("_", 1)[-1]
        alvo = "#FF4F9A" if ativo else "#FFFFFF"
        animacoes = getattr(self, "_animacoes_hover_menu", None)
        if animacoes is None:
            animacoes = self._animacoes_hover_menu = {}
        token = animacoes.get(index, 0) + 1
        animacoes[index] = token
        progresso = getattr(self, "_progresso_hover_menu", None)
        if progresso is None:
            progresso = self._progresso_hover_menu = {}
        inicio_icone = progresso.get(index, 0)
        fim_icone = 6 if ativo else 0
        item = f"menu_text_{index}"
        atual = canvas.itemcget(item, "fill") or ("#FFFFFF" if ativo else "#FF4F9A")
        inicio = tuple(int(atual[pos:pos+2], 16) for pos in (1, 3, 5))
        fim = tuple(int(alvo[pos:pos+2], 16) for pos in (1, 3, 5))

        def avancar(passo=1):
            if animacoes.get(index) != token or not canvas.winfo_exists():
                return
            proporcao = min(passo / 6, 1)
            cor = "#" + "".join(
                f"{round(a + (b - a) * proporcao):02X}" for a, b in zip(inicio, fim))
            canvas.itemconfigure(item, fill=cor)
            imagens = self._cache_imagens_menu_inicio_hover
            nome_icone = ("play", "store", "temas", "estatisticas", "settings", "quit")[int(index)]
            etapa_icone = round(inicio_icone + (fim_icone - inicio_icone) * proporcao)
            progresso[index] = etapa_icone
            canvas.itemconfigure(f"menu_icon_{index}", image=imagens[nome_icone][etapa_icone])
            if passo < 6:
                canvas.after(18, lambda: avancar(passo + 1))

        avancar()
        canvas.configure(cursor="hand2" if ativo else "")

    def _exibir_tela_inicio(self):
        if not self._inicio_habilitado:
            return
        self.area.permitir_rolagem_horizontal = True
        self._tela_selecao_ativa = False
        self.tela_selecao.grid_remove()
        self._dispor(self._modo)
        self.tela_inicio.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.tela_inicio.lift()
        self._desenhar_tela_inicio()
        self._iniciar_video_menu()

    def _acao_inicio_jogar(self):
        self._abrir_selecao_robo()

    def _criar_popup_navegacao(self, chave, titulo, largura, altura):
        escala_visual = ESCALA_CONFIGURACOES if chave == "configuracoes" else 1.0
        px = lambda valor: max(1, round(valor * escala_visual))
        janela = tk.Toplevel(self.raiz)
        janela.withdraw()
        janela.overrideredirect(True)
        janela.configure(bg=COR_PAGINA)
        janela.geometry(f"{largura}x{altura}")
        if chave == "configuracoes":
            moldura = CartaoRedondo(janela, fill="#0B1220", borda="#68638F", raio=px(28),
                                    fundo="#0B1220", exato=True)
            moldura.pack(fill="both", expand=True, padx=px(2), pady=px(2))
            moldura.interno.pack_configure(padx=px(18), pady=px(18))
            self._moldura_popup_configuracoes = moldura
            quadro = moldura.interno
            quadro.configure(padx=px(18), pady=px(18))
        else:
            quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=14)
            quadro.pack(fill="both", expand=True)
        cabecalho = ttk.Frame(quadro, style="Pagina.TFrame")
        cabecalho.grid(row=0, column=0, sticky="ew", pady=(0, px(12)))
        cabecalho.columnconfigure(0, weight=1)
        ttk.Label(cabecalho, text=titulo, style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        BotaoRedondo(cabecalho, self, "×", lambda k=chave: self._fechar_popup_navegacao(k),
                     "neutro", compacto=True, escala_visual=escala_visual).grid(
                         row=0, column=1, sticky="e", padx=(px(12), 0))
        corpo = ttk.Frame(quadro, style="Pagina.TFrame")
        corpo.grid(row=1, column=0, sticky="nsew")
        quadro.columnconfigure(0, weight=1)
        quadro.rowconfigure(1, weight=1)
        janela.bind("<Escape>", lambda _e, k=chave: self._fechar_popup_navegacao(k))
        janela.protocol("WM_DELETE_WINDOW", lambda k=chave: self._fechar_popup_navegacao(k))
        sem_bordas(janela)
        if chave == "configuracoes":
            janela.bind("<Configure>", self._programar_regiao_popup_configuracoes, add="+")
        elif chave in ("estatisticas", "loja_cosmeticos", "temas"):
            janela.bind("<Configure>",
                        lambda evento, w=janela, k=chave: self._programar_regiao_popup(evento, k, w),
                        add="+")
        self._popups_navegacao[chave] = janela
        self._corpos_popups_navegacao[chave] = corpo
        return janela, corpo

    def _programar_regiao_popup_configuracoes(self, evento=None):
        janela = self._popups_navegacao.get("configuracoes")
        if janela is None or (evento is not None and evento.widget is not janela):
            return
        # O Windows envia Configure também ao mapear a janela. O recorte já foi
        # aplicado enquanto ela estava oculta; só reagende se a dimensão mudou.
        if not janela.winfo_viewable():
            return
        dimensoes = (janela.winfo_width(), janela.winfo_height())
        if dimensoes == self._dimensoes_regiao_popup_configuracoes:
            return
        if self._after_regiao_popup_configuracoes is not None:
            try:
                janela.after_cancel(self._after_regiao_popup_configuracoes)
            except tk.TclError:
                pass
        try:
            self._after_regiao_popup_configuracoes = janela.after(
                35, self._aplicar_regiao_popup_configuracoes)
        except tk.TclError:
            self._after_regiao_popup_configuracoes = None

    def _aplicar_regiao_popup_configuracoes(self, permitir_oculta=False):
        """Aplica às Configurações a região nativa compartilhada pelos pop-ups."""
        self._after_regiao_popup_configuracoes = None
        janela = self._popups_navegacao.get("configuracoes")
        if janela is None or not janela.winfo_exists():
            return
        dimensoes, erro = self._criar_regiao_popup_nativa(janela, permitir_oculta)
        if erro:
            self._erro_regiao_popup_configuracoes = erro
            return
        self._dimensoes_regiao_popup_configuracoes = dimensoes
        self._erro_regiao_popup_configuracoes = None

    def _criar_regiao_popup_nativa(self, janela, permitir_oculta=False):
        """Recorta o HWND com o mesmo método e raio usados em Configurações."""
        if os.name != "nt" or not janela.winfo_exists():
            return None, None
        try:
            if not permitir_oculta and not janela.winfo_viewable():
                return None, None
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32
            hwnd = wintypes.HWND(janela.winfo_id())
            retangulo = wintypes.RECT()
            user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user32.GetWindowRect.restype = wintypes.BOOL
            if janela.winfo_viewable():
                if not user32.GetWindowRect(hwnd, ctypes.byref(retangulo)):
                    raise OSError("GetWindowRect falhou para o pop-up")
                largura = max(1, retangulo.right - retangulo.left)
                altura = max(1, retangulo.bottom - retangulo.top)
            else:
                # Um HWND retirado (withdrawn) pode reportar 1×1 pelo GetWindowRect,
                # apesar de o Tk já ter resolvido sua geometria. Use as dimensões
                # preparadas pelo Tk para criar o recorte correto antes do deiconify.
                largura = max(1, janela.winfo_width())
                altura = max(1, janela.winfo_height())
            try:
                user32.GetDpiForWindow.argtypes = [wintypes.HWND]
                user32.GetDpiForWindow.restype = wintypes.UINT
                dpi = max(1, int(user32.GetDpiForWindow(hwnd)))
            except (AttributeError, OSError, TypeError):
                dpi = 96
            diametro = max(2, round(56 * ESCALA_CONFIGURACOES * dpi / 96))

            gdi32.CreateRoundRectRgn.argtypes = [wintypes.INT] * 6
            gdi32.CreateRoundRectRgn.restype = wintypes.HRGN
            user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
            user32.SetWindowRgn.restype = wintypes.INT
            gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
            gdi32.DeleteObject.restype = wintypes.BOOL
            regiao = gdi32.CreateRoundRectRgn(0, 0, largura + 1, altura + 1,
                                               diametro, diametro)
            if not regiao:
                raise OSError("CreateRoundRectRgn falhou para o pop-up")
            if not user32.SetWindowRgn(hwnd, regiao, True):
                gdi32.DeleteObject(regiao)
                raise OSError("SetWindowRgn falhou para o pop-up")
            # Após sucesso, a região pertence ao sistema e será descartada ao substituí-la.
            return (janela.winfo_width(), janela.winfo_height()), None
        except (AttributeError, OSError, tk.TclError) as erro:
            return None, str(erro)

    def _programar_regiao_popup(self, evento, chave, janela):
        if evento.widget is not janela or not janela.winfo_viewable():
            return
        dimensoes = (janela.winfo_width(), janela.winfo_height())
        if dimensoes == self._dimensoes_regiao_popup.get(chave):
            return
        pendente = self._after_regiao_popup.get(chave)
        if pendente is not None:
            try:
                janela.after_cancel(pendente)
            except tk.TclError:
                pass
        try:
            self._after_regiao_popup[chave] = janela.after(
                35, lambda k=chave, w=janela: self._aplicar_regiao_popup(k, w))
        except tk.TclError:
            self._after_regiao_popup[chave] = None

    def _aplicar_regiao_popup(self, chave, janela, permitir_oculta=False):
        self._after_regiao_popup[chave] = None
        if not janela.winfo_exists():
            return
        dimensoes, erro = self._criar_regiao_popup_nativa(janela, permitir_oculta)
        if erro:
            self._erro_regiao_popup[chave] = erro
        elif dimensoes:
            self._dimensoes_regiao_popup[chave] = dimensoes
            self._erro_regiao_popup[chave] = None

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
        # Pop-ups são sobrepostos ao menu; mantemos o decodificador e o callback do
        # fundo ativos para que a animação continue sem reiniciar ao fechar a janela.
        janela.transient(self.raiz)
        self._centralizar_popup(janela)
        if chave == "configuracoes":
            # Os widgets, ícones e tamanhos são criados no início do app. Finalize o
            # layout e aplique o recorte HWND ainda com a janela oculta, para que nada
            # mude depois que ela se tornar visível.
            janela.update_idletasks()
            pendente = self._after_regiao_popup_configuracoes
            if pendente is not None:
                try:
                    janela.after_cancel(pendente)
                except tk.TclError:
                    pass
                self._after_regiao_popup_configuracoes = None
            self._aplicar_regiao_popup_configuracoes(permitir_oculta=True)
            pendente = self._after_regiao_popup_configuracoes
            if pendente is not None:
                try:
                    janela.after_cancel(pendente)
                except tk.TclError:
                    pass
                self._after_regiao_popup_configuracoes = None
        elif chave in ("estatisticas", "loja_cosmeticos", "temas"):
            janela.update_idletasks()
            self._aplicar_regiao_popup(chave, janela, permitir_oculta=True)
        janela.deiconify()
        janela.lift()
        janela.focus_force()

    def _abrir_estatisticas(self):
        self._abrir_popup_navegacao("estatisticas")

    def _abrir_configuracoes(self):
        self._abrir_popup_navegacao("configuracoes")

    def _abrir_temas(self):
        if "temas" not in self._popups_navegacao:
            _, corpo = self._criar_popup_navegacao("temas", "Temas", 720, 520)
            self._montar_loja_temas(corpo)
        self._atualizar_loja_temas()
        self._abrir_popup_navegacao("temas")

    def _imagem_tema_pista(self, chave):
        from PIL import Image
        caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "pista",
                               TEMAS_PISTA[chave][1])
        with Image.open(caminho) as arquivo:
            imagem = arquivo.convert("RGB")
        if chave == "vice_city":
            imagem = imagem.transpose(Image.Transpose.ROTATE_270)
            margem = round(imagem.height * 0.22)
            imagem = imagem.crop((0, margem, imagem.width, imagem.height - margem))
        return imagem

    def _montar_loja_temas(self, corpo):
        from PIL import Image, ImageTk
        self._cards_temas = {}
        self._previas_temas = {}
        saldo = tk.Frame(corpo, bg=COR_PAGINA)
        saldo.pack(anchor="e", pady=(0, 10))
        caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "resultado", "moedas.png")
        with Image.open(caminho) as arquivo:
            moeda = arquivo.convert("RGBA")
            moeda.thumbnail((22, 22), Image.Resampling.LANCZOS)
        self._icone_moeda_temas = ImageTk.PhotoImage(moeda, master=self.raiz)
        tk.Label(saldo, image=self._icone_moeda_temas, bg=COR_PAGINA).pack(side="left")
        tk.Label(saldo, textvariable=self.var_moedas_vitoria, bg=COR_PAGINA, fg=COR_BRANCO,
                 font=self.fonte_negrito).pack(side="left", padx=(6, 0))
        grade = tk.Frame(corpo, bg=COR_PAGINA)
        grade.pack(fill="both", expand=True)
        for i, (chave, (nome, _arquivo)) in enumerate(TEMAS_PISTA.items()):
            grade.columnconfigure(i, weight=1, uniform="temas")
            card = CartaoRedondo(grade, fill="#111C2D", borda="#334155", raio=14, fundo=COR_PAGINA)
            card.grid(row=0, column=i, sticky="nsew", padx=4)
            interno = card.interno
            tk.Label(interno, text=nome, bg="#111C2D", fg=COR_BRANCO,
                     font=self.fonte_negrito).pack(pady=(12, 12))
            imagem = self._imagem_tema_pista(chave)
            imagem.thumbnail((195, 140), Image.Resampling.LANCZOS)
            self._previas_temas[chave] = ImageTk.PhotoImage(imagem, master=self.raiz)
            tk.Label(interno, image=self._previas_temas[chave], bg="#111C2D", bd=0).pack(padx=5)
            requisito = tk.Label(interno, bg="#111C2D", fg="#CBD5E1", font=self.fonte_pequena)
            requisito.pack(pady=(12, 6))
            botao = BotaoRedondo(interno, self, "", lambda k=chave: self._acionar_tema(k),
                                 "principal", compacto=True, fundo="#111C2D", animar_hover=True)
            botao.pack(padx=8, pady=(0, 12))
            self._cards_temas[chave] = (card, requisito, botao)
        self._mensagem_temas = tk.Label(corpo, text="", bg=COR_PAGINA, fg="#FCA5A5",
                                       font=self.fonte_pequena)
        self._mensagem_temas.pack(pady=(8, 0))

    def _atualizar_loja_temas(self):
        for chave, (card, requisito, botao) in self._cards_temas.items():
            equipado = chave == self.tema_equipado
            disponivel = chave in self.temas_desbloqueados
            card.estilizar(borda="#00A9FF" if equipado else "#334155")
            if chave == "mortal_kombat" and not disponivel:
                requisito.configure(text="🔒 25 Vitórias", image="", compound="none")
                botao.configure(text="Bloqueado", state="disabled")
            elif chave == "vice_city" and not disponivel:
                requisito.configure(text="1.500 moedas", image=self._icone_moeda_temas, compound="left")
                botao.configure(text="Comprar", state="normal")
            else:
                requisito.configure(text="Desbloqueado", image="", compound="none")
                botao.configure(text="Equipado" if equipado else "Equipar",
                                state="disabled" if equipado else "normal")

    def _acionar_tema(self, chave):
        if chave not in TEMAS_PISTA or chave == self.tema_equipado:
            return
        anteriores = (self.moedas_vitoria, self.temas_desbloqueados.copy(), self.tema_equipado)
        if chave not in self.temas_desbloqueados:
            if chave != "vice_city":
                return
            if self.moedas_vitoria < 1500:
                self._mensagem_temas.configure(text="Saldo insuficiente.")
                return
            self.moedas_vitoria -= 1500
            self.var_moedas_vitoria.set(str(self.moedas_vitoria))
            self.temas_desbloqueados.add(chave)
        else:
            self.tema_equipado = chave
        if self._salvar_config() is False:
            self.moedas_vitoria, self.temas_desbloqueados, self.tema_equipado = anteriores
            self.var_moedas_vitoria.set(str(self.moedas_vitoria))
            self._mensagem_temas.configure(text="Não foi possível salvar. Tente novamente.")
        else:
            self._mensagem_temas.configure(text="")
            if self.tema_equipado != anteriores[2]:
                self._imagem_pista_original = None
                self._tamanho_imagem_pista = None
                self._carregar_imagem_pista()
                self.desenhar_pista()
        self._atualizar_loja_temas()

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
            from PIL import Image, ImageTk
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "assets", "resultado", "moedas.png")
            with Image.open(caminho) as arquivo:
                imagem = arquivo.convert("RGBA")
                imagem.thumbnail((24, 24), getattr(getattr(Image, "Resampling", Image), "LANCZOS"))
                self._icone_moedas_loja = ImageTk.PhotoImage(imagem, master=self.raiz)
            ttk.Label(saldo, image=self._icone_moedas_loja, style="Pagina.TLabel").pack(side="left")
            ttk.Label(saldo, textvariable=self.var_moedas_vitoria, style="Negrito.TLabel").pack(
                side="left", padx=(6, 0))
            self.area_cosmeticos = ttk.Frame(corpo, style="Pagina.TFrame")
            self.area_cosmeticos.pack(fill="both", expand=True)
            self._montar_loja_cosmeticos()
        self._atualizar_loja_cosmeticos()
        self._abrir_popup_navegacao(chave)

    def _caminho_cosmetico(self, chave):
        arquivo = COSMETICOS[chave].get("arquivo")
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "cosmeticos", arquivo) if arquivo else None

    def _cosmetico_disponivel(self, chave):
        caminho = self._caminho_cosmetico(chave)
        if caminho is None:
            return True
        try:
            from PIL import Image
            info = os.stat(caminho)
            chave_cache = (caminho, info.st_mtime_ns, info.st_size)
            cache = getattr(self, "_disponibilidade_cosmeticos", None)
            if cache is None:
                cache = self._disponibilidade_cosmeticos = {}
            if chave_cache in cache:
                return cache[chave_cache]
            with Image.open(caminho) as imagem:
                if imagem.format != "PNG":
                    return False
                imagem.verify()
            cache[chave_cache] = True
            return True
        except (OSError, ValueError, ImportError):
            return False

    def _foto_cosmetico(self, chave, largura, altura):
        """Mantém as versões dimensionadas em cache e preserva os PNGs originais."""
        from PIL import Image, ImageTk
        caminho = self._caminho_cosmetico(chave)
        tamanho = (max(1, int(largura)), max(1, int(altura)))
        chave_cache = (chave, tamanho, os.stat(caminho).st_mtime_ns)
        cache = getattr(self, "_fotos_cosmeticos", None)
        if cache is None:
            cache = self._fotos_cosmeticos = {}
        if chave_cache not in cache:
            with Image.open(caminho) as arquivo:
                imagem = arquivo.convert("RGBA")
                imagem.thumbnail(tamanho, getattr(getattr(Image, "Resampling", Image), "LANCZOS"))
                cache[chave_cache] = ImageTk.PhotoImage(imagem, master=self.raiz)
        return cache[chave_cache]

    def _desenhar_moldura_cosmetica(self, canvas, chave, x0, y0, x1, y1):
        """Desenha a prévia do recurso original, quando disponível."""
        dados = COSMETICOS[chave]
        retangulo_arredondado(canvas, x0, y0, x1, y1, 12, fill="#0B1220",
                              outline="#29364C", width=2)
        if dados.get("arquivo"):
            if self._cosmetico_disponivel(chave):
                foto = self._foto_cosmetico(chave, x1-x0-8, y1-y0-8)
                self._imagens_loja_cosmeticos.append(foto)
                canvas.create_image((x0+x1)/2, (y0+y1)/2, image=foto)
            return
        cor = "#718096" if chave == "padrao" else dados["cor"]
        recuo = max(5, min(12, (y1-y0)*.15))
        retangulo_arredondado(canvas, x0+recuo, y0+recuo, x1-recuo, y1-recuo,
                              9, fill="#111C2D", outline=cor, width=2 if chave == "padrao" else 3)
        if chave != "padrao":
            for y in (y0+recuo+4, y1-recuo-4):
                canvas.create_line(x0+recuo+12, y, x0+recuo+30, y, fill=cor, width=2)
                canvas.create_line(x1-recuo-30, y, x1-recuo-12, y, fill=cor, width=2)

    def _montar_loja_cosmeticos(self):
        area = self.area_cosmeticos
        topo = tk.Frame(area, bg=COR_PAGINA)
        topo.pack(fill="x", pady=(0, 14))
        topo.columnconfigure(0, weight=1, uniform="loja_topo")
        topo.columnconfigure(1, weight=1, uniform="loja_topo")
        self._previa_cosmetico = tk.Canvas(topo, bg=COR_PAGINA, height=175, highlightthickness=0)
        self._previa_cosmetico.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self._previa_cosmetico.bind("<Configure>", lambda _e: self._atualizar_loja_cosmeticos())
        info = tk.Frame(topo, bg=COR_PAGINA)
        info.grid(row=0, column=1, sticky="nsew")
        self._nome_cosmetico = tk.Label(info, bg=COR_PAGINA, fg="#FFFFFF", anchor="w", font=self.fonte_principal)
        self._nome_cosmetico.pack(fill="x")
        self._raridade_cosmetico = tk.Label(info, bg=COR_PAGINA, anchor="w", font=self.fonte_negrito)
        self._raridade_cosmetico.pack(fill="x", pady=(4, 4))
        self._descricao_cosmetico = tk.Label(info, bg=COR_PAGINA, fg="#CBD5E1", anchor="w",
                                             justify="left", wraplength=290, font=self.fonte_pequena)
        self._descricao_cosmetico.pack(fill="x")
        preco = tk.Frame(info, bg=COR_PAGINA)
        preco.pack(fill="x", pady=(8, 4))
        self._icone_preco_cosmetico = tk.Label(preco, image=self._icone_moedas_loja, bg=COR_PAGINA)
        self._preco_cosmetico = tk.Label(preco, bg=COR_PAGINA, fg="#FFFFFF", font=self.fonte_negrito)
        self._preco_cosmetico.pack(side="left")
        self._botao_cosmetico = BotaoRedondo(info, self, "", self._acionar_cosmetico, "principal",
                                             fundo=COR_PAGINA, compacto=True,
                                             cores=("#DB2777", "#EC4899", "#BE185D"))
        self._botao_cosmetico.pack(anchor="w", pady=(4, 0))
        self._mensagem_loja_cosmeticos = tk.Label(info, text="", bg=COR_PAGINA, fg="#FCA5A5",
                                                  font=self.fonte_pequena, anchor="w")
        self._mensagem_loja_cosmeticos.pack(fill="x")
        galeria = tk.Frame(area, bg=COR_PAGINA)
        galeria.pack(fill="x")
        tk.Button(galeria, text="‹", command=lambda: self._galeria_cosmeticos.xview_scroll(-1, "units"),
                  bg="#263449", fg="white", bd=0).pack(side="left", fill="y", padx=(0, 4))
        tk.Button(galeria, text="›", command=lambda: self._galeria_cosmeticos.xview_scroll(1, "units"),
                  bg="#263449", fg="white", bd=0).pack(side="right", fill="y", padx=(4, 0))
        self._galeria_cosmeticos = tk.Canvas(galeria, bg=COR_PAGINA, height=145, highlightthickness=0,
                                             xscrollincrement=100)
        self._galeria_cosmeticos.pack(side="left", fill="x", expand=True)
        self._galeria_cosmeticos.bind("<Button-1>", self._clicar_cosmetico)
        self._fonte_nome_cosmetico_galeria = tkfont.Font(root=self.raiz,
            family=self.fonte_pequena.actual("family"), size=9)

    def _clicar_cosmetico(self, evento):
        indice = int(self._galeria_cosmeticos.canvasx(evento.x) // 130)
        chaves = tuple(COSMETICOS)
        if 0 <= indice < len(chaves):
            self._cosmetico_selecionado = chaves[indice]
            self._mensagem_loja_cosmeticos.configure(text="")
            self._atualizar_loja_cosmeticos()

    def _estado_cosmetico(self, chave):
        if not self._cosmetico_disponivel(chave):
            return "Em breve"
        if chave == self.cosmetico_equipado:
            return "Equipado"
        if chave in self.cosmeticos_adquiridos:
            return "Equipar"
        return "Comprar"

    def _atualizar_loja_cosmeticos(self):
        if not hasattr(self, "_galeria_cosmeticos") or not self._galeria_cosmeticos.winfo_exists():
            return
        chave = self._cosmetico_selecionado
        dados = COSMETICOS[chave]
        estado = self._estado_cosmetico(chave)
        self._nome_cosmetico.configure(text=dados["nome"])
        self._raridade_cosmetico.configure(text=dados["raridade"], fg=dados["cor"])
        self._descricao_cosmetico.configure(text=dados["descricao"])
        if dados["preco"]:
            self._icone_preco_cosmetico.pack(side="left", before=self._preco_cosmetico, padx=(0, 4))
            self._preco_cosmetico.configure(text=str(dados["preco"]))
        else:
            self._icone_preco_cosmetico.pack_forget()
            self._preco_cosmetico.configure(text="Grátis")
        self._botao_cosmetico.configure(text=estado, state="disabled" if estado in ("Equipado", "Em breve") else "normal")
        self._imagens_loja_cosmeticos = []
        previa = self._previa_cosmetico
        previa.delete("all")
        self._desenhar_moldura_cosmetica(previa, chave, 2, 2, max(3, previa.winfo_width()-2), 173)
        galeria = self._galeria_cosmeticos
        galeria.delete("all")
        for i, item in enumerate(COSMETICOS):
            x = i * 130
            cor = "#FF4F9A" if item == chave else "#334155"
            retangulo_arredondado(galeria, x+2, 2, x+126, 140, 10, fill="#111827", outline=cor, width=2)
            self._desenhar_moldura_cosmetica(galeria, item, x+9, 9, x+119, 75)
            galeria.create_text(x+64, 88, text=COSMETICOS[item]["nome"], width=118,
                                fill="#FFFFFF", font=self._fonte_nome_cosmetico_galeria)
            estado_item = self._estado_cosmetico(item)
            if estado_item == "Em breve":
                galeria.create_image(x+45, 108, image=self._icone_moedas_loja)
                galeria.create_text(x+60, 108, anchor="w", text=str(COSMETICOS[item]["preco"]),
                                    fill="#FFFFFF", font=self.fonte_pequena)
                galeria.create_text(x+64, 128, text="Em breve", fill="#CBD5E1", font=self.fonte_pequena)
            elif estado_item in ("Equipado", "Equipar"):
                texto = {"Equipado": "Equipado", "Equipar": "Adquirido", "Em breve": "Em breve"}[estado_item]
                galeria.create_text(x+64, 115, text=texto, fill="#A7F3D0" if item == self.cosmetico_equipado else "#CBD5E1",
                                    font=self.fonte_pequena)
            elif COSMETICOS[item]["preco"]:
                galeria.create_image(x+45, 115, image=self._icone_moedas_loja)
                galeria.create_text(x+60, 115, anchor="w", text=str(COSMETICOS[item]["preco"]),
                                    fill="#FFFFFF", font=self.fonte_pequena)
            else:
                galeria.create_text(x+64, 115, text="Grátis", fill="#FFFFFF", font=self.fonte_pequena)
        galeria.configure(scrollregion=(0, 0, len(COSMETICOS)*130, 145))

    def _acionar_cosmetico(self):
        chave = self._cosmetico_selecionado
        estado = self._estado_cosmetico(chave)
        saldo_anterior = self.moedas_vitoria
        adquiridos_anteriores = self.cosmeticos_adquiridos.copy()
        equipado_anterior = self.cosmetico_equipado
        if estado == "Comprar":
            preco = COSMETICOS[chave]["preco"]
            if self.moedas_vitoria < preco:
                self._mensagem_loja_cosmeticos.configure(text="Saldo insuficiente.")
                return
            self.moedas_vitoria -= preco
            self.var_moedas_vitoria.set(str(self.moedas_vitoria))
            self.cosmeticos_adquiridos.add(chave)
        elif estado == "Equipar":
            self.cosmetico_equipado = chave
        else:
            return
        self._mensagem_loja_cosmeticos.configure(text="")
        if self._salvar_config() is False:
            self.moedas_vitoria = saldo_anterior
            self.var_moedas_vitoria.set(str(saldo_anterior))
            self.cosmeticos_adquiridos = adquiridos_anteriores
            self.cosmetico_equipado = equipado_anterior
            self._mensagem_loja_cosmeticos.configure(text="Não foi possível salvar. Tente novamente.")
            self._atualizar_loja_cosmeticos()
            return
        self._atualizar_loja_cosmeticos()
        for nome in self.cartoes_resumo:
            self._desenhar_resumo_robo(nome)

    def _mostrar_jogo(self):
        # Durante a corrida a navegação lateral continua disponível; ao sair da
        # seleção, restaura também a coluna reservada para ela.
        self.raiz.columnconfigure(0, minsize=200)
        self.menu_lateral.grid()
        self.area.permitir_rolagem_horizontal = False
        for chave in tuple(self._popups_navegacao):
            self._fechar_popup_navegacao(chave)
        self._parar_video_menu()
        self.tela_inicio.grid_remove()
        self._tela_selecao_ativa = False
        if hasattr(self, "tela_selecao"):
            self.tela_selecao.grid_remove()
            self._dispor(self._modo)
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
        # O tamanho da fonte segue disponível no pop-up Configurações.
        self.var_tamanho = tk.StringVar(value=self._tamanho_texto_inicial)
        # Ajuda e controles de janela permanecem discretos no canto superior direito.
        self.ajustes = ajustes = ttk.Frame(quadro, style="Pagina.TFrame")
        ajustes.grid(row=0, column=3, rowspan=2, sticky="e")
        ajustes.columnconfigure((0, 1), uniform="controles_janela")
        largura_controle = max(self.fonte_negrito.measure("−"), self.fonte_negrito.measure("×")) + 30
        altura_controle = self.fonte_negrito.metrics("linespace") + 16
        self.botao_minimizar = BotaoRedondo(
            ajustes, self, "−", self.minimizar_app, "neutro", compacto=True,
            largura_minima=largura_controle, altura_minima=altura_controle)
        self.botao_minimizar.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
        self.botao_fechar_jogo = BotaoRedondo(
            ajustes, self, "×", self.fechar_app, "neutro", compacto=True,
            largura_minima=largura_controle, altura_minima=altura_controle)
        self.botao_fechar_jogo.grid(row=0, column=1, padx=(4, 0), sticky="nsew")
        self.botao_ajuda = BotaoRedondo(ajustes, self, "Como jogar (F1)", self.mostrar_ajuda, "neutro",
                                        compacto=True, fundo=COR_PAGINA)
        self.botao_ajuda.grid(row=1, column=0, columnspan=2, sticky="e", pady=(6, 0))
        # Faixa de aviso: fica no topo da página, sempre à vista (antes ficava dentro de um cartão).
        self.mensagem = self._rotulo_redondo(quadro, "tudo", extra=24, tipo="aviso", padx=14, pady=10,
                                             fundo=COR_PAGINA)
        self.mensagem.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        self.mensagem.grid_remove()  # só aparece quando há o que avisar
    def _montar_tela_selecao(self, pai):
        """Tela de seleção com três cards centrados e a lógica existente de jogador."""
        self.tela_selecao = ttk.Frame(pai, style="Selecao.TFrame", padding=7)
        self.tela_selecao.columnconfigure(0, weight=1)
        self.tela_selecao.rowconfigure(1, weight=1)

        cabecalho = ttk.Frame(self.tela_selecao, style="Selecao.TFrame")
        cabecalho.grid(row=0, column=0, sticky="ew", padx=12, pady=(0, 17))
        ttk.Label(cabecalho, text="SELECIONAR PERSONAGEM", style="SelecaoTitulo.TLabel").pack(anchor="w")

        painel_cards = ttk.Frame(self.tela_selecao, style="Selecao.TFrame")
        painel_cards.grid(row=1, column=0, sticky="nsew")
        painel_cards.columnconfigure((0, 1, 2), weight=1, uniform="cards_personagens")
        for coluna in range(3):
            painel_cards.columnconfigure(coluna, minsize=150)
        painel_cards.rowconfigure(0, weight=1, minsize=240)

        self._imagens_personagens_original = {}
        self._imagens_personagens_dimensionadas = {}
        self._estado_hover_selecao = {nome: False for nome in ROBOS}
        self._cores_borda_selecao = {nome: COR_BORDA for nome in ROBOS}
        self._alvos_borda_selecao = {nome: None for nome in ROBOS}
        self._tokens_borda_selecao = {nome: 0 for nome in ROBOS}
        self._after_borda_selecao = {nome: None for nome in ROBOS}
        self.cartoes_selecao = {}

        for coluna, nome in enumerate(ROBOS):
            cartao = tk.Canvas(painel_cards, bg=COR_PAGINA, highlightthickness=0, bd=0,
                               width=1, height=260, takefocus=True, cursor="hand2")
            cartao.grid(row=0, column=coluna, sticky="ns",
                        padx=12,
                        pady=(0, 12))
            cartao.bind("<Configure>", lambda _e, n=nome: self._desenhar_cartao_selecao(n))
            cartao.bind("<Button-1>", lambda _e, n=nome: self._selecionar_robo_selecao(n))
            cartao.bind("<Enter>", lambda _e, n=nome: self._hover_card_selecao(n, True))
            cartao.bind("<Leave>", lambda _e, n=nome: self._hover_card_selecao(n, False))
            cartao.bind("<Return>", lambda _e, n=nome: self._tecla_selecionar_robo(n))
            cartao.bind("<space>", lambda _e, n=nome: self._tecla_selecionar_robo(n))
            cartao.bind("<Destroy>", lambda evento, n=nome:
                        self._cancelar_animacao_borda_selecao(n, evento), add="+")
            self.cartoes_selecao[nome] = cartao
        self.painel_cards_selecao = painel_cards
        painel_cards.bind("<Configure>", self._programar_largura_cards_selecao, add="+")
        self.tela_selecao.bind("<Configure>", self._programar_largura_cards_selecao, add="+")

        self.painel_nome_selecao = CartaoRedondo(
            self.tela_selecao, fill="#172236", borda="#475569", raio=12, fundo="#0B1220")
        self.painel_nome_selecao.configure(width=390, height=151)
        self.painel_nome_selecao.grid(row=2, column=0, sticky="", pady=(10, 5))
        self.tela_selecao.bind("<Configure>", self._ajustar_largura_painel_nome_selecao, add="+")
        conteudo_nome = self.painel_nome_selecao.interno
        conteudo_nome.configure(bg="#172236", width=380, height=141)
        conteudo_nome.pack_propagate(False)
        tk.Label(conteudo_nome, text="PERSONALIZE SEU PERSONAGEM", bg="#172236", fg="#FFFFFF",
                 font=self.fonte_negrito).pack(anchor="w", padx=12, pady=(8, 5))
        linha_nome = tk.Frame(conteudo_nome, bg="#172236")
        linha_nome.pack(fill="x", padx=4)
        linha_nome.columnconfigure(0, weight=1)

        validar_nome = self.raiz.register(lambda valor: len(valor) <= 12)
        self.entrada_nome_selecao = CampoArredondado(
            linha_nome, self, textvariable=self.var_nome_robo, width=24,
            validate="key", validatecommand=(validar_nome, "%P"))
        self.entrada_nome_selecao.configure(bg="#1E293B")
        self.entrada_nome_selecao.moldura.configure(bg="#1E293B")
        self.entrada_nome_selecao.fundo_campo = "#1E293B"
        self.entrada_nome_selecao.cor_foco = "#FF4F9A"
        self.entrada_nome_selecao.configure(height=31)
        self.entrada_nome_selecao.campo.configure(style="Selecao.TEntry")
        self.entrada_nome_selecao._desenhar()
        self.entrada_nome_selecao.grid(row=0, column=0, sticky="ew")
        linha_nome.bind("<Configure>", self._ajustar_largura_campo_nome_selecao, add="+")
        self.entrada_nome_selecao.configure(state="disabled")
        self.placeholder_nome_selecao = tk.Label(
            self.entrada_nome_selecao, text="Nome personalizado...",
            bg=COR_BLOCO, fg=COR_MUDO, font=self.fonte_pequena, cursor="xterm", bd=0)
        self.placeholder_nome_selecao.place(relx=0.04, rely=0.5, anchor="w")
        self.placeholder_nome_selecao.bind(
            "<Button-1>", lambda _e: self.entrada_nome_selecao.campo.focus_set())
        self.entrada_nome_selecao.campo.bind(
            "<FocusIn>", lambda _e: self._atualizar_placeholder_nome_selecao(), add="+")
        self.entrada_nome_selecao.campo.bind(
            "<FocusOut>", lambda _e: self._atualizar_placeholder_nome_selecao(), add="+")
        self._trace_placeholder_nome = self.var_nome_robo.trace_add(
            "write", lambda *_: self._atualizar_placeholder_nome_selecao())
        self.entrada_nome_selecao.campo.bind(
            "<Return>", lambda _e: (self._confirmar_nome_selecao(), "break")[1])
        self.entrada_nome_selecao.campo.bind(
            "<KP_Enter>", lambda _e: (self._confirmar_nome_selecao(), "break")[1])

        self.var_status_selecao = tk.StringVar(master=self.raiz, value="")
        self.rotulo_status_selecao = tk.Label(
            conteudo_nome, textvariable=self.var_status_selecao, bg="#172236", fg="#CBD5E1",
            font=self.fonte_selo, anchor="center", wraplength=350)
        self.var_status_selecao.trace_add("write", lambda *_: self._atualizar_status_selecao())

        botoes_nome = tk.Frame(conteudo_nome, bg="#172236")
        botoes_nome.pack(anchor="center", pady=(4, 0))
        self.botao_cancelar_nome_selecao = BotaoRedondo(
            botoes_nome, self, "VOLTAR", self._cancelar_nome_selecao, "neutro",
            fundo="#172236", compacto=True, largura_minima=165, altura_minima=42, raio=10)
        self.botao_cancelar_nome_selecao.pack(side="left", padx=(0, 5))
        self.botao_confirmar_nome_selecao = BotaoRedondo(
            botoes_nome, self, "CONFIRMAR", self._confirmar_nome_selecao, "neutro",
            fundo="#172236", compacto=True, largura_minima=165, altura_minima=42, raio=10)
        self.botao_confirmar_nome_selecao.pack(side="left", padx=(5, 0))

        linha_semente = ttk.Frame(self.tela_selecao, style="Selecao.TFrame")
        linha_semente.grid(row=3, column=0, sticky="", pady=(3, 8))
        ttk.Label(linha_semente, text="SEMENTE OPCIONAL",
                  style="SelecaoTexto.TLabel").pack(side="left", padx=(0, 8))
        self.entrada_semente_selecao = CampoArredondado(
            linha_semente, self, textvariable=self.var_semente, width=14)
        self.entrada_semente_selecao.pack(side="left")
        self.entrada_semente_selecao.campo.bind(
            "<Return>", lambda _e: (self._confirmar_robo_selecao(), "break")[1])
        self.entrada_semente_selecao.campo.bind(
            "<KP_Enter>", lambda _e: (self._confirmar_robo_selecao(), "break")[1])

        rodape = ttk.Frame(self.tela_selecao, style="Selecao.TFrame")
        rodape.configure(width=680, height=53)
        rodape.grid_propagate(False)
        rodape.grid(row=4, column=0, sticky="", pady=(0, 0))
        self.rodape_selecao = rodape
        self.tela_selecao.bind("<Configure>", self._ajustar_largura_rodape_selecao, add="+")
        rodape.columnconfigure((0, 1), weight=1, uniform="acoes_selecao")
        self.botao_voltar_selecao = BotaoRedondo(
            rodape, self, "VOLTAR", self._voltar_da_selecao, "neutro", fundo="#0B1220",
            altura_minima=45, raio=12)
        self.botao_voltar_selecao.grid(row=0, column=0, sticky="ew", padx=(0, 7))
        self.botao_confirmar_robo_selecao = BotaoRedondo(
            rodape, self, "CONFIRMAR ROBÔ", self._confirmar_robo_selecao, "neutro",
            grande=True, fundo="#0B1220", altura_minima=45, raio=12)
        self.botao_confirmar_robo_selecao.grid(row=0, column=1, sticky="ew", padx=(7, 0))

        self.var_robo.trace_add("write", lambda *_: self._redesenhar_selecao())
        self.tela_selecao.grid_remove()
        self._redesenhar_selecao()

    def _ajustar_largura_campo_nome_selecao(self, evento=None):
        campo = getattr(self, "entrada_nome_selecao", None)
        if campo is None:
            return
        largura = max(1, evento.width if evento is not None else campo.master.winfo_width())
        largura_desejada = max(1, largura - 8)
        campo.grid_configure(padx=max(0, (largura - largura_desejada) // 2))

    def _ajustar_largura_cards_selecao(self, _evento=None):
        self._after_largura_cards_selecao = None
        painel = getattr(self, "painel_cards_selecao", None)
        if painel is None or not painel.winfo_exists():
            return
        caixas = [painel.grid_bbox(coluna, 0) for coluna in range(len(ROBOS))]
        larguras = [caixa[2] - 24 for caixa in caixas if caixa and caixa[2] > 0]
        if len(larguras) != len(ROBOS):
            return
        largura = max(1, min(larguras))
        for cartao in self.cartoes_selecao.values():
            if int(cartao.cget("width")) != largura:
                cartao.configure(width=largura)

    def _programar_largura_cards_selecao(self, _evento=None):
        if getattr(self, "_after_largura_cards_selecao", None) is None:
            self._after_largura_cards_selecao = self.raiz.after_idle(
                self._ajustar_largura_cards_selecao)

    def _ajustar_largura_painel_nome_selecao(self, evento=None):
        painel = getattr(self, "painel_nome_selecao", None)
        if painel is None:
            return
        largura_tela = evento.width if evento is not None else self.tela_selecao.winfo_width()
        largura = min(390, max(260, largura_tela - 40))
        painel.configure(width=largura)
        try:
            self.rotulo_status_selecao.configure(wraplength=max(180, largura - 32))
        except (AttributeError, tk.TclError):
            pass

    def _ajustar_largura_rodape_selecao(self, evento=None):
        rodape = getattr(self, "rodape_selecao", None)
        if rodape is None:
            return
        largura_tela = evento.width if evento is not None else self.tela_selecao.winfo_width()
        rodape.configure(width=min(680, max(240, largura_tela - 28)))

    def _atualizar_placeholder_nome_selecao(self):
        rotulo = getattr(self, "placeholder_nome_selecao", None)
        entrada = getattr(self, "entrada_nome_selecao", None)
        if rotulo is None or entrada is None:
            return
        try:
            mostrar = not self.var_nome_robo.get() and entrada.campo.focus_get() is not entrada.campo
            if mostrar:
                rotulo.place(relx=0.04, rely=0.5, anchor="w")
                rotulo.lift()
            else:
                rotulo.place_forget()
        except tk.TclError:
            pass

    def _atualizar_status_selecao(self):
        rotulo = getattr(self, "rotulo_status_selecao", None)
        if rotulo is None:
            return
        if self.var_status_selecao.get():
            rotulo.pack(fill="x", padx=8, pady=(2, 0))
            rotulo.lift()
        else:
            rotulo.pack_forget()

    def _hover_card_selecao(self, nome, sobre):
        if nome not in self._estado_hover_selecao:
            return
        self._estado_hover_selecao[nome] = sobre
        self._atualizar_borda_card_selecao(nome)

    def _cancelar_animacao_borda_selecao(self, nome, evento=None):
        cartao = self.cartoes_selecao.get(nome)
        if evento is not None and evento.widget is not cartao:
            return
        callback = self._after_borda_selecao.get(nome)
        if callback is not None and cartao is not None:
            try:
                cartao.after_cancel(callback)
            except tk.TclError:
                pass
        self._after_borda_selecao[nome] = None

    def _atualizar_borda_card_selecao(self, nome):
        selecionado = self.var_robo.get() == nome
        alvo = "#FF4F9A" if selecionado or self._estado_hover_selecao[nome] else "#334155"
        if self._alvos_borda_selecao[nome] == alvo:
            return
        self._alvos_borda_selecao[nome] = alvo
        self._cancelar_animacao_borda_selecao(nome)
        token = self._tokens_borda_selecao[nome] + 1
        self._tokens_borda_selecao[nome] = token
        inicio = self._cores_borda_selecao[nome]
        rgb_inicio = tuple(int(inicio[i:i + 2], 16) for i in (1, 3, 5))
        rgb_fim = tuple(int(alvo[i:i + 2], 16) for i in (1, 3, 5))

        def avancar(passo=1):
            if token != self._tokens_borda_selecao[nome]:
                return
            cartao = self.cartoes_selecao.get(nome)
            if cartao is None or not cartao.winfo_exists():
                return
            t = passo / 6
            self._cores_borda_selecao[nome] = "#" + "".join(
                "{:02X}".format(round(a + (b - a) * t))
                for a, b in zip(rgb_inicio, rgb_fim))
            self._desenhar_cartao_selecao(nome)
            if passo < 6:
                self._after_borda_selecao[nome] = cartao.after(
                    18, lambda: avancar(passo + 1))
            else:
                self._cores_borda_selecao[nome] = alvo
                self._after_borda_selecao[nome] = None
                self._desenhar_cartao_selecao(nome)

        avancar()


    def _redesenhar_selecao(self):
        for nome in getattr(self, "cartoes_selecao", {}):
            self._atualizar_borda_card_selecao(nome)
            self._desenhar_cartao_selecao(nome)

    def _imagem_personagem_selecao(self, nome, largura, altura):
        """Preenche a área superior do card sem distorcer a imagem."""
        if nome in self._imagens_personagens_dimensionadas:
            tamanho_anterior, foto = self._imagens_personagens_dimensionadas[nome]
            if tamanho_anterior == (largura, altura):
                return foto
        arquivo = ARQUIVOS_PERSONAGENS_SELECAO[nome]
        caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "assets", "personagens", arquivo)
        if not os.path.isfile(caminho):
            return None
        try:
            from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageTk
            original = self._imagens_personagens_original.get(nome)
            if original is None:
                with Image.open(caminho) as fonte:
                    original = fonte.convert("RGBA")
                self._imagens_personagens_original[nome] = original
            tamanho = (max(1, largura), max(1, altura))
            imagem = ImageOps.fit(original, tamanho, method=Image.Resampling.LANCZOS,
                                  centering=(0.5, 0.5))
            # Arredonda apenas os cantos superiores para coincidir com o card; a base
            # fica quadrada e encosta diretamente na faixa inferior.
            mascara = Image.new("L", tamanho, 0)
            raio = min(18, max(1, min(tamanho) // 4))
            desenho = ImageDraw.Draw(mascara)
            desenho.rounded_rectangle((0, 0, tamanho[0] - 1, tamanho[1] - 1),
                                      radius=raio, fill=255)
            desenho.rectangle((0, raio, tamanho[0] - 1, tamanho[1] - 1), fill=255)
            imagem.putalpha(ImageChops.multiply(imagem.getchannel("A"), mascara))
            foto = ImageTk.PhotoImage(imagem, master=self.raiz)
            self._imagens_personagens_dimensionadas[nome] = (tamanho, foto)
            return foto
        except (ImportError, OSError, tk.TclError):
            return None

    def _desenhar_cartao_selecao(self, nome):
        cartao = getattr(self, "cartoes_selecao", {}).get(nome)
        if cartao is None or not cartao.winfo_exists():
            return
        cartao.delete("all")
        largura, altura = max(1, cartao.winfo_width()), max(1, cartao.winfo_height())
        selecionado = self.var_robo.get() == nome
        fundo = "#111C2D"
        borda = self._cores_borda_selecao.get(nome, "#334155")
        retangulo_arredondado(cartao, 2, 2, largura - 2, altura - 2, 20,
                              fill=fundo, outline="")

        area_imagem_largura = max(1, largura - 6)
        altura_faixa = min(58, max(48, int(altura * .16)))
        topo_faixa = altura - altura_faixa
        area_imagem_altura = max(1, topo_faixa - 3)
        foto = self._imagem_personagem_selecao(
            nome, area_imagem_largura, area_imagem_altura)
        if foto is not None:
            cartao.create_image(3, 3, image=foto, anchor="nw")

        # A faixa opaca é desenhada sobre a imagem e continua com as dimensões atuais.
        retangulo_arredondado(cartao, 3, topo_faixa, largura - 3, altura - 3, 12,
                              fill="#071529", outline="")
        cartao.create_rectangle(3, topo_faixa, largura - 3, topo_faixa + 12,
                                fill="#071529", outline="")

        nome_visual = NOMES_VISUAIS_ROBOS[nome]
        cartao.create_text(largura / 2, topo_faixa + altura_faixa * .38, text=nome_visual,
                           fill="#FFFFFF", font=self.fonte_cartao, anchor="center")
        cartao.create_text(largura / 2, topo_faixa + altura_faixa * .77,
                           text="SELECIONADO" if selecionado else "DISPONÍVEL",
                           fill="#FF4F9A" if selecionado else "#CBD5E1",
                           font=self.fonte_selo, anchor="center")
        retangulo_arredondado(cartao, 2, 2, largura - 2, altura - 2, 20,
                              fill="", outline=borda, width=2)

    def _selecionar_robo_selecao(self, nome):
        if self.partida is not None and not self.partida.finalizada:
            return
        self.nome_personalizado = self._nomes_personalizados.get(nome, "")
        self.var_robo.set(nome)
        self.var_nome_robo.set(self._nomes_personalizados.get(nome, ""))
        self._nome_confirmado_selecao = nome in self._nomes_personalizados
        nome_visual = NOMES_VISUAIS_ROBOS[nome]
        self.var_status_selecao.set("")
        self.painel_nome_selecao.grid()
        self.entrada_nome_selecao.configure(state="normal")
        self.entrada_nome_selecao.campo.focus_set()
        self._atualizar_placeholder_nome_selecao()

    def _tecla_selecionar_robo(self, nome):
        self._selecionar_robo_selecao(nome)
        return "break"

    def _confirmar_nome_selecao(self):
        nome_robo = self.var_robo.get()
        if nome_robo not in ROBOS:
            self.var_status_selecao.set("Selecione um robô antes de confirmar o nome.")
            return
        nome = self.var_nome_robo.get().strip()
        if len(nome) > 12:
            self.var_status_selecao.set("O nome pode ter no máximo 12 caracteres.")
            return
        self._nomes_personalizados[nome_robo] = nome
        self.nome_personalizado = nome
        self._nome_confirmado_selecao = True
        self.var_status_selecao.set("")
        self._redesenhar_selecao()
        self._atualizar_placeholder_nome_selecao()

    def _cancelar_nome_selecao(self):
        nome_robo = self.var_robo.get()
        if nome_robo in ROBOS:
            self.var_nome_robo.set(self._nomes_personalizados.get(nome_robo, ""))
            self.nome_personalizado = self._nomes_personalizados.get(nome_robo, "")
            self._nome_confirmado_selecao = nome_robo in self._nomes_personalizados
            self.var_status_selecao.set("")
        self._atualizar_placeholder_nome_selecao()

    def _confirmar_robo_selecao(self):
        nome_robo = self.var_robo.get()
        if nome_robo not in ROBOS:
            self.var_status_selecao.set("Escolha um robô antes de continuar.")
            return
        digitado = self.var_nome_robo.get().strip()
        nome_salvo = self._nomes_personalizados.get(nome_robo, "")
        if digitado and (not self._nome_confirmado_selecao or digitado != nome_salvo):
            self.var_status_selecao.set("Confirme o nome personalizado ou apague-o para usar o nome padrão.")
            self.painel_nome_selecao.grid()
            return
        if digitado and nome_robo not in self._nomes_personalizados:
            self.var_status_selecao.set("Confirme o nome personalizado antes de iniciar.")
            return
        try:
            self._ler_semente()
        except AcaoInvalida as erro:
            self.var_status_selecao.set(str(erro))
            return
        self.nome_personalizado = nome_salvo
        self.var_nome_robo.set(nome_salvo)
        self._mostrar_jogo()
        self.iniciar()

    def _voltar_da_selecao(self):
        if self._inicio_habilitado:
            self._exibir_tela_inicio()
            return
        self._mostrar_jogo()

    def _abrir_selecao_robo(self):
        if self._tela_selecao_ativa:
            self.tela_selecao.lift()
            return
        if self.partida is not None and not self.partida.finalizada:
            if not self._confirmar_abandono_partida(
                    "Nova corrida", "A corrida em andamento será descartada. Continuar?"):
                return
            self._cancelar_animacao()
            self.partida = None
            self._partida_recompensada = None
            self._recompensa_da_partida = None
            self.nome_personalizado = ""
            self.var_nome_robo.set("")
            self.nome_personalizado = self._nomes_personalizados.get(self.var_robo.get(), "")
            self.var_nome_robo.set(self.nome_personalizado)
        for chave in tuple(self._popups_navegacao):
            self._fechar_popup_navegacao(chave)
        # A seleção ocupa a largura toda, como na composição de referência.
        self.menu_lateral.grid_remove()
        self.raiz.columnconfigure(0, minsize=0)
        self.area.permitir_rolagem_horizontal = False
        self._parar_video_menu()
        self.tela_inicio.grid_remove()
        self._tela_selecao_ativa = True
        for bloco in (self.cabecalho, self.bloco_topo, self.bloco_acoes):
            bloco.grid_remove()
        conteudo = self.area.conteudo
        conteudo.columnconfigure(0, weight=1, uniform="")
        conteudo.columnconfigure(1, weight=0, uniform="", minsize=0)
        conteudo.rowconfigure(0, weight=1)
        for linha in range(1, 4):
            conteudo.rowconfigure(linha, weight=0)
        self.tela_selecao.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=0, pady=12)
        self.area.tela.yview_moveto(0)
        self._programar_largura_cards_selecao()
        self.raiz.after_idle(self.area.ajustar)
        selecionado = self.var_robo.get()
        if selecionado in ROBOS:
            nome_salvo = self._nomes_personalizados.get(selecionado, "")
            if selecionado in self._nomes_personalizados:
                self.nome_personalizado = nome_salvo
                self.var_nome_robo.set(nome_salvo)
            self._nome_confirmado_selecao = (
                selecionado in self._nomes_personalizados
                and self.var_nome_robo.get().strip() == nome_salvo)
            self.painel_nome_selecao.grid()
            self.entrada_nome_selecao.configure(state="normal")
            self.entrada_nome_selecao.campo.focus_set()
            self._atualizar_placeholder_nome_selecao()


    def nome_exibicao(self, nome):
        """Nome mostrado na tela: o apelido do robô do jogador, se houver."""
        if self.partida is not None:
            return self.partida.nome_de(nome)
        if hasattr(self, "var_robo") and nome == self.var_robo.get():
            return self.nome_personalizado or nome
        return nome
    def _montar_resumo_robos(self, pai):
        """Cards de progresso com a identidade visual escura da seleção de personagens."""
        self.resumo_robos = ttk.Frame(pai, style="Pagina.TFrame")
        self.resumo_robos.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        self.resumo_robos.columnconfigure((0, 1, 2), weight=1, uniform="resumo")
        self.posicoes_resumo = {}
        self.barras_resumo = {}
        self.nomes_resumo = {}
        self.cards_resumo = []
        self.cartoes_resumo = {}
        self._hover_resumo = set()
        self._imagens_resumo_originais = {}
        self._imagens_resumo_tk = {}
        self._molduras_resumo_tk = {}
        self._camadas_moldura_externa = {}
        self._itens_resumo = {}
        self._fontes_nomes_resumo = {}
        for i, (nome, cor) in enumerate(ROBOS.items()):
            cartao = tk.Canvas(self.resumo_robos, bg=COR_PAGINA, width=52, height=85,
                               highlightthickness=0, bd=0, takefocus=0)
            cartao.grid(row=0, column=i, sticky="new", padx=5, pady=(11, 0))
            self.cards_resumo.append(cartao)
            self.cartoes_resumo[nome] = cartao
            nome_resumo = tk.StringVar(value=NOMES_VISUAIS_ROBOS.get(nome, nome))
            self.nomes_resumo[nome] = nome_resumo
            pos = tk.StringVar(value="Posição: 0 / 30")
            self.posicoes_resumo[nome] = pos
            self.barras_resumo[nome] = cartao
            cartao.bind("<Configure>", lambda _e, n=nome: self._desenhar_resumo_robo(n))
            cartao.bind("<Enter>", lambda _e, n=nome: self._hover_card_resumo(n, True))
            cartao.bind("<Leave>", lambda _e, n=nome: self._hover_card_resumo(n, False))
            self._desenhar_resumo_robo(nome)
        self.resumo_robos.bind("<Configure>", self._ajustar_dimensoes_cards_resumo, add="+")

    def _ajustar_dimensoes_cards_resumo(self, _evento=None):
        """Distribui os cards horizontalmente, preenchendo o espaço disponível."""
        if not hasattr(self, "cartoes_resumo"):
            return
        largura_pai = max(1, self.resumo_robos.winfo_width())
        largura_card = max(52, (largura_pai - 30) // 3)
        altura_card = 85
        for nome, cartao in self.cartoes_resumo.items():
            if cartao.winfo_exists():
                if int(cartao.cget("width")) != largura_card or int(cartao.cget("height")) != altura_card:
                    cartao.configure(width=largura_card, height=altura_card)

    def _hover_card_resumo(self, nome, ativo):
        if ativo:
            self._hover_resumo.add(nome)
        else:
            self._hover_resumo.discard(nome)
        self._desenhar_resumo_robo(nome)

    def _foto_moldura_card(self, chave, largura, altura):
        """Adapta a borda ao card, preservando cantos e o ornamento central."""
        from PIL import Image, ImageTk
        caminho = self._caminho_cosmetico(chave)
        chave_cache = (chave, largura, altura, os.stat(caminho).st_mtime_ns)
        if chave_cache not in self._molduras_resumo_tk:
            filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
            with Image.open(caminho) as arquivo:
                original = arquivo.convert("RGBA")
                caixa = original.getchannel("A").getbbox()
                if caixa:
                    original = original.crop(caixa)
                escala = altura / original.height
                largura_natural = max(5, round(original.width * escala))
                original = original.resize((largura_natural, altura), filtro)
            cortes = [0, round(largura_natural * .2), round(largura_natural * .35),
                      round(largura_natural * .65), round(largura_natural * .8), largura_natural]
            naturais = [cortes[i+1] - cortes[i] for i in range(5)]
            protegida = naturais[0] + naturais[2] + naturais[4]
            fator = min(1, max(0, (largura - 2) / protegida))
            laterais = [max(1, round(naturais[i] * fator)) for i in (0, 2, 4)]
            restante = largura - sum(laterais)
            larguras = [laterais[0], restante // 2, laterais[1], restante - restante // 2, laterais[2]]
            resultado = Image.new("RGBA", (largura, altura))
            x = 0
            for i, destino in enumerate(larguras):
                if destino > 0 and cortes[i+1] > cortes[i]:
                    parte = original.crop((cortes[i], 0, cortes[i+1], altura))
                    if parte.width != destino:
                        parte = parte.resize((destino, altura), filtro)
                    resultado.paste(parte, (x, 0))
                x += destino
            self._molduras_resumo_tk[chave_cache] = ImageTk.PhotoImage(resultado, master=self.raiz)
        return self._molduras_resumo_tk[chave_cache]

    def _atualizar_moldura_externa(self, nome, canvas, itens, ativa):
        """Posiciona a camada fora do Canvas do card, sem mudar sua geometria."""
        camada = self._camadas_moldura_externa.get(nome)
        if not ativa or not canvas.winfo_ismapped():
            if camada is not None:
                camada.place_forget()
            return
        if camada is None:
            camada = tk.Canvas(self.area.conteudo, bg=COR_PAGINA, bd=0, highlightthickness=0)
            self._camadas_moldura_externa[nome] = camada
        margem_x, margem_y = 4, 6
        largura, altura = canvas.winfo_width(), canvas.winfo_height()
        camada.place(in_=canvas, x=-margem_x, y=-margem_y,
                     width=largura + 2*margem_x, height=altura + 2*margem_y)
        tk.Misc.lift(camada)
        camada.delete("all")

        def copiar(item):
            if canvas.itemcget(item, "state") == "hidden":
                return
            tipo = canvas.type(item)
            coords = [v + (margem_x if i % 2 == 0 else margem_y)
                      for i, v in enumerate(canvas.coords(item))]
            opcoes = {
                "polygon": ("fill", "outline", "width", "smooth", "splinesteps"),
                "line": ("fill", "width", "capstyle", "smooth"),
                "image": ("image", "anchor"),
                "text": ("text", "fill", "font", "anchor", "justify", "width"),
            }.get(tipo)
            if opcoes:
                valores = {op: canvas.itemcget(item, op) for op in opcoes}
                getattr(camada, "create_" + tipo)(*coords, **valores)

        # O trilho superior varia entre os PNGs; não deixe o fundo do card
        # aparecer acima dele, mantendo a imagem da moldura na mesma posição.
        topo_trilho = {"trom": 8, "campeao": 22, "vice_city": 16,
                       "autobots": 13, "glacial": 11}
        topo_fundo = max(margem_y + 2,
                         round(topo_trilho.get(self.cosmetico_equipado, 8)
                               * (altura + 2*margem_y) / 97))
        retangulo_arredondado(camada, margem_x + 2, topo_fundo,
                              margem_x + largura - 2, margem_y + altura - 2, 14,
                              fill=canvas.itemcget(itens["fundo"], "fill"), outline="", width=2)
        foto = self._foto_moldura_card(self.cosmetico_equipado,
                                      largura + 2*margem_x, altura + 2*margem_y)
        camada.create_image((largura + 2*margem_x)/2, (altura + 2*margem_y)/2, image=foto)
        for item in canvas.find_all():
            if item not in (itens["fundo"], itens["moldura"]):
                copiar(item)

    def _desenhar_resumo_robo(self, nome):
        if not hasattr(self, "barras_resumo") or nome not in self.barras_resumo:
            return
        canvas = self.cartoes_resumo[nome]
        largura = max(1, canvas.winfo_width())
        altura = max(40, canvas.winfo_height())
        if largura < 52:
            return
        jogador = (self.partida.jogador if self.partida else
                   self.var_robo.get() if hasattr(self, "var_robo") else None)
        selecionado = nome == jogador
        borda = COR_ROSA_CONFIG if selecionado or nome in self._hover_resumo else "#334155"
        itens = self._itens_resumo.get(nome)
        if itens is None or itens["tamanho"] != (largura, altura):
            from PIL import Image, ImageTk
            canvas.delete("all")
            fundo = retangulo_arredondado(canvas, 2, 2, largura - 2, altura - 2, 14,
                                           fill="#111C2D", outline=borda, width=2)
            moldura_id = canvas.create_image(largura / 2, altura / 2, state="hidden")
            detalhe_superior = canvas.create_line(18, 7, max(18, largura * .32), 7,
                                                 fill=borda, width=2, state="hidden")
            detalhe_inferior = canvas.create_line(largura * .68, altura-7, largura-18, altura-7,
                                                 fill=borda, width=2, state="hidden")
            if nome not in self._imagens_resumo_originais:
                nome_imagem = {"Azul": "Vermelho", "Vermelho": "Azul"}.get(nome, nome)
                caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets",
                                       "personagens", ARQUIVOS_CARROS_PISTA[nome_imagem])
                with Image.open(caminho) as arquivo:
                    self._imagens_resumo_originais[nome] = arquivo.convert("RGBA")
            original = self._imagens_resumo_originais[nome]
            imagem = original.copy()
            filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
            imagem.thumbnail((max(1, int(largura * .43) - 10), 80), filtro)
            foto = ImageTk.PhotoImage(imagem, master=self.raiz)
            self._imagens_resumo_tk[nome] = foto
            centro_imagem = largura * .235
            centro_texto = largura * .72
            imagem_id = canvas.create_image(centro_imagem, altura / 2, image=foto)
            fonte_nome = tkfont.Font(root=self.raiz, family=self.fonte_negrito.actual("family"), weight="bold")
            fonte_voce = tkfont.Font(root=self.raiz, family=self.fonte_selo.actual("family"), weight="bold")
            fonte_pos = tkfont.Font(root=self.raiz, family=self.fonte_pequena.actual("family"))
            self._fontes_nomes_resumo[nome] = fonte_nome
            nome_id = canvas.create_text(centro_texto, 23, anchor="center", fill="#FFFFFF", font=fonte_nome)
            voce_id = canvas.create_text(centro_texto, 48, anchor="center", text="VOCÊ",
                                         fill=COR_ROSA_CONFIG, font=fonte_voce)
            largura_selo = min(largura * .48, max(55, largura * .35))
            selo = retangulo_arredondado(canvas, centro_texto - largura_selo / 2, 57,
                                         centro_texto + largura_selo / 2, 82, 13,
                                         fill="#1E293B", outline="#475569", width=1)
            largura_selo_moldura = min(largura * .34, 78)
            selo_moldura = retangulo_arredondado(canvas, centro_texto - largura_selo_moldura / 2, 55,
                                                  centro_texto + largura_selo_moldura / 2, 78, 11,
                                                  fill="#1E293B", outline="#475569", width=1, state="hidden")
            pos_id = canvas.create_text(centro_texto, 69.5, fill="#F8FAFC", font=fonte_pos)
            itens = {"tamanho": (largura, altura), "fundo": fundo, "nome": nome_id,
                     "voce": voce_id, "pos": pos_id, "fonte_voce": fonte_voce,
                     "fonte_pos": fonte_pos, "largura_selo": largura_selo, "moldura": moldura_id,
                     "detalhes": (detalhe_superior, detalhe_inferior), "carro": imagem_id,
                     "selo": selo, "selo_moldura": selo_moldura,
                     "largura_selo_moldura": largura_selo_moldura}
            self._itens_resumo[nome] = itens
        if selecionado and self.cosmetico_equipado != "padrao":
            borda = COSMETICOS[self.cosmetico_equipado]["cor"]
        for detalhe in itens["detalhes"]:
            canvas.itemconfigure(detalhe, fill=borda,
                                 state="normal" if selecionado and self.cosmetico_equipado in ("neon", "eletrica", "chama") else "hidden")
        moldura_png = bool(selecionado and COSMETICOS[self.cosmetico_equipado].get("arquivo")
                           and self._cosmetico_disponivel(self.cosmetico_equipado))
        if moldura_png:
            foto = self._foto_moldura_card(self.cosmetico_equipado, largura, altura)
            canvas.itemconfigure(itens["moldura"], image=foto, state="normal")
        else:
            canvas.itemconfigure(itens["moldura"], state="hidden")
        canvas.itemconfigure(itens["fundo"], fill="#291326" if selecionado else "#111C2D",
                             outline="" if moldura_png else borda)
        canvas.itemconfigure(itens["selo"], state="hidden" if moldura_png else "normal")
        canvas.itemconfigure(itens["selo_moldura"], state="normal" if moldura_png else "hidden")
        centro_texto = largura * (.74 if moldura_png else .72)
        canvas.coords(itens["nome"], centro_texto, 29 if moldura_png else 23)
        canvas.coords(itens["voce"], centro_texto, 47 if moldura_png else 48)
        canvas.coords(itens["pos"], largura * .72, 66.5 if moldura_png else 69.5)
        if moldura_png:
            from PIL import Image, ImageTk
            chave_carro = (nome, largura, altura)
            cache_carros = getattr(self, "_carros_dentro_moldura", None)
            if cache_carros is None:
                cache_carros = self._carros_dentro_moldura = {}
            if chave_carro not in cache_carros:
                imagem = self._imagens_resumo_originais[nome].copy()
                filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
                imagem.thumbnail((max(1, int(largura * .28)), 58), filtro)
                cache_carros[chave_carro] = ImageTk.PhotoImage(imagem, master=self.raiz)
            canvas.itemconfigure(itens["carro"], image=cache_carros[chave_carro])
            canvas.coords(itens["carro"], largura * .30, altura * .51)
        else:
            canvas.itemconfigure(itens["carro"], image=self._imagens_resumo_tk[nome])
            canvas.coords(itens["carro"], largura * .235, altura / 2)
        nome_visivel = self.nome_exibicao(nome)
        if nome_visivel == nome:
            nome_visivel = NOMES_VISUAIS_ROBOS.get(nome, nome)
        self.nomes_resumo[nome].set(nome_visivel)
        fonte_nome = self._fontes_nomes_resumo[nome]
        tamanho = abs(int(self.fonte_negrito.cget("size")))
        fonte_nome.configure(size=max(1, tamanho))
        limite_nome = (.30 if largura < 170 else .42) if moldura_png else .52
        while (fonte_nome.measure(nome_visivel) > largura * limite_nome - 8
               or fonte_nome.metrics("linespace") > (16 if moldura_png else 23)) and tamanho > 5:
            tamanho -= 1
            fonte_nome.configure(size=tamanho)
        for fonte, base, texto, limite_largura in (
                (itens["fonte_voce"], self.fonte_selo, "VOCÊ", largura * .52 - 8),
                (itens["fonte_pos"], self.fonte_pequena, f"{LINHA_DE_CHEGADA} / {LINHA_DE_CHEGADA}",
                 (itens["largura_selo_moldura"] if moldura_png else itens["largura_selo"]) - 8)):
            tamanho_fonte = max(1, abs(int(base.cget("size"))))
            fonte.configure(size=tamanho_fonte)
            while (fonte.measure(texto) > limite_largura or fonte.metrics("linespace") > (16 if moldura_png else 19)) and tamanho_fonte > 5:
                tamanho_fonte -= 1
                fonte.configure(size=tamanho_fonte)
        canvas.itemconfigure(itens["nome"], text=nome_visivel)
        canvas.itemconfigure(itens["voce"], state="normal" if selecionado else "hidden")
        posicao = self.partida.posicao_de(nome) if self.partida else 0
        canvas.itemconfigure(itens["pos"], text=f"{posicao} / {LINHA_DE_CHEGADA}")
        self._atualizar_moldura_externa(nome, canvas, itens, moldura_png)

    def _montar_pista(self, pai):
        cartao, quadro, _ = self._cartao(pai, "Pista de corrida", "bandeira")
        cartao.grid(row=1, column=0, sticky="ew", pady=(0, 7))
        quadro.columnconfigure(0, weight=1)
        ttk.Label(quadro, text=f"{LINHA_DE_CHEGADA} posições", style="Campo.TLabel").grid(
            row=0, column=0, sticky="e", pady=(0, 8))
        self._carregar_imagem_pista()
        self.pista = tk.Canvas(quadro, bg=COR_CARTAO, highlightthickness=0, width=10)
        self.pista.grid(row=1, column=0, sticky="ew")
        self.pista.bind("<Configure>", self.desenhar_pista)
        self.botao_principal = BotaoRedondo(quadro, self, "", self._clicar_avancar, "principal",
                                            image=self.seta, grande=True)
        self.botao_principal.grid(row=2, column=0, sticky="ew", pady=(6, 3))
        self.botao_nova = BotaoRedondo(quadro, self, "Nova partida",
                                       self.nova_partida, "neutro")
        self.botao_nova.grid(row=3, column=0, sticky="ew")
        self.botao_nova.grid_remove()

    def _carregar_imagem_pista(self):
        """Carrega a arte do tema equipado, usando caminho relativo ao projeto."""
        if self._imagem_pista_original is not None:
            return
        try:
            self._imagem_pista_original = self._imagem_tema_pista(self.tema_equipado)
        except (OSError, ImportError) as erro:
            # Não volta a exibir a pista antiga: o Canvas permanece neutro se o recurso estiver ausente.
            self._imagem_pista_original = False
            print(f"Não foi possível carregar a imagem da pista: {erro}")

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
        self.blocos_painel = {}
        for titulo, (linha, coluna, largura, opcoes) in grade.items():
            bloco, marca = self._bloco(quadro, ROTULOS_PAINEL.get(titulo, titulo), self.campos[titulo],
                                       sub=0.5 * largura, **opcoes)
            bloco.grid(row=linha, column=coluna, columnspan=largura, sticky="nsew",
                       padx=(0 if coluna == 0 else 4, 0 if coluna + largura == 2 else 4), pady=(0, 8))
            self.marcas[titulo] = marca
            self.blocos_painel[titulo] = bloco
        self.faixa_resultado = self._rotulo_redondo(quadro, "dir", extra=24, fill=COR_ERRO, fg=COR_BRANCO,
                                                    font=self.fonte_negrito, padx=14, pady=10)
        self.faixa_resultado.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.faixa_resultado.grid_remove()

    def _dispor_painel_corrida(self, modo):
        """Empilha os dados do resumo em janelas estreitas para evitar corte horizontal."""
        quadro = self.blocos_painel["Rodada"].master
        quadro.columnconfigure((0, 1), weight=0, uniform="")
        if modo == "duas":
            quadro.columnconfigure((0, 1), weight=1, uniform="painel")
            posicoes = {
                "Rodada": (0, 0, 1), "Líder": (0, 1, 1), "Seu robô": (1, 0, 2),
                "Acertos": (2, 0, 1), "Créditos": (2, 1, 1),
                "Equipado": (3, 0, 1), "Semente usada": (3, 1, 1),
            }
        else:
            quadro.columnconfigure(0, weight=1, uniform="painel_estreito")
            posicoes = {nome: (indice, 0, 1) for indice, nome in enumerate(self.blocos_painel)}
        for nome, bloco in self.blocos_painel.items():
            linha, coluna, colunas = posicoes[nome]
            bloco.grid(row=linha, column=coluna, columnspan=colunas, sticky="nsew",
                       padx=(0 if coluna == 0 else 4, 0 if coluna + colunas == 2 else 4), pady=(0, 8))
        faixa_linha = max(linha for linha, _, _ in posicoes.values()) + 1
        self.faixa_resultado.grid_configure(row=faixa_linha, column=0, columnspan=2 if modo == "duas" else 1)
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
        descricao = ttk.Label(quadro, text="Compre benefícios com os créditos da corrida.",
                              style="Campo.TLabel", wraplength=300)
        descricao.grid(row=0, column=0, sticky="w", pady=(0, 10))
        self._rotulos_com_quebra.append((descricao, "dir", 1.0, 0))
        self.botao_loja = BotaoRedondo(quadro, self, "Abrir LOJA", self.abrir_loja, "sucesso")
        self.botao_loja.grid(row=1, column=0, sticky="ew")

    def _imagem_beneficio(self, nome):
        """Carrega cada PNG original uma vez e mantém sua referência para o Tkinter."""
        imagem = self._imagens_beneficio.get(nome)
        if imagem is None:
            from PIL import Image, ImageTk
            arquivo = ARQUIVOS_ICONES_BENEFICIOS[nome]
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "assets", "beneficios", arquivo)
            with Image.open(caminho) as original:
                original = original.convert("RGBA")
                rosa = Image.new("RGBA", original.size, COR_ROSA_LOJA)
                rosa.putalpha(original.getchannel("A"))
            imagem = ImageTk.PhotoImage(rosa, master=self.raiz)
            self._imagens_beneficio[nome] = imagem
        return imagem

    def abrir_loja(self):
        janela_existente = getattr(self, "janela_loja", None)
        if janela_existente is not None and janela_existente.winfo_exists():
            largura = min(720, max(460, janela_existente.winfo_screenwidth() - 32))
            altura = min(710, max(420, janela_existente.winfo_screenheight() - 48))
            x = max(0, (janela_existente.winfo_screenwidth() - largura) // 2)
            y = max(0, (janela_existente.winfo_screenheight() - altura) // 2)
            janela_existente.geometry(f"{largura}x{altura}+{x}+{y}")
            try:
                self._foco_antes_loja = self.raiz.focus_get()
            except tk.TclError:
                self._foco_antes_loja = None
            self._atualizar_desafio_e_beneficios(
                self.partida, self.partida is not None and not self.partida.finalizada)
            self.canvas_loja.yview_moveto(0)
            janela_existente.update_idletasks()
            self._padronizar_alturas_cards_loja()
            self._aplicar_regiao_popup("loja", janela_existente, permitir_oculta=True)
            janela_existente.deiconify()
            janela_existente.lift()
            janela_existente.focus_force()
            self._capturar_posicao_card_pulso()
            return
        try:
            self._foco_antes_loja = self.raiz.focus_get()
        except tk.TclError:
            self._foco_antes_loja = None
        janela = self.janela_loja = tk.Toplevel(self.raiz)
        janela.withdraw()
        sem_bordas(janela)
        janela.bind("<Configure>",
                    lambda evento, w=janela: self._programar_regiao_popup(evento, "loja", w),
                    add="+")
        janela.title("LOJA — SpeedPulse")
        janela.transient(self.raiz)
        janela.configure(bg=COR_PAGINA)
        largura = min(720, max(460, janela.winfo_screenwidth() - 32))
        altura = min(710, max(420, janela.winfo_screenheight() - 48))
        janela.geometry(f"{largura}x{altura}")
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
        largura_canvas_inicial = max(1, largura - 32 - self.barra_loja.winfo_reqwidth())
        quebra_inicial = min(300, max(100, (largura_canvas_inicial - 60) // 2))
        self.conteudo_loja.columnconfigure(0, weight=1, uniform="cards_beneficio")
        self.conteudo_loja.columnconfigure(1, weight=1, uniform="cards_beneficio")
        conteudo_loja = self.conteudo_loja
        descricoes_loja = []
        janela_conteudo = self.canvas_loja.create_window((0, 0), window=conteudo_loja, anchor="nw")
        # O canvas ainda mede 1 px enquanto a Toplevel está retirada. Definir a largura
        # final prevista agora evita que os cards sejam primeiro montados largos e
        # reorganizados quando a janela for mapeada.
        self.canvas_loja.itemconfigure(janela_conteudo, width=largura_canvas_inicial)

        def ajustar_regiao(_evento=None):
            self.canvas_loja.configure(scrollregion=self.canvas_loja.bbox("all"))

        def ajustar_largura(evento):
            self.canvas_loja.itemconfigure(janela_conteudo, width=evento.width)
            self._agendar_padronizacao_altura_loja()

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
        self._descricoes_beneficio = descricoes_loja
        for i, nome in enumerate(CUSTO_BENEFICIO):
            coluna = i % 2
            card = CartaoRedondo(conteudo_loja, fill=COR_FUNDO_CARTAO_LOJA, raio=14, fundo=COR_PAGINA)
            card.grid(row=i // 2, column=coluna, sticky="ew", pady=(0, 7),
                      padx=(0, 6) if coluna == 0 else (6, 0))
            self.cartoes_beneficio[nome] = card
            item = card.interno
            item.columnconfigure(0, weight=1, uniform="conteudo_card_loja")
            item.columnconfigure(1, weight=1, uniform="conteudo_card_loja")
            tk.Label(item, image=self._imagem_beneficio(nome), bg=COR_FUNDO_CARTAO_LOJA, bd=0,
                     highlightthickness=0).grid(row=0, column=0, sticky="w", padx=(10, 4), pady=(6, 0))
            preco = f"{CUSTO_BENEFICIO[nome]} crédito{'s' if CUSTO_BENEFICIO[nome] != 1 else ''}"
            ttk.Label(item, text=preco, style="LojaNegrito.TLabel").grid(
                row=0, column=1, sticky="e", padx=(4, 10), pady=(6, 0))
            ttk.Label(item, text=nome, style="LojaTitulo.TLabel").grid(
                row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(3, 0))
            descricao = ttk.Label(item, text=DESCRICAO_BENEFICIOS[nome], style="LojaCampo.TLabel",
                                  wraplength=quebra_inicial)
            descricao.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(1, 2))
            def ajustar_quebra_descricao(evento, rotulo=descricao):
                quebra = max(100, evento.width)
                if int(rotulo.cget("wraplength")) != quebra:
                    rotulo.configure(wraplength=quebra)

            descricao.bind("<Configure>", ajustar_quebra_descricao, add="+")
            descricoes_loja.append(descricao)
            status = RotuloRedondo(item, self, text="dir", fg=COR_MUDO, font=self.fonte_pequena,
                                   padx=8, pady=3, raio=16, fundo=COR_FUNDO_CARTAO_LOJA)
            status.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=10, pady=(0, 1))

            def ajustar_status(_evento, rotulo=status):
                quebra = max(100, rotulo.winfo_width() - 2 * rotulo.padx)
                if rotulo.quebra != quebra:
                    rotulo.configure(wraplength=quebra)

            status.bind("<Configure>", ajustar_status, add="+")
            btn = BotaoRedondo(item, self, "Comprar",
                               lambda n=nome: self._iniciar_compra_loja(n), "sucesso", compacto=True,
                               fundo=COR_FUNDO_CARTAO_LOJA,
                               cores=("#334155", COR_ROSA_LOJA, COR_ROSA_LOJA), animar_hover=True)
            btn.grid(row=4, column=0, columnspan=2, sticky="ew", padx=10, pady=(2, 5))
            self.status_beneficio[nome], self.botoes_beneficio[nome] = status, btn
            # A descrição de Pulso e os avisos de disponibilidade podem quebrar em
            # mais linhas que os demais. O dimensionador reserva o máximo comum.
        ligar_roda(conteudo_loja)
        BotaoRedondo(corpo, self, "Fechar loja", self._fechar_loja, "neutro",
                     cores=("#334155", COR_ROSA_LOJA, "#0F172A"), animar_hover=True).grid(
            row=1, column=0, sticky="ew", pady=(8, 0))
        janela.protocol("WM_DELETE_WINDOW", self._fechar_loja)
        x = max(0, (janela.winfo_screenwidth() - largura) // 2)
        y = max(0, (janela.winfo_screenheight() - altura) // 2)
        janela.geometry(f"{largura}x{altura}+{x}+{y}")
        self._atualizar_desafio_e_beneficios(
            self.partida, self.partida is not None and not self.partida.finalizada)
        janela.update_idletasks()
        self._padronizar_alturas_cards_loja()
        sem_bordas(janela)
        janela.update_idletasks()
        self._aplicar_regiao_popup("loja", janela, permitir_oculta=True)
        janela.deiconify()
        janela.lift()
        janela.focus_force()
        self._capturar_posicao_card_pulso()

    def _agendar_padronizacao_altura_loja(self):
        """Agrupa eventos de redimensionamento e mantém uma única medição pendente."""
        if self._after_altura_cartoes_loja is not None:
            try:
                self.raiz.after_cancel(self._after_altura_cartoes_loja)
            except tk.TclError:
                pass
        try:
            self._after_altura_cartoes_loja = self.raiz.after_idle(
                self._padronizar_alturas_cards_loja)
        except tk.TclError:
            self._after_altura_cartoes_loja = None

    def _padronizar_alturas_cards_loja(self):
        """Reserva o maior conteúdo possível e fixa a mesma altura nos cinco cards."""
        self._after_altura_cartoes_loja = None
        if not self.cartoes_beneficio or not self.janela_loja:
            return
        try:
            if not self.janela_loja.winfo_exists():
                return
        except tk.TclError:
            return

        try:
            largura_popup = int(self.janela_loja.geometry().split("x", 1)[0])
        except (ValueError, tk.TclError):
            largura_popup = self.janela_loja.winfo_width()
        largura_canvas = max(1, largura_popup - 32 - self.barra_loja.winfo_reqwidth())
        largura_card = max(1, (largura_canvas - 12) // 2)
        quebra_descricao = max(100, largura_card - 30)
        quebra_status = max(100, largura_card - 46)
        for descricao in self._descricoes_beneficio:
            if int(descricao.cget("wraplength")) != quebra_descricao:
                descricao.configure(wraplength=quebra_descricao)

        # Mede os estados plausíveis numa tela Canvas sem geometria gerenciada; assim
        # o texto temporário não aparece nem interfere no layout visível.
        avisos = (
            "Indisponível: já há um benefício equipado para a próxima rodada.",
            "Bloqueado: faltam 3 créditos (você tem 0 créditos).",
            "Bloqueado: ainda não há rodada para rebobinar.",
            "Disponível: você tem créditos suficientes.",
            "Comprado: será aplicado na próxima rodada.",
        )
        altura_status = 1
        medidor = tk.Canvas(self.janela_loja, highlightthickness=0, bd=0)
        try:
            for status in self.status_beneficio.values():
                for aviso in avisos:
                    item = medidor.create_text(0, 0, text=aviso, font=status.fonte,
                                               anchor="nw", width=quebra_status)
                    caixa = medidor.bbox(item)
                    if caixa:
                        altura_status = max(altura_status, caixa[3] - caixa[1] + 2 * status.pady)
                    medidor.delete(item)
        finally:
            medidor.destroy()

        altura_descricao = max((rotulo.winfo_reqheight() for rotulo in self._descricoes_beneficio), default=1)
        for card in self.cartoes_beneficio.values():
            interno = card.interno
            interno.grid_rowconfigure(2, minsize=altura_descricao)
            interno.grid_rowconfigure(3, minsize=altura_status, weight=1)
            card.pack_propagate(True)
            card.configure(height=0)
        self.janela_loja.update_idletasks()
        altura_comum = max((card.winfo_reqheight() for card in self.cartoes_beneficio.values()), default=1)
        for card in self.cartoes_beneficio.values():
            card.configure(height=altura_comum)
            card.pack_propagate(False)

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
                janela.withdraw()
            except tk.TclError:
                pass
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

    def _limpar_mensagem(self):
        """Remove o aviso transitório da corrida e libera seu callback pendente."""
        if self._id_aviso is not None:
            try:
                self.raiz.after_cancel(self._id_aviso)
            except tk.TclError:
                pass
        self._id_aviso = None
        try:
            self.mensagem.grid_remove()
        except tk.TclError:
            pass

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
        if self.var_robo.get() not in ROBOS:
            self.mostrar("Selecione um personagem antes de iniciar a corrida.", erro=True)
            return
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
        self._limpar_mensagem()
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
            self._abrir_selecao_robo()
            return
        if clique and not self.partida.finalizada:
            sons.tocar("clique")
        antes = {r.nome: r.posicao for r in self.partida.robos}
        try:
            relatorio = self.partida.jogar_rodada()
        except AcaoInvalida as erro:
            self.mostrar(str(erro), erro=True)
            return
        # O progresso da rodada já é mostrado nos cartões e na pista; não exibe uma faixa
        # de notificação que empurra o campo da corrida para fora da tela.
        self._limpar_mensagem()
        if relatorio.beneficio == "Turbo":
            sons.tocar("nitro")
        elif relatorio.beneficio == "Foguete":
            sons.tocar("foguete")
        if any(t.nome == self.partida.jogador and t.escudo and t.escudo.startswith("bloqueou")
               for t in relatorio.turnos):
            sons.tocar("escudo")
        if relatorio.resultado:
            posicoes_finais = {robo.nome: robo.posicao for robo in self.partida.robos}
            colocacao = colocacao_final(posicoes_finais, self.partida.jogador)
            self.estatisticas.registrar(relatorio.resultado, relatorio.rodada, colocacao=colocacao)
            if self.estatisticas.vitorias >= 25:
                self.temas_desbloqueados.add("mortal_kombat")
            self._registrar_recompensa_vitoria(self.partida, colocacao)
            self._salvar_config()
            resultado_final = relatorio.resultado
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
            self._agendar_som_do_resultado(resultado_final, atraso)
        self.atualizar()
        if relatorio.resultado:
            # O resultado já está definido e registrado. Exiba o Toplevel diretamente
            # no callback da interface, sem depender de um after que possa ser perdido.
            self._mostrar_popup_resultado(self.partida)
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
        """Coordenada horizontal do marcador; a progressão visual vai da esquerda à chegada."""
        _, x_chegada, x_largada, _ = self._geo[nome]
        progresso = min(max(float(posicao), 0), LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
        return x_largada + (x_chegada - x_largada) * progresso

    def _y_trilho_pista(self, nome):
        """Linha central fixa do trilho cinza de progresso, independente do robô."""
        y_faixa, _, _, raio = self._geo[nome]
        return y_faixa + raio * 1.75

    def _x_carro_pista(self, nome, posicao):
        """Interpola o centro do carro mantendo a imagem entre largada e chegada."""
        _, chegada, largada, _ = self._geo[nome]
        meia_largura = self._larguras_carros[nome] / 2
        progresso = min(max(float(posicao), 0), LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
        return largada + meia_largura + (chegada - largada - 2 * meia_largura) * progresso

    def _imagem_carro_pista(self, nome, altura_maxima, largura_maxima):
        """Redimensiona o PNG completo, inclusive suas margens transparentes."""
        from PIL import Image, ImageTk
        if nome not in self._carros_originais:
            caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets",
                                   "personagens", ARQUIVOS_CARROS_PISTA[nome])
            with Image.open(caminho) as arquivo:
                self._carros_originais[nome] = arquivo.convert("RGBA")
        original = self._carros_originais[nome]
        escala = min(altura_maxima / original.height, largura_maxima / original.width)
        tamanho = (max(1, round(original.width * escala)),
                   max(1, round(original.height * escala)))
        if nome not in self._carros_tk or self._carros_tk[nome][0] != tamanho:
            filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
            foto = ImageTk.PhotoImage(original.resize(tamanho, filtro), master=self.raiz)
            self._carros_tk[nome] = (tamanho, foto)
        self._larguras_carros[nome] = tamanho[0]
        return self._carros_tk[nome][1]

    def _deslocar(self, tag, dx):
        """Move horizontalmente todas as peças associadas ao robô."""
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
                _, _, x_largada, _ = self._geo[nome]
                y_trilho = self._y_trilho_pista(nome)
                x = self._x_pista(nome, posicao)
                self._deslocar(f"robo_{nome}", self._x_carro_pista(nome, posicao)
                               - self._x_carro_pista(nome, self._anim[nome]))
                self.pista.coords(f"barra_{nome}", x_largada, y_trilho, x, y_trilho)
                self.pista.itemconfigure(f"barra_{nome}", state="normal" if x > x_largada else "hidden")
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
            y, _, _, raio = self._geo[t.nome]
            x = self._x_pista(t.nome, t.depois)
            for _ in range(10):
                px = x + random.uniform(-2.5, 2.5) * raio
                py = y + random.uniform(-1.6, 1.6) * raio
                r = random.uniform(0.2, 0.45) * raio
                forma = c.create_oval if random.random() < 0.5 else c.create_rectangle
                forma(px - r, py - r, px + r, py + r, fill=random.choice(cores), outline="", tags=tag)
        self.raiz.after(DURACAO_PARTICULAS_MS, self._apagar_particulas, tag)

    def _apagar_particulas(self, tag):
        try:
            self.pista.delete(tag)
        except tk.TclError:
            pass

    def _marcar_eventos(self, c, y, x_largada, x_chegada, raio, turnos):
        """Marcadores compactos junto à faixa, na posição horizontal do evento."""
        s = max(3, int(raio * 0.28))
        lado = -1
        for t in turnos:
            x = x_largada + (x_chegada - x_largada) * min(t.depois, LINHA_DE_CHEGADA) / LINHA_DE_CHEGADA
            marcador_y = y + lado * raio * 1.7
            lado *= -1
            if t.bonus_turbo or t.evento_efetivo in TURBOS:
                c.create_polygon(x - s, marcador_y + s, x + s, marcador_y + s, x, marcador_y - s,
                                 fill=COR_ACERTO_TEXTO, outline="")
            elif t.evento_efetivo in OBSTACULOS:
                c.create_polygon(x, marcador_y - s, x + s, marcador_y, x, marcador_y + s,
                                 x - s, marcador_y, fill=CORES_RESULTADO_TEXTO["Derrota"], outline="")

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
        """Encerra o estado temporário e abre a tela atual de escolha de personagem."""
        if self.dialogo is not None:
            return
        self._ocultar_popup_resultado()
        if self.partida is not None and not self.partida.finalizada:
            if not self._confirmar_abandono_partida(
                    "Nova partida", "A corrida em andamento será descartada. Continuar?"):
                return
        self._cancelar_animacao()
        self.partida = None
        self._partida_recompensada = None
        self._recompensa_da_partida = None
        self.nome_personalizado = ""
        self.var_robo.set("")
        self.var_nome_robo.set("")
        self._nome_confirmado_selecao = False
        self.atualizar()
        self._abrir_selecao_robo()

    def zerar_estatisticas(self):
        janela_existente = self._popup_zerar_estatisticas
        if janela_existente is not None and janela_existente.winfo_exists():
            janela_existente.deiconify()
            janela_existente.lift()
            janela_existente.focus_force()
            return

        # A confirmação pertence ao pop-up de Estatísticas, não à raiz que fica
        # atrás dele. Assim o Windows a empilha no lugar certo e o grab não captura
        # cliques enquanto a janela está oculta atrás do pop-up.
        pai = self.botao_zerar.winfo_toplevel()
        if not pai.winfo_viewable():
            pai = self.raiz
        janela = tk.Toplevel(pai)
        janela.withdraw()
        self._popup_zerar_estatisticas = janela
        janela.title("Confirmar limpeza das estatísticas")
        janela.transient(pai)
        janela.configure(bg=COR_PAGINA)
        janela.resizable(False, False)
        sem_bordas(janela)

        quadro = ttk.Frame(janela, style="Pagina.TFrame", padding=20)
        quadro.pack(fill="both", expand=True)
        ttk.Label(quadro, text="Zerar estatísticas", style="Titulo.TLabel").pack(
            anchor="w", pady=(0, 10))
        ttk.Label(
            quadro,
            text="Tem certeza de que deseja zerar todas as estatísticas? Esta ação não poderá ser desfeita.",
            style="Campo.TLabel", wraplength=420).pack(anchor="w", pady=(0, 18))
        botoes = ttk.Frame(quadro, style="Pagina.TFrame")
        botoes.pack(fill="x")
        estado = {"fechado": False}

        def fechar(confirmar=False):
            if estado["fechado"]:
                return
            estado["fechado"] = True
            try:
                captura = janela.grab_current()
                if captura is not None and captura.winfo_toplevel() is janela:
                    captura.grab_release()
            except tk.TclError:
                pass
            try:
                janela.destroy()
            except tk.TclError:
                pass
            if self._popup_zerar_estatisticas is janela:
                self._popup_zerar_estatisticas = None
            try:
                if pai.winfo_exists() and pai.winfo_viewable():
                    pai.lift()
                    pai.focus_force()
            except tk.TclError:
                pass
            if confirmar:
                self.estatisticas.zerar()
                self._salvar_config()
                self.atualizar()

        BotaoRedondo(botoes, self, "Confirmar", lambda: fechar(True), "principal",
                     cores=("#FF4F9A", "#FF78B4", "#E83D86"), animar_hover=True).pack(
                         side="right", padx=(8, 0))
        BotaoRedondo(botoes, self, "Cancelar", fechar, "neutro").pack(side="right")
        janela.bind("<Escape>", lambda _evento: fechar())
        janela.protocol("WM_DELETE_WINDOW", fechar)
        janela.update_idletasks()
        descida = max(0, (pai.winfo_height() - janela.winfo_reqheight()) // 2)
        posicionar(janela, pai, descida=descida)
        janela.deiconify()
        janela.lift()
        janela.focus_force()
        janela.grab_set()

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

    def _confirmar_abandono_partida(self, titulo, texto):
        return (not self.confirmar_saida_partida) or self.confirmar(titulo, texto)

    def pedir_caminho(self, extensao, nome_inicial):
        caminho = filedialog.asksaveasfilename(
            parent=self.raiz,
            title="Salvar arquivo",
            initialdir=os.getcwd(),
            initialfile=nome_inicial,
            defaultextension=extensao,
            filetypes=((f"Arquivo {extensao.upper()}", f"*{extensao}"), ("Todos os arquivos", "*.*")),
            confirmoverwrite=True,
        )
        if not caminho:
            return ""
        if not caminho.lower().endswith(extensao.lower()):
            caminho += extensao
        return caminho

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
            self.botao_nova.grid()
        else:
            self.botao_principal.configure(
                text="Iniciar corrida (Enter)" if p is None else "Avançar rodada (Enter)",
                image=self.seta, state="normal")
            self.botao_nova.grid_remove()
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
        nomes = list(ROBOS)
        p = self.partida
        largura = max(c.winfo_width(), 320)
        imagem = self._imagem_pista_original
        if imagem:
            proporcao = imagem.height / imagem.width
            altura = max(1, round(largura * proporcao))
            if self._tamanho_imagem_pista != (largura, altura):
                from PIL import Image, ImageTk
                filtro = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
                redimensionada = imagem.resize((largura, altura), filtro)
                self._imagem_pista_tk = ImageTk.PhotoImage(redimensionada, master=self.raiz)
                self._tamanho_imagem_pista = (largura, altura)
            c.create_image(0, 0, image=self._imagem_pista_tk, anchor="nw", tags="pista_fundo")
        else:
            altura = max(c.winfo_height(), largura)
            c.configure(bg="#111C2D")
        if self._altura_pista != altura:
            self._altura_pista = altura
            c.configure(height=altura)
            self.raiz.after_idle(self.area.ajustar)

        # Após a rotação, as três faixas percorrem a imagem horizontalmente e a chegada
        # fica no lado direito, alinhada à marca quadriculada da própria arte.
        y_faixas = (0.161, 0.50, 0.839)
        x_largada, x_chegada = largura * 0.035, largura * 0.795
        raio = max(13, int(min(largura, altura) * 0.022))
        # O que aconteceu em rodadas anteriores vira marcadores discretos junto à faixa.
        ultimo = p.relatorios[-1] if p is not None and p.relatorios else None
        etiquetas = {t.nome: self._etiqueta_turno(t) for t in ultimo.turnos} if ultimo else {}
        rodadas = [] if p is None else (p.relatorios[:-1] if self._anim is not None else p.relatorios)
        for indice, nome in enumerate(nomes):
            y = altura * y_faixas[indice]
            self._geo[nome] = (y, x_chegada, x_largada, raio)
            # Progresso vem do estado real, mas é desenhado como deslocamento vertical.
            posicao = p.posicao_de(nome) if p else 0
            if self._anim is not None and nome in self._anim:
                posicao = self._anim[nome]  # durante a animação, a posição é decimal
            x = self._x_pista(nome, posicao)
            trilho_y = self._y_trilho_pista(nome)
            c.create_line(x_largada, trilho_y, x_chegada, trilho_y, fill=COR_TRILHO_BORDA,
                          width=max(5, int(raio * 0.28)), capstyle="round", tags=f"trilho_{nome}")
            c.create_line(x_largada, trilho_y, x, trilho_y, fill=ROBOS[nome],
                          width=max(3, int(raio * 0.16)), capstyle="round", tags=f"barra_{nome}",
                          state="normal" if x > x_largada else "hidden")
            for marca in range(5, LINHA_DE_CHEGADA, 5):
                xm = x_largada + (x_chegada - x_largada) * marca / LINHA_DE_CHEGADA
                c.create_line(xm, trilho_y - raio * 0.35, xm, trilho_y + raio * 0.35,
                              fill=COR_LINHA_SUAVE, width=1)
            self._marcar_eventos(c, y, x_largada, x_chegada, raio,
                                 [t for r in rodadas for t in r.turnos if t.nome == nome])
            altura_anterior = min(raio * 2.4 * 1.4, 2 * (raio * 1.4 - 1),
                                  2 * (altura * 0.161 - 2))
            altura_carro = min(altura_anterior * 1.3, 2 * (altura * 0.161 - 2))
            foto = self._imagem_carro_pista(nome, altura_carro,
                                            (x_chegada - x_largada) * 0.35 * 1.3)
            c.create_image(self._x_carro_pista(nome, posicao), y, image=foto,
                           tags=f"robo_{nome}")

    # ----- ajuda, atalhos e persistência -----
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

        identificador = []

        def tocar():
            if identificador:
                self._after_sons_resultado.discard(identificador[0])
            try:
                if self.raiz.winfo_exists() and self.partida is partida:
                    sons.tocar(nome)
            except tk.TclError:
                pass

        try:
            agendamento = self.raiz.after(atraso, tocar)
            identificador.append(agendamento)
            self._after_sons_resultado.add(agendamento)
        except tk.TclError:
            pass

    def _ao_mudar_tamanho(self):
        self.aplicar_tamanho(self.var_tamanho.get())
        self._salvar_config()

    def _ao_mudar_tamanho_config(self):
        self.var_tamanho.set(self.var_tamanho_config.get())
        self._ao_mudar_tamanho()

    def _agendar_salvar_config(self):
        if not self._persistir:
            return
        if self._after_salvar_config is not None:
            try:
                self.raiz.after_cancel(self._after_salvar_config)
            except tk.TclError:
                pass
        self._after_salvar_config = self.raiz.after(250, self._salvar_config)

    def _salvar_config(self):
        if self._persistir:
            if self._after_salvar_config is not None:
                try:
                    self.raiz.after_cancel(self._after_salvar_config)
                except tk.TclError:
                    pass
                self._after_salvar_config = None
            self._dados_config.update({
                "tamanho_texto": self.var_tamanho.get(),
                "audio_ativo": self.audio_ativo,
                "volume_musica": self.volume_musica,
                "volume_efeitos": self.volume_efeitos,
                "modo_exibicao": self.modo_exibicao,
                "animacoes_menu": self.animacoes_menu,
                "confirmar_saida_partida": self.confirmar_saida_partida,
                "moedas_vitoria": self.moedas_vitoria,
                "cosmeticos_adquiridos": sorted(self.cosmeticos_adquiridos),
                "cosmetico_equipado": self.cosmetico_equipado,
                "temas_desbloqueados": sorted(self.temas_desbloqueados),
                "tema_equipado": self.tema_equipado,
                "estatisticas": self.estatisticas.para_dict(),
            })
            return persistencia.salvar(self._dados_config)
        return True

    def minimizar_app(self):
        """Minimiza também a janela sem decoração, que Tk não iconifica diretamente no Windows."""
        if os.name == "nt":
            try:
                import ctypes
                hwnd = self.raiz.winfo_id()
                hwnd = ctypes.windll.user32.GetAncestor(hwnd, 2) or hwnd
                ctypes.windll.user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
                return
            except (AttributeError, OSError, tk.TclError):
                pass
        self.raiz.iconify()

    def fechar_app(self):
        self._cancelar_animacao()
        for agendamento in tuple(self._after_sons_resultado):
            try:
                self.raiz.after_cancel(agendamento)
            except tk.TclError:
                pass
        self._after_sons_resultado.clear()
        self._salvar_config()
        self._parar_video_menu()
        self._video_menu_photo = None
        self._video_menu_photo_size = None
        self.raiz.destroy()
