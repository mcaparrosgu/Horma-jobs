"""F27 H5 (RF-15.9, 15.10): pedir la baja cierra también las otras sesiones y las tareas en curso.
La cuenta cerrada se lee de la base en cada petición, no de la cookie de quien la pidió."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import IdentidadFalsa, archivos, entrar  # noqa: F401

from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.queue import worker

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def test_otra_sesion_abierta_deja_de_entrar_al_pedir_la_baja(app):
    c1, h1, _ = entrar(app, "ana")
    c2, _h2, _ = entrar(app, "ana")   # otro navegador, misma cuenta
    assert c2.get("/api/yo").status_code == 200
    assert c1.post("/api/cuenta/baja", headers=h1, json={"confirmacion": "borrar"}).status_code == 204
    assert c2.get("/api/yo").status_code == 403          # la API ya no le responde
    assert c2.get("/ofertas").headers["location"] == "/recuperar"   # y las pantallas la llevan a recuperar
    assert c2.get("/recuperar").status_code == 200


def test_al_recuperar_desde_otra_sesion_la_primera_vuelve_a_entrar(app):
    c1, h1, _ = entrar(app, "ana")
    c2, _h2, _ = entrar(app, "ana")
    c1.post("/api/cuenta/baja", headers=h1, json={"confirmacion": "borrar"})
    assert c2.get("/api/yo").status_code == 403
    c3 = TestClient(app, follow_redirects=False)
    assert c3.get("/auth/google/callback?code=ana").headers["location"] == "/recuperar"
    csrf = c3.get("/api/cuenta/baja").json()["csrf"]
    assert c3.post("/api/cuenta/recuperar", headers={"X-CSRF-Token": csrf}).status_code == 204
    assert c2.get("/api/yo").status_code == 200           # la marca de la cookie no se queda pegada


def test_otra_usuaria_no_se_ve_afectada(app):
    c1, h1, _ = entrar(app, "ana")
    cb, _hb, _ = entrar(app, "berta")
    c1.post("/api/cuenta/baja", headers=h1, json={"confirmacion": "borrar"})
    assert cb.get("/api/yo").status_code == 200


class _Manejador:
    guardado = False

    def guardar(self, s, tarea, estado):
        _Manejador.guardado = True

    def marcar_error(self, s, tarea, motivo):
        pass


def test_una_tarea_en_curso_al_pedir_la_baja_no_guarda_su_resultado(app, motor_app, motor_migrador):
    c, h, u = entrar(app, "ana")
    with sesion_de(motor_app, u) as s:
        t = s.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste, estado) "
                           "values (:u, 'perfilar', 1, 1, 'en_curso') returning id"), {"u": u}).scalar_one()
    c.post("/api/cuenta/baja", headers=h, json={"confirmacion": "borrar"})
    tarea = {"id": t, "usuaria_id": u, "tipo": "perfilar", "sola": False, "intentos": 1,
             "tope_reintentos": 3, "tope_coste": 1.0, "coste_acumulado": 0.0}
    sesion = lambda: sesion_de(motor_app, u)   # noqa: E731
    assert worker._cerrar_tarea(sesion, _Manejador(), tarea, {"ok": 1}, None, 0.0) == "error"
    assert _Manejador.guardado is False
    with motor_migrador.connect() as m:
        fila = m.execute(text("select estado, motivo_error from tareas where id = :t"), {"t": t}).one()
    assert tuple(fila) == ("error", "cuenta cerrada")
