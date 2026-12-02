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


def cuerpo_funcion(nombre):
    # romeral cannot be imported in tests, so read its source and extract the
    # body of a function by indentation.
    from pathlib import Path
    lineas = (Path(__file__).resolve().parents[1] / 'romeral.py').read_text(encoding='utf-8').splitlines()
    inicio = next(i for i, l in enumerate(lineas) if 'def ' + nombre in l)
    sangria = len(lineas[inicio]) - len(lineas[inicio].lstrip())
    cuerpo = []
    for l in lineas[inicio + 1:]:
        if l.strip() and len(l) - len(l.lstrip()) <= sangria:
            break
        cuerpo.append(l)
    assert cuerpo
    return '\n'.join(cuerpo)


def test_preparar_cola_thread_does_not_call_config():
    # config() uses a sqlite connection bound to the main thread and must not
    # run in the worker.
    assert 'config(' not in cuerpo_funcion('preparar_cola')


def registrar_llamadas(monkeypatch):
    llamadas = []
    monkeypatch.setattr(impresion_windows, 'preparar_impresora_en_paralelo', llamadas.append)
    return llamadas


def test_calentar_imports_fitz_and_warms_printer_on_windows(monkeypatch):
    import sys
    # fitz may not be installed on the dev machine; a stub proves the import runs.
    monkeypatch.setitem(sys.modules, 'fitz', SimpleNamespace())
    llamadas = registrar_llamadas(monkeypatch)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=True)
    assert llamadas == ['POS-80'] and 'fitz' in sys.modules


def test_calentar_skips_printer_off_windows(monkeypatch):
    llamadas = registrar_llamadas(monkeypatch)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=False)
    assert llamadas == []


def test_calentar_swallows_any_error(monkeypatch):
    import builtins
    import sys
    real_import = builtins.__import__

    def import_falla(nombre, *args, **kwargs):
        if nombre == 'fitz':
            raise ImportError('sin fitz')
        return real_import(nombre, *args, **kwargs)

    def falla(impresora):
        raise Exception('x')  # noqa: TRY002
    monkeypatch.delitem(sys.modules, 'fitz', raising=False)
    monkeypatch.setattr(builtins, '__import__', import_falla)
    monkeypatch.setattr(impresion_windows, 'preparar_impresora_en_paralelo', falla)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=True)


def test_calentar_still_warms_printer_when_fitz_fails(monkeypatch):
    import builtins
    import sys
    real_import = builtins.__import__

    def import_falla(nombre, *args, **kwargs):
        if nombre == 'fitz':
            raise ImportError('sin fitz')
        return real_import(nombre, *args, **kwargs)
    llamadas = registrar_llamadas(monkeypatch)
    monkeypatch.delitem(sys.modules, 'fitz', raising=False)
    monkeypatch.setattr(builtins, '__import__', import_falla)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=True)
    assert llamadas == ['POS-80']


def test_calentar_imports_numpy_and_pil(monkeypatch):
    import sys
    # Stubs prove the imports run even where numpy/Pillow are not installed.
    monkeypatch.setitem(sys.modules, 'numpy', SimpleNamespace())
    monkeypatch.setitem(sys.modules, 'PIL', SimpleNamespace(Image=SimpleNamespace()))
    monkeypatch.setitem(sys.modules, 'PIL.Image', SimpleNamespace())
    llamadas = registrar_llamadas(monkeypatch)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=True)
    assert llamadas == ['POS-80']


def test_calentar_continues_when_numpy_is_missing(monkeypatch):
    import builtins
    import sys
    real_import = builtins.__import__
    importados = []

    def import_falla(nombre, *args, **kwargs):
        importados.append(nombre)
        if nombre == 'numpy':
            raise ImportError('sin numpy')
        return real_import(nombre, *args, **kwargs)
    llamadas = registrar_llamadas(monkeypatch)
    monkeypatch.setitem(sys.modules, 'fitz', SimpleNamespace())
    monkeypatch.delitem(sys.modules, 'numpy', raising=False)
    monkeypatch.setattr(builtins, '__import__', import_falla)
    impresion_windows.calentar_al_iniciar('POS-80', es_windows=True)
    assert llamadas == ['POS-80']
    assert 'numpy' in importados and 'PIL' in importados


def test_startup_warmup_reads_config_on_main_thread():
    # The nested function that runs in the warm-up thread must not call config().
    assert 'config(' not in cuerpo_funcion('calentar_cola')
    assert 'calentar_al_iniciar' in cuerpo_funcion('calentar_cola')


