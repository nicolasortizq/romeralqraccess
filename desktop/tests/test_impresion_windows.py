import subprocess
from types import SimpleNamespace

import pytest

import impresion_windows
from impresion_windows import preparar_impresora_en_paralelo


@pytest.fixture(autouse=True)
def reset_cache():
    impresion_windows._IMPRESORAS_CACHE.update(nombres=None, hasta=0.0)
    yield
    impresion_windows._IMPRESORAS_CACHE.update(nombres=None, hasta=0.0)


def fake_run(stdout='POS-80\n', returncode=0, captured=None):
    def run(*args, **kwargs):
        if captured is not None:
            captured.update(kwargs)
        return SimpleNamespace(stdout=stdout, stderr='', returncode=returncode)
    return run


def test_preparar_fills_printer_cache(monkeypatch):
    monkeypatch.setattr(subprocess, 'run', fake_run())
    monkeypatch.setattr(impresion_windows, '_sumatra', lambda: 'Sumatra.exe')
    preparar_impresora_en_paralelo()
    assert impresion_windows._IMPRESORAS_CACHE['nombres'] == ['POS-80']


def test_preparar_swallows_missing_printer(monkeypatch):
    monkeypatch.setattr(subprocess, 'run', fake_run(stdout='Otra\n'))
    monkeypatch.setattr(impresion_windows, '_sumatra', lambda: 'Sumatra.exe')
    preparar_impresora_en_paralelo('POS-80')


def test_preparar_swallows_missing_sumatra(monkeypatch):
    monkeypatch.setattr(subprocess, 'run', fake_run())

    def sin_sumatra():
        raise RuntimeError('no SumatraPDF')
    monkeypatch.setattr(impresion_windows, '_sumatra', sin_sumatra)
    preparar_impresora_en_paralelo()


def test_preparar_swallows_powershell_timeout(monkeypatch):
    def run(*args, **kwargs):
        raise subprocess.TimeoutExpired('powershell.exe', 12)
    monkeypatch.setattr(subprocess, 'run', run)
    monkeypatch.setattr(impresion_windows, '_sumatra', lambda: 'Sumatra.exe')
    preparar_impresora_en_paralelo()


def test_powershell_runs_without_console_window_on_windows(monkeypatch):
    captured = {}
    monkeypatch.setattr(subprocess, 'CREATE_NO_WINDOW', 0x08000000, raising=False)
    monkeypatch.setattr(subprocess, 'run', fake_run(captured=captured))
    impresion_windows.impresoras_windows(forzar=True)
    assert captured['creationflags'] == 0x08000000


def test_preparar_cola_thread_does_not_call_config():
    # romeral cannot be imported in tests, so check the source: config() uses a
    # sqlite connection bound to the main thread and must not run in the worker.
    from pathlib import Path
    lineas = (Path(__file__).resolve().parents[1] / 'romeral.py').read_text(encoding='utf-8').splitlines()
    inicio = next(i for i, l in enumerate(lineas) if 'def preparar_cola' in l)
    sangria = len(lineas[inicio]) - len(lineas[inicio].lstrip())
    cuerpo = []
    for l in lineas[inicio + 1:]:
        if l.strip() and len(l) - len(l.lstrip()) <= sangria:
            break
        cuerpo.append(l)
    assert cuerpo
    assert 'config(' not in '\n'.join(cuerpo)
