"""015, T16 (RF-15.9 a 15.12): pedir la baja, recuperar y borrar del todo. Con reloj falso: a los 29 días no
se borra; a los 31 no queda nada suyo y sí la línea sin datos; la otra usuaria sigue intacta."""
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    _candidatura,
    _cv_base,
    _oferta,
    _perfil,
    archivos,  # noqa: F401
    entrar,
)

from horma.web.db import sesion_de
from horma.web.main import crear_app
from horma.web.privacidad.registro import TABLAS
from horma.web.queue import worker
from horma.web.services import cuenta

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _escenario(app, motor, archivos, sub):  # noqa: F811
    c, h, u = entrar(app, sub)
    _perfil(motor, u)
    base = _cv_base(motor, u)
    _candidatura(motor, u, _oferta(motor, f"Puesto de {sub}"), base)
    archivos.mkdir(parents=True, exist_ok=True)
    (archivos / f"{sub}.pdf").write_bytes(b"%PDF-1")
    with sesion_de(motor, u) as s:
        s.execute(text("insert into cv_archivos (usuaria_id, nombre, nombre_original, ruta, tipo, clase, "
                       "tamano) values (:u, 'cv', 'cv.pdf', :r, 'pdf', 'fuente', 6)"),
                  {"u": u, "r": f"{sub}.pdf"})
        s.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste) "
                       "values (:u, 'perfilar', 1, 1)"), {"u": u})
    return c, h, u


def _filas(motor_migrador, u):
    with motor_migrador.connect() as c:
        total = 0
        for t in TABLAS:
            if t.via == "usuaria_id":
                total += c.execute(text(f"select count(*) from {t.nombre} where usuaria_id = :u"),
                                   {"u": u}).scalar_one()
        return total


def test_pedir_la_baja_cierra_la_sesion_y_se_puede_recuperar(app, motor_app, motor_migrador,
                                                             archivos):  # noqa: F811
    c, h, u = _escenario(app, motor_app, archivos, "ana")
    assert c.post("/api/cuenta/baja", headers=h, json={"confirmacion": "hola"}).status_code == 422
    assert c.post("/api/cuenta/baja", headers=h, json={"confirmacion": "Borrar"}).status_code == 204
    assert c.get("/api/yo").status_code == 401   # la sesión se cerró
    with motor_migrador.connect() as m:
        estado = m.execute(text("select estado from tareas where usuaria_id = :u"),
                           {"u": u}).scalar_one()
    assert estado == "error"   # lo pendiente se canceló
    c2 = TestClient(app, follow_redirects=False)   # entra de nuevo: va a la pantalla de recuperar
    r = c2.get("/auth/google/callback?code=ana")
    assert r.status_code == 302 and r.headers["location"] == "/recuperar"
    assert c2.get("/api/perfil/contacto").status_code == 403   # con la baja, solo puede recuperar
    assert c2.get("/ofertas").headers["location"] == "/recuperar"
    d = c2.get("/api/cuenta/baja").json()
    en_30_dias = (datetime.now(UTC) + timedelta(days=30)).date().isoformat()
    assert d["cerrada"] is True and d["se_borra_el"] == en_30_dias
    assert c2.post("/api/cuenta/recuperar", headers={"X-CSRF-Token": d["csrf"]}).status_code == 204
    assert c2.get("/api/yo").status_code == 200   # todo vuelve como estaba
    assert _filas(motor_migrador, u) > 0


def test_con_la_baja_pedida_no_se_encola_nada(app, motor_app, archivos):  # noqa: F811
    from horma.web.db import sesion_sistema
    from horma.web.services import presupuesto
    c, h, u = _escenario(app, motor_app, archivos, "ana")
    c.post("/api/cuenta/baja", headers=h, json={"confirmacion": "borrar"})
    with pytest.raises(presupuesto.SinPresupuesto), sesion_sistema(motor_app) as s:
        presupuesto.encolar(s, u, "perfilar", 1, 1.0, 3)


def test_a_los_30_dias_se_borra_todo_lo_suyo_y_nada_de_otra(app, motor_app, motor_migrador,
                                                            archivos):  # noqa: F811
    ca, ha, ua = _escenario(app, motor_app, archivos, "ana")
    cb, hb, ub = _escenario(app, motor_app, archivos, "berta")
    ca.post("/api/cuenta/baja", headers=ha, json={"confirmacion": "borrar"})
    ahora = datetime.now(UTC)
    with motor_migrador.begin() as m:
        m.execute(text("update usuarias set baja_pedida_en = :t where id = :u"),
                  {"t": ahora - timedelta(days=29), "u": ua})
    assert worker.comprobar("bajas", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert _filas(motor_migrador, ua) > 0   # a los 29 días, todavía no
    with motor_migrador.begin() as m:
        m.execute(text("update usuarias set baja_pedida_en = :t where id = :u"),
                  {"t": ahora - timedelta(days=31), "u": ua})
    assert worker.comprobar("bajas", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert _filas(motor_migrador, ua) == 0
    assert not (archivos / "ana.pdf").exists()
    with motor_migrador.connect() as m:
        assert m.execute(text("select count(*) from usuarias where id = :u"), {"u": ua}).scalar_one() == 0
        assert m.execute(text("select usuaria_numero from cuentas_borradas")).scalars().all() == [ua]
    assert _filas(motor_migrador, ub) > 0 and (archivos / "berta.pdf").exists()   # la otra, intacta
    assert cuenta.descargar(motor_app, ub)   # y sigue pudiendo descargar lo suyo


def test_inactividad_avisa_a_los_12_meses_se_anula_al_entrar_y_borra_al_mes(app, motor_app, motor_migrador,
                                                                           archivos):  # noqa: F811
    c, h, u = _escenario(app, motor_app, archivos, "ana")
    ahora = datetime.now(UTC)

    def poner(**kw):
        with motor_migrador.begin() as m:
            m.execute(text("update usuarias set ultima_entrada = :e, aviso_inactividad_en = :a "
                           "where id = :u"),
                      {"e": kw["entrada"], "a": kw.get("aviso"), "u": u})

    def aviso():
        with motor_migrador.connect() as m:
            return m.execute(text("select aviso_inactividad_en from usuarias where id = :u"),
                             {"u": u}).scalar_one()

    poner(entrada=ahora - timedelta(days=360))   # 11 meses y pico: nada
    assert worker.comprobar("inactividad", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert aviso() is None
    poner(entrada=ahora - timedelta(days=370))   # más de 12 meses: se anota el aviso
    assert worker.comprobar("inactividad", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert aviso() is not None
    assert worker.comprobar("bajas", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert _filas(motor_migrador, u) > 0   # recién avisada: todavía no se borra
    c2 = TestClient(app, follow_redirects=False)
    c2.get("/auth/google/callback?code=ana")   # entra: el aviso se anula
    assert aviso() is None
    poner(entrada=ahora - timedelta(days=400), aviso=ahora - timedelta(days=32))   # más de un mes, sea cual sea
    assert worker.comprobar("bajas", motor_app, None, 0.0, reloj=lambda: ahora) == 0.0
    assert _filas(motor_migrador, u) == 0
