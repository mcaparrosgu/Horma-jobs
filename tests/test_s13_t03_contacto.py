"""Spec 013 · T03: contacto en Perfil, guardado aparte y fuera del modelo (RF-13.24, NFR-04, D-039)."""
import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401
from test_f3_t08_t09_flujos import APROBADO, CARTA, _correr, _cv

from horma.schemas.contacto import Contacto
from horma.web.services import contacto as servicio

pytestmark = pytest.mark.bd

DATOS = {"nombre": "Ana Inventada", "correo": "ana.inventada@example.test", "telefono": "+34 600 111 222",
         "ciudad": "Zaragoza", "linkedin": "https://www.linkedin.com/in/ana-inventada"}


def test_sin_contacto_todo_viene_vacio(app):  # noqa: F811
    c, _, _ = entrar(app)
    assert c.get("/api/perfil/contacto").json() == {"nombre": None, "correo": None, "telefono": None,
                                                    "ciudad": None, "linkedin": None}


def test_se_guarda_y_se_lee(app):  # noqa: F811
    c, h, _ = entrar(app)
    assert c.put("/api/perfil/contacto", json=DATOS, headers=h).status_code == 200
    assert c.get("/api/perfil/contacto").json() == DATOS


def test_los_espacios_y_los_vacios_se_limpian(app):  # noqa: F811
    c, h, _ = entrar(app)
    sucio = {"correo": "  ", "telefono": " 600  111 222 ", "ciudad": ""}
    r = c.put("/api/perfil/contacto", json=sucio, headers=h)
    assert r.json() == {"nombre": None, "correo": None, "telefono": "600 111 222", "ciudad": None,
                        "linkedin": None}


@pytest.mark.parametrize("campo,valor", [("correo", "sin-arroba"), ("telefono", "llámame"),
                                         ("linkedin", "https://otra.web/ana")])
def test_un_dato_que_no_vale_da_422(app, campo, valor):  # noqa: F811
    c, h, _ = entrar(app)
    assert c.put("/api/perfil/contacto", json={campo: valor}, headers=h).status_code == 422


def test_sin_sesion_o_sin_csrf_no_pasa(app):  # noqa: F811
    c, _, _ = entrar(app)
    assert c.put("/api/perfil/contacto", json=DATOS).status_code in (401, 403)
    anonimo = type(c)(app)
    assert anonimo.get("/api/perfil/contacto").status_code == 401


def test_solo_lo_ve_su_duena(app):  # noqa: F811
    a, ha, _ = entrar(app, "google-A")
    b, _, _ = entrar(app, "google-B")
    a.put("/api/perfil/contacto", json=DATOS, headers=ha)
    assert b.get("/api/perfil/contacto").json()["correo"] is None


def test_la_rls_impide_que_otra_usuaria_lo_cambie_o_lo_lea(app, motor_app):  # noqa: F811
    a, ha, _ = entrar(app, "google-A")
    entrar(app, "google-B")
    a.put("/api/perfil/contacto", json=DATOS, headers=ha)
    with admin() as s:
        ids = [r[0] for r in s.execute(text("select id from usuarias order by id"))]
    with motor_app.begin() as s:
        s.execute(text("select set_config('app.usuaria_id', :u, true)"), {"u": str(ids[1])})
        assert s.execute(text("select contacto from usuarias")).scalars().all() == [{}]
        assert s.execute(text("update usuarias set contacto = '{\"correo\": \"x@y.zz\"}' "
                              "where id = :i"), {"i": ids[0]}).rowcount == 0


def test_el_correo_de_google_prellena_el_contacto_solo_si_esta_vacio(app, motor_app):  # noqa: F811
    _, _, _ = entrar(app)
    with admin() as s:
        uid = s.execute(text("select id from usuarias")).scalar_one()
    servicio.prellenar_correo(motor_app, uid, "ana@gmail.test")
    assert servicio.ver(motor_app, uid).correo == "ana@gmail.test"
    servicio.guardar(motor_app, uid, Contacto(correo="otro@mio.test"))
    servicio.prellenar_correo(motor_app, uid, "ana@gmail.test")
    assert servicio.ver(motor_app, uid).correo == "otro@mio.test"
    servicio.prellenar_correo(motor_app, uid, "no es un correo")   # no rompe ni se guarda
    assert servicio.ver(motor_app, uid).correo == "otro@mio.test"


def test_el_contacto_no_llega_a_ningun_prompt():
    """Una candidatura simulada con el contacto en el estado: ninguna llamada al modelo lo lleva (NFR-04)."""
    contacto = {"correo": DATOS["correo"], "telefono": DATOS["telefono"], "ciudad": DATOS["ciudad"],
                "linkedin": DATOS["linkedin"]}
    e, prov = _correr([_cv(), CARTA, APROBADO], contacto=contacto)
    assert prov.llamadas, "el flujo debía llamar al modelo"
    for ll in prov.llamadas:
        for x in (DATOS["correo"], "600 111 222", "Zaragoza", "linkedin.com/in/ana"):
            assert x not in ll["usuario"] and x not in ll["sistema"]


def test_ninguna_entrada_de_agente_tiene_campo_de_contacto():
    from horma.agents.registry import AGENTES, APARCADOS
    for nombre, agente in {**AGENTES, **APARCADOS}.items():
        assert not ({"contacto", "correo", "telefono", "linkedin"} & set(agente.entrada.model_fields)), nombre


def test_la_pantalla_de_perfil_enseña_el_contacto_y_dice_que_la_ia_no_lo_ve():
    from pathlib import Path
    js = Path("horma/web/static/perfil.js").read_text(encoding="utf-8")
    assert "/api/perfil/contacto" in js and "Tu nombre y contacto" in js and "La IA no los ve" in js
    assert "Teléfono" in js and "LinkedIn (opcional)" in js
