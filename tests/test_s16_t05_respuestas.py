"""Spec 016, T05 (RF-16.13 a 16.19): guardar, editar y borrar respuestas; «Prefiero no contarlo», «Contar algo
más» y el hueco dado por visto."""
import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import (
    IdentidadFalsa,
    archivos,  # noqa: F401
    entrar,
)

from horma.tools.normalizar import normalizar_pregunta
from horma.web.db import sesion_de
from horma.web.main import crear_app

pytestmark = pytest.mark.bd
URL = "/api/entrevista/respuestas"


@pytest.fixture
def app(motor_app, bd_limpia, archivos):  # noqa: F811
    return crear_app(engine=motor_app, identidad=IdentidadFalsa())


def _guardar(c, h, **extra):
    base = {"origen": "entrevista", "catalogo": 4, "pregunta": "¿Dónde?", "respuesta": "Atendía mesas."}
    datos = base | extra
    return c.post(URL, json=datos, headers=h)


def test_la_pregunta_se_normaliza_sin_tildes_signos_ni_mayusculas():
    assert normalizar_pregunta("¿Dónde?") == normalizar_pregunta("donde") == "donde"
    assert normalizar_pregunta("  ¿Qué  hacías, en un día normal? ") == "que hacias en un dia normal"


def test_una_respuesta_con_datos_delicados_se_guarda_sin_esas_lineas(app, motor_app):
    c, h, u = entrar(app, "ana")
    texto = ("Atendía mesas en un bar.\nTengo una enfermedad crónica que me limita.\n"
             "Fecha de nacimiento: 03/05/1980\nLlevaba la caja.")
    r = _guardar(c, h, respuesta=texto)
    assert r.status_code == 201
    datos = r.json()
    assert datos["respuesta"] == "Atendía mesas en un bar.\nLlevaba la caja."
    assert datos["lineas_quitadas"] == ["Tengo una enfermedad crónica que me limita.",
                                        "Fecha de nacimiento: 03/05/1980"]
    with sesion_de(motor_app, u) as s:
        fila = s.execute(text("select r::text from respuestas r")).scalar_one()
    assert "enfermedad" not in fila and "nacimiento" not in fila   # ninguna tabla guarda lo quitado


def test_mas_de_5000_caracteres_da_422(app):
    c, h, _ = entrar(app, "ana")
    assert _guardar(c, h, respuesta="a" * 5001).status_code == 422
    assert _guardar(c, h, respuesta="a" * 5000).status_code == 201


def test_prefiero_no_contarlo_se_guarda_sin_texto(app, motor_app):
    c, h, u = entrar(app, "ana")
    r = _guardar(c, h, prefiere_no=True, respuesta="esto no se guarda")
    assert r.status_code == 201 and r.json()["prefiere_no"] is True and r.json()["respuesta"] == ""
    with sesion_de(motor_app, u) as s:
        assert s.execute(text("select respuesta, prefiere_no from respuestas")).one() == ("", True)


def test_responder_dos_veces_la_misma_clave_actualiza_y_se_puede_editar_y_borrar(app):
    c, h, _ = entrar(app, "ana")
    a = _guardar(c, h, clave="catalogo:4").json()
    b = _guardar(c, h, clave="catalogo:4", respuesta="Ahora con más detalle.").json()
    assert a["id"] == b["id"] and b["respuesta"] == "Ahora con más detalle."
    r = c.put(f"{URL}/{a['id']}", json={"respuesta": "Editada."}, headers=h)
    assert r.status_code == 200 and r.json()["respuesta"] == "Editada."
    assert c.delete(f"{URL}/{a['id']}", headers=h).status_code == 204
    assert c.delete(f"{URL}/{a['id']}", headers=h).status_code == 404
    assert c.get("/api/entrevista").json()["respuestas"] == []


def test_contar_algo_mas_es_origen_contado_y_sin_clave(app):
    c, h, _ = entrar(app, "ana")
    for _ in range(2):
        datos = {"origen": "contado", "pregunta": "Algo más", "respuesta": "Un proyecto."}
        r = c.post(URL, json=datos, headers=h)
        assert r.status_code == 201
    assert len(c.get("/api/entrevista").json()["respuestas"]) == 2


def test_responder_un_hueco_o_no_contarlo_lo_da_por_visto(app, motor_app):
    c, h, u = entrar(app, "ana")
    r = _guardar(c, h, clave="hueco:2019", catalogo=17, hueco={"clave": "hueco:2019", "huella": "abc"})
    assert r.status_code == 201
    r = _guardar(c, h, clave="hueco:2021", catalogo=17, prefiere_no=True,
                 hueco={"clave": "hueco:2021", "huella": "def"})
    assert r.status_code == 201
    with sesion_de(motor_app, u) as s:
        vistos = s.execute(text("select clave, huella from avisos_vistos order by clave")).all()
    assert vistos == [("hueco:2019", "abc"), ("hueco:2021", "def")]


def test_una_usuaria_no_ve_ni_toca_las_respuestas_de_otra(app):
    ca, ha, _ = entrar(app, "ana")
    rid = _guardar(ca, ha).json()["id"]
    cb, hb, _ = entrar(app, "berta")
    assert cb.get("/api/entrevista").json()["respuestas"] == []
    assert cb.put(f"{URL}/{rid}", json={"respuesta": "x"}, headers=hb).status_code == 404
    assert cb.delete(f"{URL}/{rid}", headers=hb).status_code == 404


def test_sin_sesion_o_sin_csrf_se_rechaza(app):
    c, h, _ = entrar(app, "ana")
    assert _guardar(c, {}).status_code in (401, 403)
    c.cookies.clear()
    assert c.get("/api/entrevista").status_code in (401, 403)


def test_una_respuesta_de_ideas_para_medir_logros_es_de_origen_formulario_y_no_se_duplica(app, motor_app):
    """D-301: «Añadir al CV» guarda por puesto y pregunta; volver a pulsar actualiza, no duplica."""
    from horma.web.repositories import entrevista as repo
    c, h, u = entrar(app, "ana")
    datos = {"origen": "formulario", "clave": "logro:abc", "pregunta": "Camarera en Bar Sol: ¿Cuántas mesas?",
             "respuesta": "Llevaba ocho mesas por turno."}
    assert c.post(URL, json=datos, headers=h).status_code == 201
    assert c.post(URL, json={**datos, "respuesta": "Llevaba nueve mesas por turno."},
                  headers=h).status_code == 201
    with sesion_de(motor_app, u) as s:
        fuentes = repo.para_fuentes(s)
    assert [f["respuesta"] for f in fuentes] == ["Llevaba nueve mesas por turno."]
    assert c.post(URL, json={**datos, "origen": "otro"}, headers=h).status_code == 422
