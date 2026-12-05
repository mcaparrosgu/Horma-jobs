"""T54 (RF-14.16c, 14.35; D-228, D-236): «a permiso» y «Anotar permiso»."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import ajustes_prueba, app, cliente, entrar  # noqa: F401
from test_s14_t51_cuatro_resultados import calificar
from test_s14_t53_sin_copiar import TEXTO, analizar, fila, recibir

from horma.web.db import sesion_sistema
from horma.web.repositories import ingesta as repo
from horma.web.services import ingesta as servicio

pytestmark = pytest.mark.bd
RUTA = "/api/fuentes/calificaciones/manual"
MOTIVO = "«Sí» escrito por correo al buzón del robot."
PERMISO = {"fecha": "2026-12-04", "quien": "Arbeitnow", "cubre_pago": False}


def web(motor):
    with sesion_sistema(motor) as s:
        return s.execute(text("select web from fuentes where nombre='arbeitnow'")).scalar_one()


def recalificar(motor, **resultado):
    """Como la del worker: guarda la del modelo y aplica sus efectos."""
    from horma.tools import dominio
    d = dominio.de_calificacion(web(motor))
    with sesion_sistema(motor) as s:
        cid = repo.crear_calificacion(s, web(motor), d)
        repo.guardar_calificacion(s, cid, calificar(**resultado))
        servicio.aplicar_calificacion(s, d)


def activar(motor):
    with sesion_sistema(motor) as s:
        s.execute(text("update fuentes set activa=true where nombre='arbeitnow'"))


def fuente(cliente):
    fuentes = cliente.get("/api/ingesta/resumen").json()["fuentes"]
    return next(f for f in fuentes if f["nombre"] == "arbeitnow")


def anotar(cliente, h, motor, **cambios):
    return cliente.post(RUTA, headers=h, json={"url": web(motor), "motivo": MOTIVO,
                                               "permiso": {**PERMISO, **cambios}})


def activar_por_panel(cliente, h):
    f = fuente(cliente)
    fid = f.pop("id")
    for sobra in ("calificacion", "ultima_ejecucion", "ultima_completa", "apta", "a_permiso",
                  "solo_extracto", "sin_copiar", "estado", "motivo_estado"):
        f.pop(sobra, None)
    return cliente.put(f"/api/fuentes/{fid}", headers=h, json={**f, "activa": True})


def test_una_fuente_a_permiso_no_se_activa_y_se_ve_como_tal(cliente, motor_app):
    recalificar(motor_app, limita=True)
    h = entrar(cliente)
    assert fuente(cliente)["a_permiso"] is True
    r = activar_por_panel(cliente, h)
    assert r.status_code == 409 and "«sí» escrito" in r.json()["detail"]


def test_con_el_si_anotado_se_activa_y_guarda_el_texto_entero(cliente, motor_app):
    recalificar(motor_app, limita=True)
    h = entrar(cliente)
    assert anotar(cliente, h, motor_app).status_code == 201
    f = fuente(cliente)
    assert f["apta"] and not f["a_permiso"]
    assert [f["calificacion"][k] for k in ("permiso_fecha", "permiso_quien", "permiso_cubre_pago")] == [
        "2026-12-04", "Arbeitnow", False]
    assert activar_por_panel(cliente, h).status_code == 200
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    assert fila(motor_app, oid)["texto_crudo"] == TEXTO


def test_el_permiso_pide_fecha_quien_y_que_cubre(cliente, motor_app):
    h = entrar(cliente)
    for falta in PERMISO:
        permiso = {k: v for k, v in PERMISO.items() if k != falta}
        r = cliente.post(RUTA, headers=h, json={"url": web(motor_app), "motivo": MOTIVO, "permiso": permiso})
        assert r.status_code == 422, falta
    assert anotar(cliente, h, motor_app, quien="  ").status_code == 422


@pytest.mark.parametrize("nueva", [{"limita": True}, {"permite": False}, {"copiar": True}])
def test_recalificar_no_pisa_un_si_anotado_ni_desactiva(cliente, motor_app, nueva):
    h = entrar(cliente)
    anotar(cliente, h, motor_app)
    activar(motor_app)
    recalificar(motor_app, **nueva)
    f = fuente(cliente)
    assert f["activa"] and f["apta"] and not f["a_permiso"] and not f["sin_copiar"]
    assert f["calificacion"]["permiso_quien"] == "Arbeitnow"


def test_una_activa_que_pasa_a_permiso_se_desactiva_y_sus_ofertas_salen(cliente, motor_app):
    recalificar(motor_app)
    activar(motor_app)
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    recalificar(motor_app, limita=True)
    entrar(cliente)
    assert fuente(cliente)["activa"] is False
    with sesion_sistema(motor_app) as s:
        assert s.execute(text("select count(*) from ofertas where id=:i"), {"i": oid}).scalar_one() == 0


def test_el_si_devuelve_el_texto_a_lo_que_estaba_sin_copiar(cliente, motor_app):
    recalificar(motor_app, copiar=True)
    activar(motor_app)
    oid = recibir(motor_app)["id"]
    analizar(motor_app, oid)
    h = entrar(cliente)
    anotar(cliente, h, motor_app)
    f = fila(motor_app, oid)
    assert not f["sin_copiar"] and not f["sin_texto_completo"]
    recibir(motor_app)  # la primera pasada tras el «sí»: la misma oferta
    f = fila(motor_app, oid)
    assert f["texto_crudo"] == TEXTO and f["analisis"] == "hecho"
