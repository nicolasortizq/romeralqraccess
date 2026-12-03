"""Source-level checks for the pending cash close warning.

romeral cannot be imported in tests, so these read its source and extract
function bodies by indentation.
"""
from pathlib import Path


def cuerpo_funcion(nombre, desde_clase='class Romeral'):
    lineas = (Path(__file__).resolve().parents[1] / 'romeral.py').read_text(encoding='utf-8').splitlines()
    clase = next(i for i, l in enumerate(lineas) if l.startswith(desde_clase))
    inicio = next(i for i in range(clase, len(lineas)) if 'def ' + nombre + '(' in lineas[i])
    sangria = len(lineas[inicio]) - len(lineas[inicio].lstrip())
    cuerpo = []
    for l in lineas[inicio + 1:]:
        if l.strip() and len(l) - len(l.lstrip()) <= sangria:
            break
        cuerpo.append(l)
    assert cuerpo
    return '\n'.join(cuerpo)


def test_init_schedules_startup_jornada_check():
    init = cuerpo_funcion('__init__')
    lineas = [l for l in init.splitlines() if 'after(' in l and 'comprobar_jornada(avisar=True)' in l]
    assert lineas, '__init__ must schedule comprobar_jornada(avisar=True) with after()'


def test_comprobar_jornada_does_not_gate_warning_on_date():
    cuerpo = cuerpo_funcion('comprobar_jornada')
    assert '_aviso_cierre_fecha' not in cuerpo
    assert "if avisar:messagebox.showwarning('CIERRE OBLIGATORIO'" in cuerpo
    # every messagebox call stays behind the avisar flag
    for l in cuerpo.splitlines():
        if 'messagebox.' in l:
            assert 'avisar' in l


def test_aviso_cierre_fecha_is_gone():
    fuente = (Path(__file__).resolve().parents[1] / 'romeral.py').read_text(encoding='utf-8')
    assert '_aviso_cierre_fecha' not in fuente
