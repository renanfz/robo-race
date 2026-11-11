"""RoboRace — execute com: python -m src.main ou diretamente este arquivo."""
import sys
import tkinter as tk
from pathlib import Path

if __package__:
    from .interface import RoboRaceApp
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.interface import RoboRaceApp


def ativar_dpi_no_windows():
    """Sem isso, o Windows amplia a janela e o texto fica borrado em telas de 125% ou 150%."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main():
    ativar_dpi_no_windows()
    raiz = tk.Tk()
    RoboRaceApp(raiz, persistir=True)  # guarda estatísticas e tamanho do texto em ~/.roborace
    raiz.mainloop()


if __name__ == "__main__":
    main()
