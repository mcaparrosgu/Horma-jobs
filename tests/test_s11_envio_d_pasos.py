"""Spec 011, bloque D, T25 y T28: los pasos del envío contra la base y el portal de mentira."""
import io
import json
import zipfile

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _candidatura, _oferta, _perfil, archivos, entrar  # noqa: F401
from test_s11_envio_b_api import _activar, _con_correo, app  # noqa: F401
from test_s11_envio_c_datos import clave  # noqa: F401

from horma import config
from horma.llm.simulado import ProveedorSimulado
from horma.tools import sigue_abierta
from horma.web.canales.base import FalloDeRed
from horma.web.canales.mentira import CanalDeMentira
from horma.web.db import sesion_de
from horma.web.queue import worker
from horma.web.services import aplicar

pytestmark = pytest.mark.bd
SIN_RESPUESTA = {"respuestas": [], "instrucciones_embebidas": []}


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    monkeypatch.setattr(sigue_abierta, "motivo_cierre", lambda url, **k: None)


@pytest.fixture
def variante(monkeypatch):
    def poner(nombre):
        monkeypatch.setenv("HORMA_PORTAL_PRUEBA", nombre)
        config.ajustes.cache_clear()
    poner("normal")
    yield poner
    config.ajustes.cache_clear()


def _fila(motor, u, envio):
    with sesion_de(motor, u) as s:
        return dict(s.execute(text("select * from envios where id = :i"), {"i": envio}).mappings().one())


def _listo(app_, motor, **extra):
    """Ana, con correo, perfil, envío activado, candidatura preparada y «Envíala por mí» pulsado."""
    c, h, u = entrar(app_, "ana")
    _con_correo(motor, u)
    _perfil(motor, u)
    assert _activar(c, h).status_code == 204
    cid = _candidatura(motor, u, _oferta(motor), **extra)
    assert c.post(f"/api/envio/candidaturas/{cid}", headers=h).status_code == 204
    with sesion_de(motor, u) as s:
        envio = s.execute(text("select id from envios")).scalar_one()
    return c, h, u, cid, envio


def test_de_envia_por_mi_a_enviada_y_sin_repetir(app, motor_app, variante):  # noqa: F811
    c, h, u, cid, envio = _listo(app, motor_app)
    aplicar.avanzar(motor_app)   # encola la preparación
    aplicar.avanzar(motor_app)   # dos veces: una sola tarea
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from tareas where tipo = 'envio'")).scalar_one() == 1
    assert worker.procesar_una(motor_app, ProveedorSimulado([])) == "hecha"
    fila = _fila(motor_app, u, envio)
    assert (fila["estado"], fila["pdf"], fila["portal"]) == ("en_tanda", "comprobado", "mentira")
    assert bytes(fila["cv_pdf"]).startswith(b"%PDF") and fila["enlace_politica"]
    por_campo = {r["campo"]: r for r in fila["respuestas"]}
    assert por_campo["nombre"] == {**por_campo["nombre"], "valor": "Lucía Ramos", "origen": "contacto"}
    assert por_campo["correo"]["origen"] == "direccion" and por_campo["privacidad"]["origen"] == "regla"

    assert aplicar.enviar(motor_app, u, envio) == "enviada"
    fila = _fila(motor_app, u, envio)
    assert b"Gracias" in bytes(fila["captura"]) and fila["enviado_en"] and fila["modo"] == "prueba"
    assert aplicar.enviar(motor_app, u, envio) == "enviada"   # no repite
    with sesion_de(motor_app, u) as s:   # en prueba, la candidatura no cambia (RF-11.16)
        estado = s.execute(text("select estado from candidaturas where id = :i"), {"i": cid}).scalar_one()
    assert estado == "borrador"
    z = zipfile.ZipFile(io.BytesIO(c.get("/api/cuenta/descarga").content))
    assert z.read(f"envios/{envio}/cv.pdf").startswith(b"%PDF")
    assert "captura" not in json.loads(z.read("datos/envios.json"))[0]


def test_se_para_sin_respuesta_y_sigue_al_resolverla(app, motor_app, variante):  # noqa: F811
    variante("pregunta")
    c, h, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([SIN_RESPUESTA]))
    fila = _fila(motor_app, u, envio)
    assert fila["estado"] == "pendiente_de_ti"
    assert [(p["campo"], p["motivo"]) for p in fila["pendientes"]] == [("pregunta", "pregunta")]
    aplicar.avanzar(motor_app)
    assert _fila(motor_app, u, envio)["estado"] == "pendiente_de_ti"   # sigue esperando

    r = c.post(f"/api/envio/pendientes/{envio}", json={"campo": "pregunta", "valor": "20"}, headers=h)
    assert r.status_code == 204
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))   # ya no hace falta el modelo
    fila = _fila(motor_app, u, envio)
    assert fila["estado"] == "en_tanda"
    assert {"campo": "pregunta", "valor": "20", "origen": "tuya"}.items() <= next(
        x for x in fila["respuestas"] if x["campo"] == "pregunta").items()
    assert aplicar.enviar(motor_app, u, envio) == "enviada"


