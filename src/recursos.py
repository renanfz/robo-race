"""Localização dos recursos incluídos no projeto ou no pacote PyInstaller."""
import os
import sys

RAIZ_RECURSOS = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def caminho_recurso(*partes):
    return os.path.join(RAIZ_RECURSOS, *partes)
