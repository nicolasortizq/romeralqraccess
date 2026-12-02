"""Sale-type constants shared by the gate app and the boleta TXT generator.

Never imports `romeral` (see conftest.py).
"""
import pytest

from integracion_facturacion import VentaBoleta, generar_txt
from tipos_venta import TIPO_VENTA_ONLINE, TIPOS_TARIFA_MANUAL, TIPOS_VENTA_VALIDOS


def test_grupos_especiales_is_a_valid_sale_type():
    VentaBoleta('REF1', 'Grupos especiales', 30, 300000, 'Efectivo', '2026-12-02').validar()


def test_unknown_sale_type_is_still_rejected():
    with pytest.raises(ValueError, match='Modalidad no válida'):
        VentaBoleta('REF1', 'Grupo', 30, 300000, 'Efectivo', '2026-12-02').validar()


def test_grupos_especiales_dte_description_fits_for_999_people():
    txt = generar_txt(VentaBoleta('REF1', 'Grupos especiales', 999, 9990000, 'Efectivo', '2026-12-02'))
    assert 'Grupos especiales - 999 persona(s)' in txt


def test_manual_rate_types_include_grupos_especiales():
    assert TIPOS_TARIFA_MANUAL == ('Cabañas', 'Camping', 'Grupos especiales')


def test_online_sale_type_is_a_valid_type():
    assert TIPO_VENTA_ONLINE in TIPOS_VENTA_VALIDOS
