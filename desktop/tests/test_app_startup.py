"""Startup regression tests for the real `romeral.py` entry point.

Every other test in this suite imports its subject with a stand-in `romeral`
module already in `sys.modules` (see `desktop/conftest.py`), which is correct
for unit tests but structurally hides import-cycle bugs in the real startup
path: `romeral.py` runs as `__main__`, so a module-level `import romeral` in
a module that `romeral.py` itself imports re-executes `romeral.py` as a
second module and raises ImportError before the window ever opens.

These tests therefore run the real file in a subprocess, with HOME pointed at
a temporary directory so the app's SQLite database is created there and the
machine's real ~/Documents/ROMERAL_Datos is never touched.
"""
import subprocess
import sys
from pathlib import Path

DESKTOP_DIR = Path(__file__).resolve().parent.parent

# Stub tkinter's mainloop so the app builds its real window and then returns
# instead of blocking the test run forever.
RUN_AS_MAIN = """
import runpy
import sys
import tkinter

sys.argv = ['romeral.py']
tkinter.Tk.mainloop = lambda self: print('STARTUP_OK')
runpy.run_path('romeral.py', run_name='__main__')
"""


def _run(code, tmp_path):
    env = {
        'HOME': str(tmp_path),
        'USERPROFILE': str(tmp_path),
        'PATH': '/usr/bin:/bin:/usr/sbin:/sbin',
    }
    return subprocess.run(
        [sys.executable, '-c', code],
        cwd=DESKTOP_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_importing_romeral_as_a_module_succeeds(tmp_path):
    result = _run("import romeral; print('IMPORT_OK')", tmp_path)
    assert 'ImportError' not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr
    assert 'IMPORT_OK' in result.stdout


def test_running_romeral_as_main_does_not_hit_the_import_cycle(tmp_path):
    result = _run(RUN_AS_MAIN, tmp_path)
    assert 'ImportError' not in result.stderr, result.stderr
    assert result.returncode == 0, result.stderr
    assert 'STARTUP_OK' in result.stdout


def test_the_app_database_is_created_under_home_not_the_real_one(tmp_path):
    """Proves the two tests above never touch ~/Documents/ROMERAL_Datos."""
    _run("import romeral", tmp_path)
    assert (tmp_path / 'Documents' / 'ROMERAL_Datos' / 'romeral.sqlite3').exists()


RUN_COMANDO_EMISION = """
import runpy
import sys
mod = runpy.run_path('romeral.py', run_name='_probe')
print(mod['_comando_emision'](5, 12000))
"""

RUN_COMANDO_EMISION_FROZEN = """
import runpy
import sys
sys.frozen = True
mod = runpy.run_path('romeral.py', run_name='_probe')
print(mod['_comando_emision'](5, 12000))
"""


def test_comando_emision_targets_the_script_by_path_when_not_frozen(tmp_path):
    result = _run(RUN_COMANDO_EMISION, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "EMISION_REAL_CONTROLADA.py', '--venta', '5', 'EMITIR 5 12000'" in result.stdout


def test_comando_emision_relaunches_itself_when_frozen(tmp_path):
    result = _run(RUN_COMANDO_EMISION_FROZEN, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "'--emitir-venta', '5', 'EMITIR 5 12000'" in result.stdout
    assert 'EMISION_REAL_CONTROLADA.py' not in result.stdout


RUN_EMITIR_VENTA_SUCCESS = """
import runpy
import sys
import tkinter
import EMISION_REAL_CONTROLADA
tkinter.Tk.mainloop = lambda self: print('STARTUP_OK')
EMISION_REAL_CONTROLADA.operacion = lambda vid, conf: f'FAKE RESULT {vid} {conf}'
sys.argv = ['romeral.py', '--emitir-venta', '5', 'EMITIR 5 12000']
runpy.run_path('romeral.py', run_name='__main__')
"""


def test_running_romeral_with_emitir_venta_flag_dispatches_without_opening_a_window(tmp_path):
    result = _run(RUN_EMITIR_VENTA_SUCCESS, tmp_path)
    assert result.returncode == 0, result.stderr
    assert 'FAKE RESULT 5 EMITIR 5 12000' in result.stdout
    assert 'STARTUP_OK' not in result.stdout


RUN_EMITIR_VENTA_FAILURE = """
import runpy
import sys
import tkinter
import EMISION_REAL_CONTROLADA
tkinter.Tk.mainloop = lambda self: print('STARTUP_OK')
def _boom(vid, conf):
    raise RuntimeError('RESULTADO INCIERTO. NO REPETIR. Revisar portal Facturacion.com antes de cualquier acción.')
EMISION_REAL_CONTROLADA.operacion = _boom
sys.argv = ['romeral.py', '--emitir-venta', '5', 'EMITIR 5 12000']
runpy.run_path('romeral.py', run_name='__main__')
"""


def test_running_romeral_with_emitir_venta_flag_reports_operacion_failure_on_stderr(tmp_path):
    result = _run(RUN_EMITIR_VENTA_FAILURE, tmp_path)
    assert result.returncode == 2
    assert 'EMISIÓN DETENIDA: RESULTADO INCIERTO' in result.stderr
    assert 'STARTUP_OK' not in result.stdout
