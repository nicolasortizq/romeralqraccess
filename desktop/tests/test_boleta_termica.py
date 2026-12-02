"""Quantity line of the 80mm thermal receipt (ported from Rodrigo's v2.10.23)."""
import pytest

from boleta_termica_romeral import linea_cantidad


@pytest.mark.parametrize('tipo,cantidad,total,esperado', [
    ('Camping', 4, 60000, ('4 personas x $15.000', 9)),
    ('Cabañas', 1, 45000, ('1 persona x $45.000', 9)),
    # 'Alojamiento' is the legacy stored name for Cabañas in old sales.
    ('Alojamiento', 2, 50000, ('2 personas x $25.000', 9)),
    ('Grupos especiales', 3, 10000, ('3 personas - promedio aprox. $3.333', 8)),
    ('Entrada General', 1, 12000, ('Cantidad: 1 persona', 9)),
    ('Piscina Temperada', 3, 45000, ('Cantidad: 3 personas', 9)),
    ('Camping', 0, 0, ('Cantidad: 0 personas', 9)),
])
def test_linea_cantidad(tipo, cantidad, total, esperado):
    assert linea_cantidad(tipo, cantidad, total) == esperado
