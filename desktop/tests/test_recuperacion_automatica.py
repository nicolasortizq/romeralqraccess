import pytest

import recuperacion_automatica as ra

TRANSIENT = 'El enlace no devolvió un PDF oficial válido'


@pytest.fixture(autouse=True)
def _no_log(monkeypatch):
    # Never write timing telemetry into the real data folder.
    monkeypatch.setattr(ra, '_log_tiempo', lambda *a, **k: None)


@pytest.fixture
def pdf(tmp_path):
    path = tmp_path / 'boleta.pdf'
    path.write_bytes(b'%PDF-1.4 fake')
    return path


def test_waits_before_first_query(pdf):
    calls = []

    def obtener(venta_id):
        calls.append('obtener')
        return pdf

    result = ra.recuperar_con_espera(1, dormir=lambda s: calls.append(f'dormir {s}'), obtener=obtener)
    assert result == pdf
    assert calls == [f'dormir {ra.ESPERA_INICIAL_SEGUNDOS}', 'obtener']


def test_retry_schedule_after_first_failure_is_unchanged(pdf):
    sleeps = []
    results = [RuntimeError(TRANSIENT), pdf]

    def obtener(venta_id):
        item = results.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    ra.recuperar_con_espera(1, dormir=sleeps.append, obtener=obtener)
    assert sleeps == [ra.ESPERA_INICIAL_SEGUNDOS, 0.5]


def test_non_transient_error_stops_without_more_queries():
    sleeps, count = [], []

    def obtener(venta_id):
        count.append(1)
        raise RuntimeError('credenciales inválidas')

    with pytest.raises(RuntimeError):
        ra.recuperar_con_espera(1, dormir=sleeps.append, obtener=obtener)
    assert len(count) == 1
    assert sleeps == [ra.ESPERA_INICIAL_SEGUNDOS]


def test_gives_up_after_all_attempts_with_same_message():
    count = []

    def obtener(venta_id):
        count.append(1)
        raise RuntimeError(TRANSIENT)

    with pytest.raises(RuntimeError, match='NO registrar otra venta'):
        ra.recuperar_con_espera(1, dormir=lambda s: None, obtener=obtener)
    assert len(count) == len(ra.ESPERAS_SEGUNDOS) + 1


def test_initial_wait_is_1_3_seconds():
    assert ra.ESPERA_INICIAL_SEGUNDOS == 1.3
