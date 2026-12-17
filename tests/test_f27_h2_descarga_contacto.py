"""F27 · H2: «Descargar mis datos» lleva también su contacto (RF-15.8, arts. 15 y 20 del RGPD).
`cuenta.json` se compone con una función pura: se prueba sin base. También el identificador de Google
(D-368: es suyo y solo lo descarga ella tras entrar)."""
import json
from datetime import datetime

from horma.web.services.cuenta import cuenta_json

FILA = {"id": 7, "creada_en": datetime(2026, 11, 2, 9, 30), "ultima_entrada": datetime(2026, 12, 14, 8, 0),
        "politica_version": 3, "politica_vista_en": datetime(2026, 12, 1, 10, 0), "google_sub": "google-A",
        "contacto": {"nombre": "Lucía Fernández", "correo": "lucia@correo.es", "telefono": "+34 612 34 56 78",
                     "direccion": "C/ Mayor 12"}}


def test_cuenta_json_lleva_el_contacto_y_las_fechas_legibles():
    datos = json.loads(cuenta_json(FILA))
    assert datos["contacto"]["correo"] == "lucia@correo.es"
    assert datos["contacto"]["nombre"] == "Lucía Fernández"
    assert datos["creada_en"].startswith("2026-11-02") and datos["politica_version"] == 3
    assert datos["google_sub"] == "google-A"


def test_cuenta_json_sin_contacto_guardado_lo_lleva_vacio():
    datos = json.loads(cuenta_json({**FILA, "contacto": None}))
    assert datos["contacto"] == {}
