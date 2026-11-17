"""Suporte às janelas sem decoração nativa do RoboRace."""
import tkinter as tk


def sem_bordas(janela):
    """Remove a decoração do Windows sem alterar a geometria do conteúdo Tk."""
    janela.overrideredirect(True)
    _ligar_controles(janela)
    return janela


def _ligar_controles(widget):
    for sequencia, callback in (("<Alt-ButtonPress-1>", _iniciar_movimento),
                                ("<Alt-B1-Motion>", _mover),
                                ("<Alt-ButtonPress-3>", _iniciar_redimensionamento),
                                ("<Alt-B3-Motion>", _redimensionar)):
        widget.bind(sequencia, callback, add="+")
    for filho in widget.winfo_children():
        _ligar_controles(filho)


def _iniciar_movimento(evento):
    janela = evento.widget.winfo_toplevel()
    janela._arrastar_janela = (evento.x_root - janela.winfo_rootx(),
                               evento.y_root - janela.winfo_rooty())


def _mover(evento):
    janela = evento.widget.winfo_toplevel()
    deslocamento = getattr(janela, "_arrastar_janela", None)
    if deslocamento is None:
        return
    x = max(0, min(evento.x_root - deslocamento[0], janela.winfo_screenwidth() - janela.winfo_width()))
    y = max(0, min(evento.y_root - deslocamento[1], janela.winfo_screenheight() - janela.winfo_height()))
    janela.geometry(f"+{x}+{y}")


def _iniciar_redimensionamento(evento):
    janela = evento.widget.winfo_toplevel()
    janela._redimensionar_janela = (evento.x_root, evento.y_root,
                                    janela.winfo_width(), janela.winfo_height())


def _redimensionar(evento):
    janela = evento.widget.winfo_toplevel()
    inicio = getattr(janela, "_redimensionar_janela", None)
    if inicio is None:
        return
    dx, dy = evento.x_root - inicio[0], evento.y_root - inicio[1]
    minw, minh = janela.minsize()
    largura = max(int(minw), inicio[2] + dx)
    altura = max(int(minh), inicio[3] + dy)
    largura = min(largura, janela.winfo_screenwidth() - janela.winfo_rootx())
    altura = min(altura, janela.winfo_screenheight() - janela.winfo_rooty())
    janela.geometry(f"{largura}x{altura}")
