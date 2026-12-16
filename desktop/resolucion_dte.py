"""Destrabar la caja cuando un envío DTE 39 quedó sin resultado.

Un envío en ENVIO_INICIADO o INCIERTO bloquea toda venta nueva hasta que
alguien lo resuelva. Este módulo da las dos salidas que autoriza el
supervisor, sin red ni llamadas a Facturacion.cl:

- liberar_para_reemision: deja la venta lista para un nuevo envío. Si el
  envío anterior sí llegó, el nuevo crea una segunda boleta real; por eso la
  pantalla avisa y pide revisar el portal antes.
- anular_venta: marca la venta ANULADA. Sale del cierre de caja y deja de
  bloquear, pero se conserva en la base para auditoría.

Ninguna de las dos acepta una venta con folio o envío confirmado.
"""
import shutil
import sqlite3
from datetime import date, datetime
from pathlib import Path

from RESPUESTAS_SOAP_DTE import analizar_respuesta

ANULADA = 'ANULADA'
ESTADOS_ANULADOS = ('ANULADA_PRUEBA', ANULADA)
ENVIOS_INCIERTOS = ('ENVIO_INICIADO', 'INCIERTO')


class NoPermitido(Exception):
    """La venta no está en un estado que permita la acción pedida."""


def _ahora():
    return datetime.now().isoformat(timespec='seconds')


def envio_bloqueante(db):
    """(venta_id, estado) del primer envío sin resultado que bloquea la caja, o None."""
    try:
        return db.execute(
            f"""SELECT i.venta_id, i.estado FROM intentos_soap_dte i JOIN ventas v ON v.id = i.venta_id
                WHERE i.estado IN ({','.join('?' * len(ENVIOS_INCIERTOS))})
                  AND v.estado_boleta NOT IN ({','.join('?' * len(ESTADOS_ANULADOS))})
                ORDER BY i.id LIMIT 1""",
            ENVIOS_INCIERTOS + ESTADOS_ANULADOS).fetchone()
    except sqlite3.OperationalError:
        # La tabla de intentos se crea con el primer envío.
        return None


def _leer(db, venta_id):
    fila = db.execute(
        '''SELECT v.id, v.fecha, v.tipo, v.cantidad, v.total, v.medio, v.estado_boleta,
                  v.folio_dte, v.origen, i.estado, i.creado
           FROM ventas v LEFT JOIN intentos_soap_dte i ON i.venta_id = v.id
           WHERE v.id = ?''', (venta_id,)).fetchone()
    if fila is None:
        raise NoPermitido(f'La venta {venta_id} no existe.')
    claves = ('venta_id', 'fecha', 'tipo', 'cantidad', 'total', 'medio', 'estado_boleta',
              'folio', 'origen', 'envio', 'envio_creado')
    return dict(zip(claves, fila))


def revisar_reemision(db, venta_id, hoy=None):
    """Datos de la venta si se puede volver a enviar; NoPermitido si no."""
    datos = _leer(db, venta_id)
    hoy = hoy or date.today()
    if datos['estado_boleta'] in ESTADOS_ANULADOS:
        raise NoPermitido('La venta está anulada.')
    if datos['folio'] or datos['estado_boleta'] == 'EMITIDA' or datos['envio'] == 'CONFIRMADO':
        raise NoPermitido('La venta ya tiene una boleta con folio. No se puede reemitir.')
    if datos['envio'] not in ENVIOS_INCIERTOS:
        raise NoPermitido('Solo se reemiten ventas con un envío en estado incierto '
                          '(ENVIO_INICIADO o INCIERTO).')
    if str(datos['fecha'])[:10] != hoy.isoformat():
        raise NoPermitido('Solo se pueden reemitir ventas de hoy. Para destrabar la caja, anula la '
                          'venta y, si corresponde, emite la boleta desde el portal de Facturacion.cl.')
    return datos


def respuesta_guardada(datos_dir, venta_id):
    """(texto, folio) de la respuesta de Facturacion.cl guardada para la venta.

    El folio solo viene si la respuesta lo confirma de forma explícita. Sin
    archivo devuelve (None, None).
    """
    ruta = Path(datos_dir) / f'romeral_soap_respuesta_venta_{venta_id}.xml'
    if not ruta.is_file():
        return None, None
    texto = ruta.read_text(encoding='utf-8', errors='replace')
    resultado = analizar_respuesta(texto)
    return texto, resultado['folio'] if resultado['estado'] == 'EMITIDA' else None


