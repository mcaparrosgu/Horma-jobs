"""Spec 015, T28 (RF-15.35), y spec 011, T54 (RF-15.21): la versión única de la política (D-311), con las
alertas de empleo, el correo de ofertas, la lectura de respuestas (D-440) y los lotes (RF-17.47)."""
from pathlib import Path

from horma.web import legal

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _texto(nombre: str) -> str:
    return " ".join((ESTATICOS / nombre).read_text(encoding="utf-8").split())


def test_sube_de_version_y_dice_que_cambia():
    assert legal.POLITICA["version"] > "2026-12-26"
    for tema in ("alertas de empleo", "correo con tus ofertas", "respuesta", "Anthropic"):
        assert tema in legal.POLITICA["cambios"], tema


def test_explica_las_alertas_de_empleo():
    t = _texto("privacidad.html")
    for frase in ("<h2>Si traes tus alertas de empleo</h2>", "ni se envía a ningún modelo de IA",
                  "solo tuyas", "30 días más tarde", "salvo las alertas de empleo"):
        assert frase in t, frase


def test_explica_el_correo_de_ofertas_y_la_lectura_de_respuestas():
    t = _texto("privacidad.html")
    for frase in ("<h2>Si pides el correo con tus ofertas</h2>", "nunca tu CV ni tu perfil",
                  "lo apagamos", "solo para decir si es una confirmación, una entrevista, un rechazo",
                  "Se le envía sin tu nombre completo ni tu contacto"):
        assert frase in t, frase
    assert "Ningún modelo de IA lee estos correos" not in t


def test_lleva_las_dos_frases_de_los_lotes():
    t = _texto("privacidad.html")
    assert ("Anthropic puede conservar lo que le enviamos hasta 30 días; si sus sistemas lo marcan por un "
            "posible uso indebido, hasta 2 años.") in t
    assert ("Con un pase, si has entrado en los últimos días, comparamos tu perfil con las ofertas nuevas "
            "cuando llegan, aunque ese día no entres, para que las encuentres ya puntuadas. Tu perfil va a "
            "Anthropic sin tu nombre completo ni tu contacto.") in t


def test_proveedores_dice_lo_que_reciben_amazon_y_anthropic():
    t = _texto("proveedores.html")
    amazon = t.split("Amazon Web Services")[1].split("</tr>")[0]
    anthropic = t.split("<td>Anthropic</td>")[1].split("</tr>")[0]
    assert "correo con tus ofertas" in amazon
    assert "correo de una empresa a la que has enviado" in anthropic
