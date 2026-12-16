"""Tests for resolucion_dte: unblocking the till when a DTE 39 send is stuck.

A send left in ENVIO_INICIADO or INCIERTO blocks every new sale
(verificar_condiciones_emision in romeral.py). Before this module the only
way out was editing SQLite by hand. The supervisor can now either free the
sale for a new send (reemission) or void it (ANULADA), and both must leave an
audit trail and never touch a sale that has a confirmed boleta.
"""
import sqlite3
import uuid
from datetime import date

import pytest

import conciliacion_dte
import registro_dte
import registro_intentos_soap
import resolucion_dte as r

HOY = date(2026, 12, 15)


@pytest.fixture
def db():
    conn = sqlite3.connect(':memory:')
    conn.execute('''CREATE TABLE ventas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL,
        cantidad INTEGER NOT NULL, precio INTEGER NOT NULL, total INTEGER NOT NULL,
        medio TEXT NOT NULL, tipo TEXT NOT NULL DEFAULT 'Entrada General',
        estado_boleta TEXT NOT NULL DEFAULT 'PENDIENTE_INTEGRACION',
        referencia_venta TEXT, folio_dte TEXT, tipo_dte INTEGER, fecha_emision TEXT,
        origen TEXT NOT NULL DEFAULT 'PRESENCIAL')''')
    conn.execute('CREATE TABLE eventos_dte (id INTEGER PRIMARY KEY AUTOINCREMENT, venta_id INTEGER NOT NULL, '
                 'fecha TEXT NOT NULL, evento TEXT NOT NULL, detalle TEXT)')
    registro_dte.crear_tabla(conn)
    conciliacion_dte.preparar(conn)
    registro_intentos_soap.crear_tabla(conn)
    conn.commit()
    yield conn
    conn.close()


def venta(db, fecha='2026-12-15T10:00:00', envio=None, origen='PRESENCIAL'):
    """Insert a sale and drive it through the real state functions up to `envio`."""
    referencia = str(uuid.uuid4())
    with db:
        cur = db.execute("INSERT INTO ventas(fecha,cantidad,precio,total,medio,referencia_venta,tipo_dte,origen) "
                         "VALUES (?,2,12000,24000,'Efectivo',?,39,?)", (fecha, referencia, origen))
        vid = cur.lastrowid
        registro_dte.registrar_venta(db, vid, referencia)
    if envio is None:
        return vid
    conciliacion_dte.reservar(db, vid, 'test')
    registro_intentos_soap.preparar_intento(db, vid, 'txt')
    registro_intentos_soap.marcar_inicio_envio(db, vid)
    if envio == 'INCIERTO':
        registro_intentos_soap.marcar_incierto(db, vid)
        conciliacion_dte.marcar_incierta(db, vid, 'test')
    elif envio == 'CONFIRMADO':
        conciliacion_dte.confirmar_respuesta_verificada(db, vid, '26500', 'test')
        with db:
            db.execute("UPDATE intentos_soap_dte SET estado='CONFIRMADO', folio='26500' WHERE venta_id=?", (vid,))
    return vid


# --- What blocks the till -------------------------------------------------

def test_stuck_send_blocks(db):
    vid = venta(db, envio='INCIERTO')
    assert r.envio_bloqueante(db) == (vid, 'INCIERTO')


def test_started_send_blocks(db):
    vid = venta(db, envio='ENVIO_INICIADO')
    assert r.envio_bloqueante(db) == (vid, 'ENVIO_INICIADO')


def test_voided_sale_no_longer_blocks(db):
    vid = venta(db, envio='INCIERTO')
    r.anular_venta(db, vid, 'cliente se fue')
    assert r.envio_bloqueante(db) is None


def test_confirmed_send_does_not_block(db):
    venta(db, envio='CONFIRMADO')
    assert r.envio_bloqueante(db) is None


# --- Reemission -------------------------------------------------------------

@pytest.mark.parametrize('envio', ['ENVIO_INICIADO', 'INCIERTO'])
def test_reemission_allowed_for_uncertain_send_of_today(db, envio):
    vid = venta(db, envio=envio)
    datos = r.revisar_reemision(db, vid, HOY)
    assert datos['venta_id'] == vid
    assert datos['total'] == 24000
    assert datos['envio'] == envio


@pytest.mark.parametrize('envio', [None, 'CONFIRMADO'])
def test_reemission_refused_without_uncertain_send(db, envio):
    vid = venta(db, envio=envio)
    with pytest.raises(r.NoPermitido):
        r.revisar_reemision(db, vid, HOY)


def test_reemission_refused_for_older_day(db):
    # EMISION_REAL_CONTROLADA only sends sales of today; freeing an older one
    # would leave it pending forever without sending anything.
    vid = venta(db, fecha='2026-12-14T18:00:00', envio='INCIERTO')
    with pytest.raises(r.NoPermitido, match='hoy'):
        r.revisar_reemision(db, vid, HOY)


