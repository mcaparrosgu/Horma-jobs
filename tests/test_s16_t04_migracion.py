"""Spec 016, T04: tablas `entrevistas` y `respuestas` y `ajustes_perfil.entrevista_dificiles`."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from horma.web.db import sesion_de, sesion_sin_usuaria
from horma.web.privacidad import registro

pytestmark = pytest.mark.bd


def _dos_usuarias(motor_app):
    with sesion_sin_usuaria(motor_app) as s:
        a = s.execute(text("select obtener_o_crear_usuaria('google-A')")).scalar_one()
        b = s.execute(text("select obtener_o_crear_usuaria('google-B')")).scalar_one()
    return a, b


def _respuesta(s, u, clave="catalogo:4", texto="Atendía mesas"):
    return s.execute(text(
        "insert into respuestas (usuaria_id, origen, clave, catalogo, pregunta, pregunta_normalizada, "
        "respuesta) values (:u, 'entrevista', :c, 4, '¿Dónde?', 'donde', :t) returning id"),
        {"u": u, "c": clave, "t": texto}).scalar_one()


def test_las_dos_tablas_estan_en_el_registro_y_cumplen_rt22(motor_migrador):
    assert {"entrevistas", "respuestas"} <= registro.NOMBRES
    orden = [t.nombre for t in registro.TABLAS]
    assert orden.index("respuestas") < orden.index("entrevistas") < orden.index("ofertas")
    with motor_migrador.connect() as c:
        assert registro.incumplimientos(c) == []


def test_otra_usuaria_no_lee_ni_escribe_en_las_dos(motor_app, bd_limpia):
    a, b = _dos_usuarias(motor_app)
    with sesion_de(motor_app, a) as s:
        eid = s.execute(text("insert into entrevistas (usuaria_id, tipo, catalogo_version, preguntas) "
                             "values (:u, 'inicial', 1, '[]') returning id"), {"u": a}).scalar_one()
        _respuesta(s, a)
    with sesion_de(motor_app, b) as s:
        assert s.execute(text("select count(*) from respuestas")).scalar_one() == 0
        assert s.execute(text("select count(*) from entrevistas")).scalar_one() == 0
        assert s.execute(text("delete from respuestas")).rowcount == 0
    with pytest.raises(DBAPIError), sesion_de(motor_app, b) as s:
        s.execute(text("insert into respuestas (usuaria_id, origen, catalogo, pregunta, "
                       "pregunta_normalizada, respuesta) "
                       "values (:u, 'entrevista', 5, 'p', 'p', 'x')"), {"u": a})
    assert eid


def test_la_clave_es_unica_por_usuaria_y_los_contados_sin_clave_se_repiten(motor_app, bd_limpia):
    a, b = _dos_usuarias(motor_app)
    with sesion_de(motor_app, b) as s:
        _respuesta(s, b)   # la misma clave en otra usuaria vale
    with pytest.raises(IntegrityError), sesion_de(motor_app, a) as s:
        _respuesta(s, a)
        _respuesta(s, a)
    with sesion_de(motor_app, a) as s:
        for _ in range(2):
            s.execute(text("insert into respuestas (usuaria_id, origen, pregunta, pregunta_normalizada, "
                           "respuesta) "
                           "values (:u, 'contado', 'p', 'p', 'x')"), {"u": a})


def test_origen_y_tipo_solo_admiten_sus_valores(motor_app, bd_limpia):
    a, _ = _dos_usuarias(motor_app)
    with pytest.raises(IntegrityError), sesion_de(motor_app, a) as s:
        s.execute(text("insert into respuestas (usuaria_id, origen, pregunta, pregunta_normalizada, "
                           "respuesta) "
                       "values (:u, 'otro', 'p', 'p', 'x')"), {"u": a})
    with pytest.raises(IntegrityError), sesion_de(motor_app, a) as s:
        s.execute(text("insert into entrevistas (usuaria_id, tipo, catalogo_version, preguntas) "
                       "values (:u, 'rara', 1, '[]')"), {"u": a})


def test_preguntas_dificiles_apagadas_de_fabrica(motor_app, bd_limpia):
    a, _ = _dos_usuarias(motor_app)
    with sesion_de(motor_app, a) as s:
        s.execute(text("insert into ajustes_perfil (usuaria_id) values (:u)"), {"u": a})
        assert s.execute(text("select entrevista_dificiles from ajustes_perfil")).scalar_one() is False
