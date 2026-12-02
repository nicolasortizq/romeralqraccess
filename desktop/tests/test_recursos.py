"""Tests for recursos.ruta_recurso(), which finds bundled files (the window
icon) both in a source install and inside the PyInstaller .exe."""
import sys
from pathlib import Path

import recursos

DESKTOP_DIR = Path(__file__).resolve().parent.parent


def test_source_install_resolves_next_to_the_code(monkeypatch):
    monkeypatch.delattr(sys, 'frozen', raising=False)
    assert recursos.ruta_recurso('assets/romeral.ico') == DESKTOP_DIR / 'assets' / 'romeral.ico'


def test_frozen_exe_resolves_inside_the_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, '_MEIPASS', str(tmp_path), raising=False)
    assert recursos.ruta_recurso('assets/romeral.ico') == tmp_path / 'assets' / 'romeral.ico'


def test_icon_file_exists_in_the_repo(monkeypatch):
    monkeypatch.delattr(sys, 'frozen', raising=False)
    assert recursos.ruta_recurso('assets/romeral.ico').is_file()


def test_spec_bundles_the_icon_for_the_window():
    # The .exe file icon (EXE icon=) does not ship the .ico inside the
    # bundle; the Tkinter window needs it as a data file too.
    spec = (DESKTOP_DIR / 'romeral.spec').read_text(encoding='utf-8')
    assert "('assets/romeral.ico', 'assets')" in spec
