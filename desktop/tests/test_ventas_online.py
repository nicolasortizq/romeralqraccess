"""Tests for ventas_online.py, the HTTP client to the romeralQRAccess backend.

No real network call happens here: every request goes through the
`requests_mock` fixture (a pytest plugin) against the base URL the fake
`romeral.config()` in desktop/conftest.py returns.
"""
import pytest
import requests

import conftest
from ventas_online import (
    ConfiguracionAccesoFaltante,
    TicketAlreadyRedeemedError,
    lookup_ticket,
    mensaje_error_backend,
    redeem_ticket,
    report_invoice,
    search_tickets,
)

BASE_URL = 'https://acceso.vallederomeral.cl'


def sample_ticket_response():
    return {
        'id': '9f8f3b2a-0000-4000-8000-000000000001',
        'woo_order_id': 10452,
        'woo_order_number': '10452',
        'buyer_name': 'María Pérez',
        'buyer_email': 'maria.perez@example.com',
        'people_count': 3,
        'total_paid': 36000,
        'payment_method': 'Webpay',
        'purchased_at': '2026-11-20T15:00:00-03:00',
        'season_id': 1,
        'valid_until': '2027-03-31',
        'status': 'VALID',
        'redeemed_at': None,
        'redeemed_by': None,
        'invoice_status': 'NOT_ISSUED',
        'invoice_folio': None,
        'source': 'WEBHOOK',
        'created_at': '2026-11-20T15:00:01-03:00',
        'updated_at': '2026-11-20T15:00:01-03:00',
        'lines': [
            {
                'woo_product_id': 142,
                'product_name': 'Entrada General',
                'quantity': 3,
                'unit_price': 12000,
                'line_total': 36000,
            }
        ],
    }


def test_lookup_ticket_returns_parsed_json(requests_mock):
    requests_mock.get(f'{BASE_URL}/api/v1/tickets/VR1ABC', json=sample_ticket_response())
    result = lookup_ticket('VR1ABC')
    assert result['woo_order_number'] == sample_ticket_response()['woo_order_number']


def test_lookup_ticket_returns_none_on_404(requests_mock):
    requests_mock.get(f'{BASE_URL}/api/v1/tickets/VR1ZZZ', status_code=404)
    assert lookup_ticket('VR1ZZZ') is None


def test_lookup_ticket_sends_terminal_key_header(requests_mock):
    requests_mock.get(f'{BASE_URL}/api/v1/tickets/VR1ABC', json=sample_ticket_response())
    lookup_ticket('VR1ABC')
    assert requests_mock.last_request.headers['X-Terminal-Key'] == 'test-terminal-key'


def test_search_tickets_passes_order_and_email(requests_mock):
    m = requests_mock.get(f'{BASE_URL}/api/v1/tickets', json=[sample_ticket_response()])
    result = search_tickets(order='10452', email='maria.perez@example.com')
    assert result == [sample_ticket_response()]
    assert m.last_request.qs == {'order': ['10452'], 'email': ['maria.perez@example.com']}
    assert m.last_request.headers['X-Terminal-Key'] == 'test-terminal-key'


def test_redeem_ticket_raises_on_409(requests_mock):
    requests_mock.post(
        f'{BASE_URL}/api/v1/tickets/VR1ABC/redeem',
        status_code=409,
        json={'detail': 'Entrada ya canjeada'},
    )
    with pytest.raises(TicketAlreadyRedeemedError):
        redeem_ticket('VR1ABC', terminal='Acceso 1', redeemed_by='cajero1')


def test_redeem_ticket_sends_terminal_and_redeemed_by(requests_mock):
    m = requests_mock.post(f'{BASE_URL}/api/v1/tickets/VR1ABC/redeem', json=sample_ticket_response())
    redeem_ticket('VR1ABC', terminal='Acceso 1', redeemed_by='cajero1')
    assert m.last_request.json() == {'terminal': 'Acceso 1', 'redeemed_by': 'cajero1'}
    assert m.last_request.headers['X-Terminal-Key'] == 'test-terminal-key'


def test_report_invoice_sends_folio(requests_mock):
    m = requests_mock.post(
        f'{BASE_URL}/api/v1/tickets/VR1ABC/invoice',
        json={'invoice_status': 'ISSUED'},
    )
    report_invoice('VR1ABC', status='ISSUED', folio='26200')
    assert m.last_request.json() == {'status': 'ISSUED', 'folio': '26200'}
    assert m.last_request.headers['X-Terminal-Key'] == 'test-terminal-key'


LOOKUP_URL = f'{BASE_URL}/api/v1/tickets/VR1ABC'


def _lookup_error(requests_mock, **kwargs):
    requests_mock.get(LOOKUP_URL, **kwargs)
    with pytest.raises(requests.RequestException) as info:
        lookup_ticket('VR1ABC')
    return info.value


def test_missing_terminal_key_raises_config_error(monkeypatch):
    monkeypatch.setitem(conftest._FAKE_CONFIG, 'acceso_terminal_key', None)
    with pytest.raises(ConfiguracionAccesoFaltante):
        lookup_ticket('VR1ABC')


def test_message_for_missing_config():
    assert mensaje_error_backend(ConfiguracionAccesoFaltante('x')) == (
        'Falta configurar el acceso a las entradas online (dirección del '
        'servidor o clave del terminal). Avisa a soporte.')


@pytest.mark.parametrize('status', [401, 403])
def test_message_for_rejected_key(requests_mock, status):
    exc = _lookup_error(requests_mock, status_code=status)
    assert mensaje_error_backend(exc) == (
        'El servidor rechazó la clave de este terminal. Puede estar mal '
        'cargada o haber sido cambiada. Avisa a soporte.')


@pytest.mark.parametrize('error', [requests.ConnectionError, requests.Timeout])
def test_message_for_no_connection(requests_mock, error):
    exc = _lookup_error(requests_mock, exc=error)
    assert mensaje_error_backend(exc) == (
        'No hay conexión con el servidor de entradas online. Revisa '
        'internet e inténtalo de nuevo.')


def test_message_for_other_error_keeps_type_name():
    assert mensaje_error_backend(ValueError('x')) == (
        'No se pudo consultar el servidor (ValueError). Inténtalo de nuevo; '
        'si se repite, avisa a soporte.')


def test_config_error_is_still_a_runtime_error():
    assert issubclass(ConfiguracionAccesoFaltante, RuntimeError)


def test_ssl_error_has_its_own_message(requests_mock):
    requests_mock.get(f'{BASE_URL}/api/v1/tickets/VR1X',
                      exc=requests.exceptions.SSLError)
    with pytest.raises(requests.exceptions.SSLError) as info:
        lookup_ticket('VR1X')
    texto = mensaje_error_backend(info.value)
    assert 'conexión segura' in texto
    assert 'No hay conexión' not in texto


def test_consulta_fallida_sentinel_is_unique_and_not_none():
    import ventas_online
    assert ventas_online.CONSULTA_FALLIDA is not None
    assert ventas_online.CONSULTA_FALLIDA is ventas_online.CONSULTA_FALLIDA
    assert ventas_online.CONSULTA_FALLIDA is not object()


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


def test_lookup_seguro_returns_sentinel_not_none_on_error():
    cuerpo = cuerpo_funcion('_lookup_seguro')
    assert 'return ventas_online.CONSULTA_FALLIDA' in cuerpo
    assert 'return None' not in cuerpo


def test_failed_lookup_banners_exist_in_screen_code():
    assert 'NO SE PUDO CONSULTAR' in cuerpo_funcion('mostrar_ticket')
    assert 'CANJE ENVIADO' in cuerpo_funcion('canjear_click')
