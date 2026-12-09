"""015, T18 (RF-15.14): «Borrar esta candidatura» borra la candidatura, sus eventos y sus tareas; otra suya
no cambia; sin sesión, 401; con la de otra, 404."""
import pytest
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

pytestmark = pytest.mark.bd


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _dos(app, motor):
    c, h, u = entrar(app, "ana")
    _perfil(motor, u)
    base = _cv_base(motor, u)
    ids = [_candidatura(motor, u, _oferta(motor, f"Puesto {i}"), base) for i in (1, 2)]
    with sesion_de(motor, u) as s:
        for i in ids:
            s.execute(text("insert into candidatura_eventos (usuaria_id, candidatura_id, tipo) "
                           "values (:u, :c, 'nota')"), {"u": u, "c": i})
            s.execute(text("insert into tareas (usuaria_id, tipo, entidad_id, tope_coste) "
                           "values (:u, 'candidatura', :c, 1)"), {"u": u, "c": i})
    return c, h, u, ids


def _cuenta(motor, tabla, col, i):
    with motor.connect() as c:
        return c.execute(text(f"select count(*) from {tabla} where {col} = :i"), {"i": i}).scalar_one()


def test_borra_la_candidatura_con_sus_eventos_y_tareas_y_la_otra_sigue(app, motor_app, motor_migrador):
    c, h, u, (a, b) = _dos(app, motor_app)
    assert c.delete(f"/api/candidaturas/{a}", headers=h).status_code == 204
    assert c.get(f"/api/candidaturas/{a}").status_code == 404
    assert _cuenta(motor_migrador, "candidaturas", "id", a) == 0
    assert _cuenta(motor_migrador, "candidatura_eventos", "candidatura_id", a) == 0
    assert _cuenta(motor_migrador, "tareas", "entidad_id", a) == 0
    assert _cuenta(motor_migrador, "candidaturas", "id", b) == 1   # la otra, intacta
    assert _cuenta(motor_migrador, "candidatura_eventos", "candidatura_id", b) == 1


def test_sin_sesion_401_y_con_la_de_otra_404(app, motor_app):
    from fastapi.testclient import TestClient
    c, h, u, (a, _) = _dos(app, motor_app)
    assert TestClient(app).delete(f"/api/candidaturas/{a}").status_code == 401
    cb, hb, _ = entrar(app, "berta")
    assert cb.delete(f"/api/candidaturas/{a}", headers=hb).status_code == 404
    assert c.get(f"/api/candidaturas/{a}").status_code == 200