def contador_powershell(monkeypatch, stdout):
    llamadas = {'n': 0}

    def run(*args, **kwargs):
        llamadas['n'] += 1
        return SimpleNamespace(stdout=stdout, stderr='', returncode=0)
    monkeypatch.setattr(subprocess, 'run', run)
    return llamadas


def test_printer_list_is_reused_for_hours(monkeypatch):
    llamadas = contador_powershell(monkeypatch, 'POS-80\n')
    reloj = {'t': 1000.0}
    monkeypatch.setattr(impresion_windows, 'time', SimpleNamespace(monotonic=lambda: reloj['t']))
    impresion_windows.impresoras_windows()
    reloj['t'] += 2 * 60 * 60
    assert impresion_windows.impresoras_windows() == ['POS-80']
    assert llamadas['n'] == 1


def test_elegir_impresora_forzar_requeries_windows(monkeypatch):
    llamadas = contador_powershell(monkeypatch, 'POS-80\n')
    impresion_windows._IMPRESORAS_CACHE.update(nombres=['Otra'], hasta=float('inf'))
    assert impresion_windows.elegir_impresora('POS-80', forzar=True) == 'POS-80'
    assert llamadas['n'] == 1


def preparar_envio(monkeypatch, tmp_path, windows_stdout, sumatra_rc=0):
    """Fake PowerShell and SumatraPDF; returns (powershell_calls, sumatra_args)."""
    pdf = tmp_path / 'boleta.pdf'
    pdf.write_bytes(b'%PDF-1.4\n')
    estado = {'ps': 0, 'sumatra': []}

    def run(args, *a, **kw):
        if args and args[0] == 'powershell.exe':
            estado['ps'] += 1
            return SimpleNamespace(stdout=windows_stdout, stderr='', returncode=0)
        estado['sumatra'].append(args)
        return SimpleNamespace(stdout='', stderr='falla', returncode=sumatra_rc)
    monkeypatch.setattr(subprocess, 'run', run)
    monkeypatch.setattr(impresion_windows, '_sumatra', lambda: 'Sumatra.exe')
    impresion_windows._IMPRESORAS_CACHE.update(nombres=['Otra'], hasta=float('inf'))
    return pdf, estado


def test_enviar_pdf_refreshes_printer_list_when_configured_printer_missing(monkeypatch, tmp_path):
    pdf, estado = preparar_envio(monkeypatch, tmp_path, 'POS-80\n')
    impresion_windows.enviar_pdf_windows(pdf, 'POS-80')
    assert estado['ps'] == 1
    assert estado['sumatra'][0][estado['sumatra'][0].index('-print-to') + 1] == 'POS-80'


def test_enviar_pdf_still_fails_clearly_if_printer_really_missing(monkeypatch, tmp_path):
    pdf, estado = preparar_envio(monkeypatch, tmp_path, 'Otra\n')
    with pytest.raises(RuntimeError, match='POS-80'):
        impresion_windows.enviar_pdf_windows(pdf, 'POS-80')
    assert estado['ps'] == 1
    assert estado['sumatra'] == []


def test_sumatra_failure_invalidates_printer_cache(monkeypatch, tmp_path):
    pdf, _estado = preparar_envio(monkeypatch, tmp_path, 'POS-80\n', sumatra_rc=1)
    impresion_windows._IMPRESORAS_CACHE.update(nombres=['POS-80'], hasta=float('inf'))
    with pytest.raises(RuntimeError):
        impresion_windows.enviar_pdf_windows(pdf, 'POS-80')
    assert impresion_windows._IMPRESORAS_CACHE['hasta'] == 0.0


def test_enviar_pdf_does_not_retry_when_powershell_fails(monkeypatch, tmp_path):
    pdf = tmp_path / 'boleta.pdf'
    pdf.write_bytes(b'%PDF-1.4\n')
    estado = {'ps': 0, 'sumatra': 0}

    def run(args, *a, **kw):
        if args and args[0] == 'powershell.exe':
            estado['ps'] += 1
            raise subprocess.TimeoutExpired(args, 12)
        estado['sumatra'] += 1
        return SimpleNamespace(stdout='', stderr='', returncode=0)
    monkeypatch.setattr(subprocess, 'run', run)
    monkeypatch.setattr(impresion_windows, '_sumatra', lambda: 'Sumatra.exe')
    with pytest.raises(impresion_windows.ErrorListaImpresoras):
        impresion_windows.enviar_pdf_windows(pdf, 'POS-80')
    assert estado == {'ps': 1, 'sumatra': 0}
