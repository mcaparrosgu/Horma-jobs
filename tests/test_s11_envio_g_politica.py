"""Spec 011, T40 (RF-15.21; D-311 y D-321): la versión única del paso 7 nombra el envío, la dirección de Horma,
su copia, los 30 días y los signos del dictado."""
from pathlib import Path

from horma.web import legal

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _texto(nombre: str) -> str:
    return " ".join((ESTATICOS / nombre).read_text(encoding="utf-8").split())


def test_la_politica_nombra_el_envio_la_direccion_la_copia_los_30_dias_y_los_signos():
    assert legal.POLITICA["version"] > "2026-12-09"
    for tema in ("envía por ti", "dirección de Horma", "dictar"):
        assert tema in legal.POLITICA["cambios"]
    t = _texto("privacidad.html")
    for frase in ("Horma envía por ti", "modo de prueba", "tu dirección de Horma", "una copia",
                  "a los 30 días", "Ningún modelo de IA lee", "pone los signos", "no cambia ninguna palabra"):
        assert frase in t


def test_proveedores_nombra_a_amazon_en_irlanda_para_el_correo():
    t = _texto("proveedores.html")
    assert "Amazon Web Services" in t and "Irlanda" in t