def test_un_dato_no_se_copia_en_claro_y_se_borra_al_enviar(app, motor_app, variante, clave):  # noqa: F811
    variante("dato")
    c, h, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    assert _fila(motor_app, u, envio)["estado"] == "pendiente_de_ti"
    r = c.post(f"/api/envio/pendientes/{envio}", json={"campo": "nacionalidad", "valor": "española"},
               headers=h)
    assert r.status_code == 204
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    assert aplicar.enviar(motor_app, u, envio) == "enviada"
    fila = _fila(motor_app, u, envio)
    assert "española" not in json.dumps(fila["respuestas"], ensure_ascii=False)
    assert b"espa\xc3\xb1ola" not in bytes(fila["captura"])
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select count(*) from datos_envio")).scalar_one() == 0


@pytest.mark.parametrize("nombre, estado, campo", [
    ("consentimiento", "pendiente_de_ti", "boletin"), ("declaracion", "pendiente_de_ti", "revisado"),
    ("captcha", "enviala_tu", None), ("fallo_antes", "pendiente_de_ti", "red"),
])
def test_cada_variante_para_donde_toca(app, motor_app, variante, nombre, estado, campo):  # noqa: F811
    variante(nombre)
    _, _, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    fila = _fila(motor_app, u, envio)
    assert fila["estado"] == estado
    assert [p["campo"] for p in fila["pendientes"]] == ([campo] if campo else [])


def test_un_fallo_antes_reintenta_una_vez(app, motor_app, variante, monkeypatch):  # noqa: F811
    _, _, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    original, intentos = CanalDeMentira.leer_formulario, []

    def falla_una(self, url):
        intentos.append(url)
        if len(intentos) == 1:
            raise FalloDeRed("corte")
        return original(self, url)

    monkeypatch.setattr(CanalDeMentira, "leer_formulario", falla_una)
    assert aplicar.enviar(motor_app, u, envio) == "enviada"
    assert len(intentos) == 2


def test_un_resultado_dudoso_queda_sin_confirmar_y_no_reintenta(app, motor_app, variante):  # noqa: F811
    _, _, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    variante("fallo_despues")
    assert aplicar.enviar(motor_app, u, envio) == "sin_confirmar"
    variante("normal")
    aplicar.avanzar(motor_app)
    assert _fila(motor_app, u, envio)["estado"] == "sin_confirmar"


def test_si_el_worker_murio_enviando_no_se_repite(app, motor_app, variante):  # noqa: F811
    _, _, u, _, envio = _listo(app, motor_app)
    with sesion_de(motor_app, u) as s:
        s.execute(text("update envios set estado = 'enviando' where id = :i"), {"i": envio})
    aplicar.avanzar(motor_app)
    assert _fila(motor_app, u, envio)["estado"] == "sin_confirmar"


def test_tope_diario_y_parar_todo(app, motor_app, variante):  # noqa: F811
    c, h, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    assert c.put("/api/envio/ajustes", json={"tope_diario": 1}, headers=h).status_code == 204
    otra = _candidatura(motor_app, u, _oferta(motor_app, "Camarero"))
    c.post(f"/api/envio/candidaturas/{otra}", headers=h)
    with sesion_de(motor_app, u) as s:
        segundo = s.execute(text("select id from envios where id <> :i"), {"i": envio}).scalar_one()
    aplicar.preparar(motor_app, u, segundo, ProveedorSimulado([]))
    assert aplicar.enviar(motor_app, u, envio) == "enviada"
    assert aplicar.enviar(motor_app, u, segundo) == "en_tanda"   # mañana
    assert c.post("/api/envio/parar", headers=h).status_code == 204
    assert aplicar.enviar(motor_app, u, segundo) == "cancelada"


def test_una_candidatura_con_avisos_para_y_sigue_al_arreglarla(app, motor_app, variante):  # noqa: F811
    _, _, u, cid, envio = _listo(app, motor_app, preparacion="pendiente_de_ti")
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    fila = _fila(motor_app, u, envio)
    assert [p["campo"] for p in fila["pendientes"]] == ["puerta_2"]
    with sesion_de(motor_app, u) as s:
        s.execute(text("update candidaturas set preparacion = 'lista' where id = :i"), {"i": cid})
    aplicar.avanzar(motor_app)
    assert _fila(motor_app, u, envio)["estado"] == "preparando"


def test_oferta_cerrada_la_envia_ella(app, motor_app, variante, monkeypatch):  # noqa: F811
    _, _, u, _, envio = _listo(app, motor_app)
    aplicar.preparar(motor_app, u, envio, ProveedorSimulado([]))
    url = "https://empresa.example/oferta"
    monkeypatch.setattr(aplicar.repo_ofertas, "vigencia_para_redactar",
                        lambda s, i: {"propia": False, "url": url, "cerrada": False})
    monkeypatch.setattr(sigue_abierta, "motivo_cierre", lambda url, **k: "responde 404")
    assert aplicar.enviar(motor_app, u, envio) == "enviala_tu"


def test_con_dos_workers_los_envios_avanzan_en_uno_solo(motor_app, bd_limpia, monkeypatch):
    llamadas = []
    monkeypatch.setattr(aplicar, "avanzar", llamadas.append)
    with worker.periodica(motor_app, "envios") as libre:
        assert libre
        worker.comprobar("envios", motor_app, None, 100.0)   # otro worker, con el cerrojo cogido
    assert llamadas == []
    assert worker.comprobar("envios", motor_app, None, 100.0) == 100.0 and len(llamadas) == 1
    assert worker.comprobar("envios", motor_app, 100.0, 130.0) == 100.0 and len(llamadas) == 1
