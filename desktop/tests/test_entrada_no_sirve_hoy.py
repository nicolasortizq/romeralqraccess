"""What the redeem screen shows for a ticket that is VALID but not usable today.

The backend sends the reason in `display_status` (a general ticket on Jan 1, a
Jan 1 ticket on any other day). These run the real window in a subprocess, with
HOME in a temporary directory, for the reasons given in test_app_startup.py.
The backend is always a stub: nothing here reaches the network.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

DESKTOP_DIR = Path(__file__).resolve().parent.parent
MOTIVO = 'Esta entrada es solo para el 01-01-2027.'

RUN_LOOKUP = """
import json, os, runpy, sys, tkinter
import ventas_online

ticket = json.loads(os.environ['TICKET'])
canjes = []
ventas_online.lookup_ticket = lambda code: ticket
ventas_online.redeem_ticket = lambda *args: canjes.append(args)

def hijos(w):
    for c in w.winfo_children():
        yield c
        yield from hijos(c)

def probar(app):
    app.verificar_condiciones_emision = lambda: False
    tkinter.messagebox.showinfo = lambda *a, **k: canjes.append('intento')
    app.panel_qr_online()
    app.update()
    win = [w for w in app.winfo_children() if isinstance(w, tkinter.Toplevel)][-1]
    entrada = next(w for w in hijos(win) if isinstance(w, tkinter.Entry))
    boton = next(w for w in hijos(win) if getattr(w, '_romeral_texto', '').startswith('CANJEAR'))
    entrada.insert(0, 'VR1TEST')
    entrada.focus_force()
    app.update()
    entrada.event_generate('<Return>')
    app.update()
    boton.event_generate('<Button-1>', x=5, y=5)
    app.update()
    textos = [str(w.cget('text')) for w in hijos(win) if isinstance(w, tkinter.Label) and w.winfo_manager()]
    print('RESULT ' + json.dumps({'textos': textos, 'intentos': len(canjes)}))

sys.argv = ['romeral.py']
tkinter.Tk.mainloop = probar
runpy.run_path('romeral.py', run_name='__main__')
"""


def _pantalla(tmp_path, **campos):
    ticket = dict(
        status='VALID', display_status=None, valid_until='2027-02-28',
        buyer_name='Ana Soto', woo_order_number='10452', people_count=1,
        total_paid=12000, payment_method='Webpay',
        lines=[dict(product_name='Entrada 1 de enero', quantity=1,
                    unit_price=12000, line_total=12000)])
    ticket.update(campos)
    env = {'HOME': str(tmp_path), 'USERPROFILE': str(tmp_path),
           'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'TICKET': json.dumps(ticket)}
    if os.environ.get('DISPLAY'):
        env['DISPLAY'] = os.environ['DISPLAY']
    result = subprocess.run([sys.executable, '-c', RUN_LOOKUP], cwd=DESKTOP_DIR, env=env,
                            capture_output=True, text=True, timeout=120)
    linea = next((l for l in result.stdout.splitlines() if l.startswith('RESULT ')), None)
    assert linea, result.stderr
    datos = json.loads(linea[len('RESULT '):])
    return '\n'.join(datos['textos']), datos['intentos']


def test_ticket_not_usable_today_is_refused_on_scan(tmp_path):
    texto, intentos = _pantalla(tmp_path, display_status=MOTIVO)
    assert 'NO SIRVE HOY\n' + MOTIVO in texto
    assert 'ENTRADA VÁLIDA' not in texto
    # The cashier still sees whose ticket it is, but the button does nothing.
    assert 'Ana Soto' in texto
    assert intentos == 0


def test_usable_ticket_is_still_offered_for_redemption(tmp_path):
    texto, intentos = _pantalla(tmp_path)
    assert 'ENTRADA VÁLIDA' in texto
    assert 'NO SIRVE HOY' not in texto
    assert intentos == 1


@pytest.mark.parametrize('campos, esperado', [
    ({'display_status': 'fuera de temporada'}, 'FUERA DE TEMPORADA'),
    ({'status': 'REDEEMED'}, 'YA CANJEADA'),
    ({'status': 'CANCELLED'}, 'ENTRADA ANULADA'),
])
def test_other_states_keep_their_own_banner(tmp_path, campos, esperado):
    texto, intentos = _pantalla(tmp_path, **campos)
    assert esperado in texto
    assert 'NO SIRVE HOY' not in texto
    assert intentos == 0
