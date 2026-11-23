"""Áudio do RoboRace com pygame.mixer (funciona com pygame-ce; o import continua sendo «pygame»).

Tudo o que toca passa por aqui, então a regra de cada som fica num lugar só:

  efeito    arquivo                     quando toca (quem chama está em interface.py)
  vitoria   sons/you_win.mp3            o jogador venceu a corrida
  derrota   sons/game_over.mp3          um robô do computador venceu a corrida
  acerto    sons/correct_question.mp3   acertou o desafio que vale crédito
  clique    sons/click.mp3              clicou em «Avançar rodada»
  cash      sons/cash.mp3               compra concluída na loja
  escudo    sons/Rinnetensei_audio.mp3  Escudo bloqueia um obstáculo
  nitro     sons/NitroSound.mp3         Nitro comprado é usado na rodada
  foguete   sons/fogueteSound.mp3       Foguete comprado é usado na rodada
  música    sons/musica_corrida.mp3     em loop, só enquanto a corrida está em andamento

A música usa pygame.mixer.music (um fluxo próprio, separado dos canais dos efeitos), então ela
nunca ocupa o lugar de um efeito e nunca existem duas cópias tocando ao mesmo tempo.

Se o pygame não estiver instalado, se não houver placa de som ou se um arquivo faltar, o jogo
abre normalmente, só sem aquele som. O motivo aparece uma vez no terminal.
"""
import os
import sys
import math

# Sem isso, o pygame escreve um banner de apresentação no terminal a cada execução.
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons")
EFEITOS = {
    "vitoria": "you_win.mp3",
    "derrota": "game_over.mp3",
    "acerto": "correct_question.mp3",
    "clique": "click.mp3",
    "cash": "cash.mp3",
    "escudo": "Rinnetensei_audio.mp3",
    "nitro": "NitroSound.mp3",
    "foguete": "fogueteSound.mp3",
}
MUSICA = "musica_corrida.mp3"
VOLUME_MUSICA = 0.15   # bem abaixo dos efeitos (que tocam no volume do arquivo)
VOLUME_EFEITOS = 1.0

_pg = None           # módulo pygame, ou None se não carregou
_efeitos = {}        # nome -> pygame.mixer.Sound
_caminho_musica = None
_iniciado = False
_ativo = True
_volume_musica = VOLUME_MUSICA
_volume_efeitos = VOLUME_EFEITOS


def _aviso(texto):
    print(f"[sons] {texto}", file=sys.stderr)


def _mixer_pronto():
    return _pg is not None and _pg.mixer.get_init() is not None


def iniciar():
    """Liga o mixer e carrega os arquivos. Pode ser chamada mais de uma vez: só age na primeira."""
    global _pg, _caminho_musica, _iniciado
    if _iniciado:
        return
    _iniciado = True
    _efeitos.clear()
    _caminho_musica = None
    try:
        import pygame
        if pygame.mixer.get_init() is None:
            pygame.mixer.pre_init(44100, -16, 2, 512)  # buffer pequeno: o clique responde rápido
            pygame.mixer.init()
        _pg = pygame
    except Exception as erro:  # pygame ausente ou sem dispositivo de áudio
        _aviso(f"sem som: {erro}. Instale com «pip install pygame-ce».")
        return
    for nome, arquivo in EFEITOS.items():
        caminho = os.path.join(PASTA, arquivo)
        try:
            som = _pg.mixer.Sound(caminho)
            som.set_volume(_volume_efeitos)
            _efeitos[nome] = som
        except (_pg.error, OSError) as erro:
            _aviso(f"não consegui abrir {caminho}: {erro}")
    caminho = os.path.join(PASTA, MUSICA)
    try:
        _pg.mixer.music.load(caminho)  # só para validar o arquivo; o loop recarrega ao começar
        _caminho_musica = caminho
    except (_pg.error, OSError) as erro:
        _aviso(f"não consegui abrir {caminho}: {erro}")


def esta_ativo():
    return _ativo


def _normalizar_volume(volume):
    try:
        valor = float(volume)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(valor):
        return 0.0
    return min(1.0, max(0.0, valor))


def definir_volume_musica(volume):
    """Atualiza o volume da música sem alterar o estado de mudo nem reiniciar a faixa."""
    global _volume_musica
    _volume_musica = _normalizar_volume(volume)
    if _mixer_pronto():
        try:
            _pg.mixer.music.set_volume(_volume_musica)
        except _pg.error:
            pass


def definir_volume_efeitos(volume):
    """Atualiza o volume dos efeitos carregados e aplica-o também aos próximos sons."""
    global _volume_efeitos
    _volume_efeitos = _normalizar_volume(volume)
    for som in _efeitos.values():
        try:
            som.set_volume(_volume_efeitos)
        except (_pg.error, AttributeError):
            pass


def volume_musica():
    return _volume_musica


def volume_efeitos():
    return _volume_efeitos


def definir_ativo(ativo):
    """Liga ou desliga todo o áudio. Ao desligar, tudo o que está tocando para na hora."""
    global _ativo
    _ativo = bool(ativo)
    if not _ativo:
        _parar_tudo()


def _parar_tudo():
    if not _mixer_pronto():
        return
    try:
        _pg.mixer.music.stop()
        _pg.mixer.stop()  # todos os canais dos efeitos
    except _pg.error:
        pass


def tocar(nome):
    """Toca um efeito, se o áudio estiver ligado. Devolve True se mandou tocar.

    Se o mesmo efeito já estiver tocando, ele recomeça em vez de se sobrepor a si mesmo."""
    som = _efeitos.get(nome)
    if not _ativo or som is None or not _mixer_pronto():
        return False
    try:
        som.stop()
        return som.play() is not None
    except _pg.error as erro:
        _aviso(f"não consegui tocar «{nome}»: {erro}")
        return False


def musica(tocando):
    """Mantém a música de fundo de acordo com o estado da corrida (pode ser chamada à vontade).

    tocando=True: começa em loop, se ainda não estiver tocando. tocando=False: para."""
    if _caminho_musica is None or not _mixer_pronto():
        return
    try:
        ocupado = _pg.mixer.music.get_busy()
        if tocando and _ativo:
            if not ocupado:
                _pg.mixer.music.load(_caminho_musica)
                _pg.mixer.music.set_volume(_volume_musica)
                _pg.mixer.music.play(loops=-1)
        elif ocupado:
            _pg.mixer.music.stop()
    except _pg.error as erro:
        _aviso(f"problema com a música de fundo: {erro}")


def musica_tocando():
    return _mixer_pronto() and bool(_pg.mixer.music.get_busy())


def efeitos_tocando():
    """Nomes dos efeitos que estão soando agora (usado pelos testes)."""
    if not _mixer_pronto():
        return set()
    return {nome for nome, som in _efeitos.items() if som.get_num_channels() > 0}


def encerrar():
    """Para tudo e desliga o mixer (chamada ao fechar o jogo)."""
    global _caminho_musica, _iniciado
    _parar_tudo()
    _efeitos.clear()  # os Sound ficam inválidos quando o mixer é desligado
    _caminho_musica = None
    if _mixer_pronto():
        try:
            _pg.mixer.quit()
        except _pg.error:
            pass
    _iniciado = False