def test_reemission_refused_for_voided_sale(db):
    vid = venta(db, envio='INCIERTO')
    r.anular_venta(db, vid, 'x')
    with pytest.raises(r.NoPermitido):
        r.revisar_reemision(db, vid, HOY)


def test_liberar_leaves_sale_ready_for_a_new_send(db, tmp_path):
    vid = venta(db, envio='INCIERTO')
    r.liberar_para_reemision(db, vid, HOY, tmp_path)
    assert db.execute('SELECT 1 FROM intentos_soap_dte WHERE venta_id=?', (vid,)).fetchone() is None
    assert db.execute('SELECT estado, folio FROM control_emision WHERE venta_id=?', (vid,)).fetchone() == \
        ('PENDIENTE_INTEGRACION', None)
    assert r.envio_bloqueante(db) is None
    # The same path the emission uses must accept it again.
    conciliacion_dte.reservar(db, vid, 'reemision')
    registro_intentos_soap.preparar_intento(db, vid, 'txt')


def test_liberar_keeps_the_previous_attempt_in_the_audit_log(db, tmp_path):
    vid = venta(db, envio='INCIERTO')
    r.liberar_para_reemision(db, vid, HOY, tmp_path)
    evento, detalle = db.execute('SELECT evento, detalle FROM eventos_dte WHERE venta_id=?', (vid,)).fetchone()
    assert evento == 'REEMISION_AUTORIZADA'
    assert 'INCIERTO' in detalle


def test_liberar_moves_previous_response_files_aside(db, tmp_path):
    # EMISION_REAL_CONTROLADA opens the .tmp in exclusive mode: a leftover one
    # would make the new send fail after Facturacion.cl already issued it.
    vid = venta(db, envio='INCIERTO')
    (tmp_path / f'romeral_soap_respuesta_venta_{vid}.xml').write_text('<a/>')
    (tmp_path / f'.romeral_soap_respuesta_venta_{vid}.tmp').write_text('')
    r.liberar_para_reemision(db, vid, HOY, tmp_path)
    assert not (tmp_path / f'romeral_soap_respuesta_venta_{vid}.xml').exists()
    assert not (tmp_path / f'.romeral_soap_respuesta_venta_{vid}.tmp').exists()
    assert len(list(tmp_path.glob(f'romeral_soap_respuesta_venta_{vid}.xml.anterior_*'))) == 1


def test_liberar_refuses_confirmed_sale(db, tmp_path):
    vid = venta(db, envio='CONFIRMADO')
    with pytest.raises(r.NoPermitido):
        r.liberar_para_reemision(db, vid, HOY, tmp_path)


def test_saved_response_with_folio_is_reported(tmp_path):
    xml = ('<WSPLANO><Resultado>True</Resultado><Detalle><Documento><Resultado>True</Resultado>'
           '<TipoDte>39</TipoDte><Folio>26501</Folio></Documento></Detalle></WSPLANO>')
    (tmp_path / 'romeral_soap_respuesta_venta_7.xml').write_text(xml, encoding='utf-8')
    texto, folio = r.respuesta_guardada(tmp_path, 7)
    assert folio == '26501'
    assert 'WSPLANO' in texto


def test_no_saved_response(tmp_path):
    assert r.respuesta_guardada(tmp_path, 7) == (None, None)


# --- Voiding ------------------------------------------------------------------

@pytest.mark.parametrize('envio', [None, 'ENVIO_INICIADO', 'INCIERTO'])
def test_void_sale_without_boleta(db, envio):
    vid = venta(db, envio=envio)
    r.anular_venta(db, vid, 'error de digitación')
    assert db.execute('SELECT estado_boleta FROM ventas WHERE id=?', (vid,)).fetchone()[0] == 'ANULADA'
    evento, detalle = db.execute('SELECT evento, detalle FROM eventos_dte WHERE venta_id=?', (vid,)).fetchone()
    assert evento == 'VENTA_ANULADA'
    assert 'error de digitación' in detalle


def test_void_refused_for_issued_boleta(db):
    vid = venta(db, envio='CONFIRMADO')
    with pytest.raises(r.NoPermitido, match='folio'):
        r.anular_venta(db, vid, 'x')


def test_void_refused_twice(db):
    vid = venta(db)
    r.anular_venta(db, vid, 'x')
    with pytest.raises(r.NoPermitido):
        r.anular_venta(db, vid, 'x')


def test_void_requires_reason(db):
    vid = venta(db)
    with pytest.raises(ValueError):
        r.anular_venta(db, vid, '  ')


def test_voided_sale_cannot_be_issued_later(db):
    vid = venta(db)
    r.anular_venta(db, vid, 'x')
    with pytest.raises(ValueError):
        conciliacion_dte.reservar(db, vid, 'x')


def test_voided_sale_is_left_out_of_cash_close(db):
    from cierre_caja import calcular_resumen_cierre
    vid = venta(db)
    venta(db)
    r.anular_venta(db, vid, 'x')
    resumen = calcular_resumen_cierre(db, fecha='2026-12-15')
    assert resumen['total'] == 24000
