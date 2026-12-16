# ruff: noqa: E501
"""F27 H7: los marcadores tapan fijos con otras agrupaciones, el prefijo 00 y «red: usuario», sin tocar fechas,
importes ni años. Sin base."""
import pytest

from horma.llm.marcadores import reponer, tapar


@pytest.mark.parametrize("tel", [
    "91 123 45 67", "911234567", "91-123-45-67", "91.123.45.67", "912 34 56 78", "93 123 45 67",
    "0044 20 7946 0958", "0034 612 345 678", "+34 91 123 45 67", "+44 20 7946 0958",
])
def test_tapa_telefonos_fijos_y_con_prefijo_00(tel):
    tapado, mapa = tapar(f"Tel: {tel} (tardes)")
    assert tapado == "Tel: [TELEFONO_1] (tardes)"
    assert reponer(tapado, mapa) == f"Tel: {tel} (tardes)"


@pytest.mark.parametrize("texto,fuera", [
    ("github: luciafg", "luciafg"),
    ("GitHub: luciafg", "luciafg"),
    ("Telegram: luciafg", "luciafg"),
    ("Instagram:  @lucia.fg", "lucia.fg"),
    ("Sígueme en @luciafg", "luciafg"),
    ("@luciafg", "luciafg"),
])
def test_tapa_usuarios_de_redes(texto, fuera):
    tapado, mapa = tapar(texto)
    assert fuera not in tapado and "[ENLACE_1]" in tapado
    assert reponer(tapado, mapa) == texto


def test_conserva_el_nombre_de_la_red_y_el_correo_sigue_siendo_correo():
    tapado, _ = tapar("GitHub: luciafg · lucia@inventado.es")
    assert tapado == "GitHub: [ENLACE_1] · [CORREO_1]"


@pytest.mark.parametrize("texto", [
    "Camarera 2019-2023 y 2019 - 2023, 5 años", "Del 12/03/2019 al 30-06-2023", "Salario 1.200 € y 25.000 €/año",
    "Facturó 1.234.567 € en 2022", "Ventas 90 120 340 unidades", "Código postal 28013 (Madrid)",
    "Sala de 120 mesas, turno 8 a 16", "ASP.NET 4.8 y Python 3.12", "Notas: 9,5 y 8,75", "Prioridad 1 2 3 4 5 6 7 8 9",
    "Escribe a @ la oficina", "ratio @2x", "nota: pendiente", "Ponte en contacto: gracias",
])
def test_no_tapa_fechas_importes_ni_anos(texto):
    assert tapar(texto)[0] == texto
