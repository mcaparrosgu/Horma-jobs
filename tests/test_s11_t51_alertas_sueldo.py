"""Spec 011, T51: las cifras de la línea de sueldo de una alerta (RF-11.36b). Sin base, red ni modelo."""
import pytest

from horma.web.services.alertas import _sueldo


@pytest.mark.parametrize("texto, minimo, maximo", [
    ("De 18.000 € a 20.000 € al año", 18000, 20000),
    ("18.000€ - 21.000€ Bruto/año", 18000, 21000),
    ("18.000 - 21.000 € bruto/año en 14 pagas", 18000, 21000),
    ("30 K € - 40 K €", 30000, 40000),
    ("12,50 € por hora", 12.5, None),
    ("Hasta 24.000 € al año", None, 24000),
])
def test_las_cifras_en_euros(texto, minimo, maximo):
    s = _sueldo(texto)
    assert (s.minimo, s.maximo) == (minimo, maximo)


@pytest.mark.parametrize("texto", ["", "Salario según convenio", "14 pagas", "Sueldo en € a convenir"])
def test_sin_cifra_no_hay_sueldo(texto):
    assert _sueldo(texto) is None
