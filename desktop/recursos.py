"""Locate files shipped with the app (for now, the window icon).

Side-effect-free on purpose, so tests can import it without romeral.py.
"""
import sys
from pathlib import Path


def ruta_recurso(relativa):
    """Return the absolute path of a bundled file.

    Inside the PyInstaller .exe, data files live under sys._MEIPASS (the
    `_internal` folder of the --onedir build), not next to the code.
    """
    if getattr(sys, 'frozen', False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    return base / relativa
