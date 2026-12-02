"""Every Python script that a top-level .bat file calls must exist in desktop/.

The Windows launchers are copied to the gate PC by hand, and a .bat that
points at a script missing from this folder fails only when the cashier runs
it. The scripts are read as text and never imported: some of them run code at
import time.
"""
import re
from pathlib import Path

DESKTOP_DIR = Path(__file__).resolve().parent.parent

# A file name ending in .py, as it appears on a .bat command line.
PY_NAME = re.compile(r'([\w.-]+\.py)\b')


def _bat_files():
    return sorted(DESKTOP_DIR.glob('*.bat'))


def test_there_are_bat_files_to_check():
    # Guards against the glob silently matching nothing after a move.
    assert _bat_files()


def test_every_python_script_called_by_a_bat_exists():
    missing = []
    for bat in _bat_files():
        text = bat.read_text(encoding='utf-8', errors='replace')
        for name in sorted(set(PY_NAME.findall(text))):
            if not (DESKTOP_DIR / name).is_file():
                missing.append(f'{bat.name} calls {name}')
    assert not missing, '; '.join(missing)