def _apartar_respuestas(datos_dir, venta_id):
    # EMISION_REAL_CONTROLADA abre el .tmp en modo exclusivo: uno que quedó de
    # un envío cortado haría fallar el nuevo envío DESPUÉS de emitir.
    marca = datetime.now().strftime('%Y%m%d_%H%M%S')
    for nombre in (f'romeral_soap_respuesta_venta_{venta_id}.xml',
                   f'.romeral_soap_respuesta_venta_{venta_id}.tmp'):
        ruta = Path(datos_dir) / nombre
        if ruta.exists():
            shutil.move(str(ruta), str(ruta.with_name(f'{ruta.name}.anterior_{marca}')))


def liberar_para_reemision(db, venta_id, hoy, datos_dir):
    """Borra el intento anterior y deja la venta pendiente, para que se emita de nuevo.

    El intento anterior queda descrito en eventos_dte. No envía nada.
    """
    revisar_reemision(db, venta_id, hoy)
    anterior = db.execute('SELECT id, creado, estado, sha256_txt, sha256_respuesta FROM intentos_soap_dte '
                          'WHERE venta_id = ?', (venta_id,)).fetchone()
    control = db.execute('SELECT estado FROM control_emision WHERE venta_id = ?', (venta_id,)).fetchone()
    _apartar_respuestas(datos_dir, venta_id)
    with db:
        db.execute('INSERT INTO eventos_dte(venta_id, fecha, evento, detalle) VALUES (?, ?, ?, ?)',
                   (venta_id, _ahora(), 'REEMISION_AUTORIZADA',
                    f'Envio anterior {anterior[2]} (intento {anterior[0]} del {anterior[1]}, '
                    f'control {control[0] if control else "-"}, txt {anterior[3]}, '
                    f'respuesta {anterior[4] or "-"}); autorizado por supervisor'))
        db.execute('DELETE FROM intentos_soap_dte WHERE venta_id = ?', (venta_id,))
        db.execute("UPDATE control_emision SET estado = 'PENDIENTE_INTEGRACION', folio = NULL, actualizado = ? "
                   'WHERE venta_id = ?', (_ahora(), venta_id))


def revisar_anulacion(db, venta_id):
    """Datos de la venta si se puede anular; NoPermitido si no."""
    datos = _leer(db, venta_id)
    if datos['estado_boleta'] in ESTADOS_ANULADOS:
        raise NoPermitido('La venta ya está anulada.')
    if datos['folio'] or datos['estado_boleta'] == 'EMITIDA' or datos['envio'] == 'CONFIRMADO':
        raise NoPermitido('La venta tiene una boleta con folio. Una boleta emitida se anula con nota de '
                          'crédito en el portal de Facturacion.cl, no aquí.')
    return datos


def anular_venta(db, venta_id, motivo):
    if not isinstance(motivo, str) or not motivo.strip():
        raise ValueError('Se exige un motivo')
    datos = revisar_anulacion(db, venta_id)
    with db:
        cambio = db.execute(
            f"""UPDATE ventas SET estado_boleta = ? WHERE id = ?
                AND estado_boleta NOT IN ('EMITIDA', {','.join('?' * len(ESTADOS_ANULADOS))})
                AND (folio_dte IS NULL OR folio_dte = '')""",
            (ANULADA, venta_id) + ESTADOS_ANULADOS)
        if cambio.rowcount != 1:
            raise NoPermitido('La venta cambió de estado. No se anuló.')
        db.execute('INSERT INTO eventos_dte(venta_id, fecha, evento, detalle) VALUES (?, ?, ?, ?)',
                   (venta_id, _ahora(), 'VENTA_ANULADA',
                    f'Estado anterior {datos["estado_boleta"]}, envio {datos["envio"] or "-"}. '
                    f'Motivo: {motivo.strip()[:300]}'))
    return datos


def respaldar(db, destino_dir, prefijo):
    """Copia consistente de la base (incluye lo que aún está en el WAL)."""
    destino = Path(destino_dir) / f'{prefijo}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sqlite3'
    with sqlite3.connect(destino) as copia:
        db.backup(copia)
    return destino
