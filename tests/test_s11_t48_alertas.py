"""Spec 011, T48: lectores de las alertas de Indeed e InfoJobs (RF-11.36b, 11.36c, 11.36g).
Correos inventados (`tests/fixtures/alertas/`): sin red, base ni modelo."""
import email
import importlib.util
import shutil
from dataclasses import astuple
from email import policy
from pathlib import Path

from horma.tools.alertas import indeed, infojobs
from horma.tools.alertas.base import limpiar

RAIZ = Path(__file__).resolve().parent.parent
CORREOS = RAIZ / "tests" / "fixtures" / "alertas"
PROHIBIDO = ("Fulana", "secreto", "link.push", "/clk", "@", "976 12 34 56", "ficticia.example")


def correo(nombre: str):
    with open(CORREOS / f"{nombre}.eml", "rb") as f:
        return email.message_from_binary_file(f, policy=policy.default)


def _sin_datos_del_correo(ofertas) -> None:
    salida = " ".join(str(v) for o in ofertas for v in astuple(o))
    for texto in PROHIBIDO:
        assert texto not in salida


def test_indeed_saca_los_campos_y_construye_el_enlace_desde_el_id():
    primera, segunda, tercera = indeed.leer(correo("indeed"))
    assert (primera.portal, primera.id_externo) == ("indeed", "0123456789abcdef")
    assert primera.titulo == "Auxiliar administrativa"
    assert primera.empresa == "Gestiones Ficticias"
    assert primera.lugar == "Zaragoza, Zaragoza provincia"
    assert primera.salario == "De 18.000 € a 20.000 € al año"
    assert primera.extracto.startswith("Registro de documentos.")
    assert "hace 2 días" not in primera.extracto and "Solicitud" not in primera.extracto
    assert primera.enlace == "https://es.indeed.com/viewjob?jk=0123456789abcdef"
    assert (segunda.id_externo, segunda.enlace, segunda.salario) == ("", "", "")
    assert segunda.extracto == "Atención al público."
    assert len(tercera.extracto) <= 500
    _sin_datos_del_correo([primera, segunda, tercera])


def test_infojobs_saca_los_campos_sin_enlace():
    primera, segunda = infojobs.leer(correo("infojobs"))
    assert (primera.portal, primera.titulo) == ("infojobs", "Administrativa de facturación")
    assert (primera.empresa, primera.lugar) == ("Cuentas Ficticias, S.L.", "Zaragoza")
    assert primera.salario == "18.000€ - 21.000€ Bruto/año"
    assert (segunda.titulo, segunda.lugar, segunda.salario) == ("Recepcionista", "Jaca", "")
    assert [o.enlace + o.id_externo for o in (primera, segunda)] == ["", ""]
    _sin_datos_del_correo([primera, segunda])


def test_un_correo_sin_la_parte_que_lee_no_da_ofertas():
    solo_texto = email.message_from_string("Content-Type: text/plain\n\nHola", policy=policy.default)
    assert infojobs.leer(solo_texto) == []
    assert indeed.leer(solo_texto) == []


def test_limpiar_quita_correos_telefonos_y_enlaces_y_conserva_los_salarios():
    sucio = "Llama al +34 600 123 123 o al 600-12-31-23, a.b@c.es, www.x.es. De 18.000 € a 20.000 €"
    limpio = limpiar(sucio)
    assert "600" not in limpio and "@" not in limpio and "www" not in limpio
    assert "De 18.000 € a 20.000 €" in limpio


def medidor():
    ruta = RAIZ / "scripts" / "medir_alertas.py"
    spec = importlib.util.spec_from_file_location("medir_alertas", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_medir_alertas_escribe_solo_recuentos(tmp_path, capsys):
    modulo = medidor()
    for nombre in ("indeed", "infojobs"):
        shutil.copy(CORREOS / f"{nombre}.eml", tmp_path)
    resumen = modulo.medir(tmp_path)
    assert (resumen["indeed"]["anunciadas"], resumen["indeed"]["leidas"]) == (3, 3)
    assert (resumen["infojobs"]["anunciadas"], resumen["infojobs"]["leidas"]) == (2, 2)
    assert resumen["indeed"]["salario"] == 1
    modulo.main([str(tmp_path)])
    salida = capsys.readouterr().out
    assert "indeed" in salida and "100" in salida
    for dato in ("Auxiliar", "Ficticias", "Zaragoza"):
        assert dato not in salida
