"""Source-level checks for the redeem window closing itself after printing.

The real romeral module cannot be imported in tests (see conftest.py), so
these read romeral.py as text, the same way test_aviso_cierre.py does.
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


def firma(nombre):
    lineas = (Path(__file__).resolve().parents[1] / 'romeral.py').read_text(encoding='utf-8').splitlines()
    return next(l for l in lineas if ' def ' + nombre + '(' in l)


def test_emitir_automaticamente_accepts_al_terminar():
    assert 'al_terminar=None' in firma('emitir_automaticamente')


def test_emitir_automaticamente_reports_success_with_folio_via_after():
    cuerpo = cuerpo_funcion('emitir_automaticamente')
    exito = [l for l in cuerpo.splitlines() if 'self.after(0' in l and 'estado_exito' in l]
    assert exito and 'avisar_fin(True,' in exito[0]


def test_emitir_automaticamente_reports_print_failure_via_after():
    cuerpo = cuerpo_funcion('emitir_automaticamente')
    fallo = [l for l in cuerpo.splitlines() if 'self.after(0' in l and 'Impresión pendiente' in l]
    assert fallo and 'avisar_fin(False,None)' in fallo[0]


def test_emitir_automaticamente_reports_unconfirmed_emission_via_after():
    cuerpo = cuerpo_funcion('emitir_automaticamente')
    lineas = cuerpo.splitlines()
    rama = next(i for i, l in enumerate(lineas) if 'registrar_alerta(APP_DIR' in l)
    previas = '\n'.join(lineas[rama - 4:rama + 1])
    assert 'self.after(0,lambda:avisar_fin(False,None))' in previas


def test_al_terminar_failures_are_swallowed():
    cuerpo = cuerpo_funcion('avisar_fin')
    assert 'al_terminar(exito,folio)' in cuerpo
    assert 'except Exception' in cuerpo


def test_registrar_calls_emitir_without_al_terminar():
    cuerpo = cuerpo_funcion('registrar')
    assert 'self.emitir_automaticamente(nueva_id,total)' in cuerpo
    assert 'al_terminar' not in cuerpo


def test_canjear_click_has_no_success_modal_and_shows_banners():
    fuente = cuerpo_funcion('panel_qr_online')
    canjear = cuerpo_funcion('canjear_click')
    assert 'al_terminar=' in canjear
    assert 'resultado.emision_iniciada' in canjear
    # The success branch ends in its own return before the failure modal.
    lineas = canjear.splitlines()
    inicio = next(i for i, l in enumerate(lineas) if 'if resultado.emision_iniciada:' in l)
    fin = next(i for i in range(inicio, len(lineas)) if lineas[i].strip() == 'return')
    rama_exito = '\n'.join(lineas[inicio:fin + 1])
    assert 'CANJE LISTO' in rama_exito
    assert 'messagebox' not in rama_exito
    assert 'messagebox.showinfo' in '\n'.join(lineas[fin + 1:])
    assert "'CANJE LISTO\\nEmitiendo e imprimiendo la boleta. Esta ventana se cerrará sola.'" in fuente
    assert "f'BOLETA IMPRESA\\nFolio {folio}. Volviendo a la pantalla principal.'" in fuente
    assert "'REVISAR\\nLa boleta no se completó. Lee el aviso antes de continuar.'" in fuente


def test_window_closes_after_success_and_returns_focus():
    cuerpo = cuerpo_funcion('cerrar_ventana_canje')
    assert 'winfo_exists()' in cuerpo
    assert 'win.destroy()' in cuerpo
    assert 'self.campo_cantidad.focus_set()' in cuerpo
    boleta = cuerpo_funcion('boleta_terminada')
    assert 'self.after(1500,cerrar_ventana_canje)' in boleta


def test_avisar_fin_runs_at_most_once():
    cuerpo = cuerpo_funcion('avisar_fin')
    lineas = [l.strip() for l in cuerpo.splitlines() if l.strip() and not l.strip().startswith('#')]
    llamada = next(i for i, l in enumerate(lineas) if 'al_terminar(exito,folio)' in l)
    previas = '\n'.join(lineas[:llamada])
    assert "if fin_avisado['listo']:return" in previas
    assert "fin_avisado['listo']=True" in previas


def test_terminar_falls_back_to_revisar_and_reraises():
    cuerpo = cuerpo_funcion('terminar')
    lineas = [l.strip() for l in cuerpo.splitlines() if l.strip() and not l.strip().startswith('#')]
    assert lineas == ['try:terminar_cuerpo()', 'except Exception:', 'avisar_fin(False,None);raise']
    emitir = cuerpo_funcion('emitir_automaticamente')
    assert 'self.after(0,terminar)' in emitir
    assert 'def terminar_cuerpo():' in emitir


def test_search_locked_while_boleta_prints():
    canjear = cuerpo_funcion('canjear_click')
    lineas = canjear.splitlines()
    inicio = next(i for i, l in enumerate(lineas) if 'if resultado.emision_iniciada:' in l)
    fin = next(i for i in range(inicio, len(lineas)) if lineas[i].strip() == 'return')
    assert 'bloquear_busqueda(True)' in '\n'.join(lineas[inicio:fin])
    bloquear = cuerpo_funcion('bloquear_busqueda')
    assert "estado['busqueda_bloqueada']=bloqueada" in bloquear
    assert "entrada.configure(state='disabled' if bloqueada else 'normal')" in bloquear
    assert 'boton_buscar.redibujar()' in bloquear
    buscar = cuerpo_funcion('buscar')
    assert buscar.splitlines()[0].strip() == "if estado['busqueda_bloqueada']:return"


def test_search_unlocked_only_on_revisar():
    boleta = cuerpo_funcion('boleta_terminada')
    lineas = boleta.splitlines()
    revisar = next(i for i, l in enumerate(lineas) if 'REVISAR' in l)
    impresa = next(i for i, l in enumerate(lineas) if 'BOLETA IMPRESA' in l)
    assert 'bloquear_busqueda(False)' in '\n'.join(lineas[revisar:])
    assert 'bloquear_busqueda(False)' not in '\n'.join(lineas[impresa:revisar])
