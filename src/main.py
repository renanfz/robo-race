"""SpeedPulse — execute com:  python main.py"""
import sys
import tkinter as tk
from pathlib import Path
from recursos import RAIZ_RECURSOS

import sons
from interface import RoboRaceApp


def ativar_dpi_no_windows():
    """Sem isso, o Windows amplia a janela e o texto fica borrado em telas de 125% ou 150%."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def configurar_icone(raiz):
    """Aplica o ícone da aplicação e mantém a imagem disponível ao Tk."""
    pasta_assets = Path(RAIZ_RECURSOS) / "assets"
    try:
        imagem = tk.PhotoImage(master=raiz, file=str(pasta_assets / "icone_speedpulse.png"))
        raiz.iconphoto(True, imagem)
        raiz._icone_speedpulse = imagem
    except (OSError, tk.TclError):
        pass
    if sys.platform == "win32":
        try:
            raiz.iconbitmap(str(pasta_assets / "icone_speedpulse.ico"))
        except (OSError, tk.TclError):
            pass


def main():
    ativar_dpi_no_windows()
    sons.iniciar()
    raiz = tk.Tk()
    raiz.withdraw()
    configurar_icone(raiz)
    RoboRaceApp(raiz, persistir=True, iniciar_maximizada=True, mostrar_inicio=True)  # tela pronta antes de exibi-la
    raiz.deiconify()
    raiz.mainloop()
    sons.encerrar()


if __name__ == "__main__":
    main()
