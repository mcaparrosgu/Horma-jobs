"""Spec 014, bloque I (D-324): contrato, jornada y modalidad desde los campos de cada fuente."""
import json

import httpx
import pytest
from alembic import command
from alembic.config import Config
from conftest import RAIZ
from sqlalchemy import text

from horma.ingesta.datos_oferta import traducir
from horma.schemas.oferta import OfertaExtraida
from horma.tools.normalizar_oferta import normalizar_oferta
from horma.tools.origen_oferta import con_origen
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import ofertas as repo
from horma.web.services import ofertas as servicio

# --- T57: la jornada no es un contrato ----------------------------------------------------------


@pytest.mark.parametrize("contrato, tipo, jornada", [
    ("Media jornada", None, "parcial"),
    ("Full-time", None, "completa"),
    ("Contrato indefinido a jornada completa", "indefinido", "completa"),
    ("Prácticas", "practicas", None),
    ("Algo raro", "otro", None),
    ("Jornada completa o media jornada", None, None),
    (None, None, None),
])
def test_la_jornada_sale_del_contrato(contrato, tipo, jornada):
    n = normalizar_oferta(OfertaExtraida(titulo="Camarera", contrato=contrato))
    assert (n.tipo_contrato, n.jornada) == (tipo, jornada)


@pytest.mark.bd
def test_0068_convierte_ofertas_preferencias_y_reglas_del_envio(bd_migrada, motor_migrador, bd_limpia):
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", bd_migrada[1])
    command.downgrade(cfg, "0067")
    try:
        with motor_migrador.begin() as c:
            u = c.execute(text("select obtener_o_crear_usuaria('g')")).scalar_one()
            o = c.execute(text("insert into ofertas (texto_crudo, estado, tipo_contrato) "
                               "values ('t', 'procesada', 'media_jornada') returning id")).scalar_one()
            c.execute(text("insert into preferencias (usuaria_id, contratos) "
                           "values (:u, '{indefinido,jornada_completa}')"), {"u": u})
            c.execute(text("insert into envio_usuaria (usuaria_id, filtros) values (:u, cast(:f as jsonb))"),
                      {"u": u, "f": json.dumps({"contratos": ["media_jornada", "temporal"]})})
            c.execute(text("update fuentes set estado_incremental = cast(:e as jsonb) "
                           "where nombre in ('jobicy', 'boe', 'manfred', 'lever')"),
                      {"e": json.dumps({"etag": "x", "modificado": "y", "marcas": {"1": "a"}})})
            c.execute(text("update fuentes set estado_incremental = cast(:e as jsonb) "
                           "where nombre='himalayas'"),
                      {"e": json.dumps({"cursor": {"url": "https://himalayas.app/jobs/api?cursor=9"}})})
    finally:
        command.upgrade(cfg, "head")
    with motor_migrador.begin() as c:
        f = c.execute(text("select tipo_contrato, jornada from ofertas where id=:i"), {"i": o}).one()
        assert tuple(f) == (None, "parcial")
        p = c.execute(text("select contratos, jornadas from preferencias")).one()
        assert tuple(p) == (["indefinido"], ["completa"])
        assert c.execute(text("select filtros from envio_usuaria")).scalar_one() == {
            "contratos": ["temporal"], "jornadas": ["parcial"],
            "solo_contrato_dicho": False, "solo_jornada_dicha": False}
        estados = dict(c.execute(text("select nombre, estado_incremental from fuentes "
                                      "where nombre in ('jobicy', 'boe', 'manfred', 'lever', "
                                      "'himalayas')")).all())
        entero = {"etag": "x", "modificado": "y", "marcas": {"1": "a"}}
        # Basta con quitar el 304; solo Manfred salta ofertas por su estado; el cursor de Himalayas no vale.
        assert estados == {"jobicy": {"marcas": {"1": "a"}}, "boe": entero, "lever": entero,
                           "manfred": {}, "himalayas": {}}
        mapeo = c.execute(text("select url, parametros, mapeo from fuentes where nombre='himalayas'")).one()
        assert mapeo.url == "https://himalayas.app/jobs/api/search"
        assert mapeo.parametros == {"country": "ES", "sort": "recent"}
        assert mapeo.mapeo["pagina"] == "page" and "cursor" not in mapeo.mapeo
    with pytest.raises(Exception, match="tipo_contrato"), motor_migrador.begin() as c:
        c.execute(text("insert into ofertas (texto_crudo, estado, tipo_contrato) "
                       "values ('t', 'procesada', 'jornada_completa')"))


# --- T58: el mapa de cada fuente ----------------------------------------------------------------
# Los valores son los que dieron las API reales el 23-dic (Jobicy, Himalayas, Arbeitnow, Workable y
# Teamtailor).
@pytest.mark.parametrize("fuente, campos, esperado", [
    ("jobicy", {"jobType": ["Full-Time"]}, (None, "completa", None)),
    ("jobicy", {"jobType": ["Part-Time"]}, (None, "parcial", None)),
    ("jobicy", {"jobType": ["Full-Time", "Part-Time"]}, (None, None, None)),
    ("jobicy", {"jobType": ["Contract"]}, (None, None, None)),
    ("himalayas", {"employmentType": "Full Time"}, (None, "completa", None)),
    ("himalayas", {"employmentType": "Contractor"}, ("freelance", None, None)),
    ("himalayas", {"employmentType": "Temporary"}, ("temporal", None, None)),
    ("himalayas", {"employmentType": "Intern"}, ("practicas", None, None)),
    ("arbeitnow", {"job_types": ["Experienced", "fulltime permanent"], "remote": False},
     (None, "completa", None)),
    ("arbeitnow", {"job_types": ["Internship"], "remote": True}, ("practicas", None, "remoto")),
    ("arbeitnow", {"job_types": ["Part Time"]}, (None, "parcial", None)),
    ("adzuna", {"contract_type": "permanent", "contract_time": "part_time"},
     ("indefinido", "parcial", None)),
    ("adzuna", {"contract_type": "contract"}, (None, None, None)),
    ("teamtailor", {"remoteStatus": "fully"}, (None, None, "remoto")),
    ("teamtailor", {"remoteStatus": "hybrid"}, (None, None, "hibrido")),
    ("teamtailor", {"remoteStatus": "none"}, (None, None, "presencial")),
    ("teamtailor", {"remoteStatus": "temporary"}, (None, None, None)),
    ("manfred", {"remote": 100}, (None, None, "remoto")),
    ("manfred", {"remote": 40}, (None, None, "hibrido")),
    ("manfred", {"remote": 0}, (None, None, "presencial")),
    ("manfred", {}, (None, None, None)),
    ("lever", {"workplaceType": "on-site", "commitment": "Intern"}, ("practicas", None, "presencial")),
    ("lever", {"workplaceType": "hybrid", "commitment": "Part-time"}, (None, "parcial", "hibrido")),
    ("workable", {"jobtype": "Full-time", "remote": "true"}, (None, "completa", "remoto")),
    ("workable", {"jobtype": "Contract", "remote": "false"}, (None, None, None)),
    ("workable", {"jobtype": "Temporary"}, ("temporal", None, None)),
    ("greenhouse", {"employmentType": "Full Time"}, (None, None, None)),
])
def test_cada_fuente_traduce_sus_campos(fuente, campos, esperado):
    d = traducir(fuente, campos)
    assert (d["contrato"], d["jornada"], d["modalidad"]) == esperado


# --- T59: la fuente gana ------------------------------------------------------------------------
def test_con_origen_conserva_el_dato_de_la_fuente_y_dice_de_donde_sale():
    o = OfertaExtraida(titulo="Camarera", contrato="temporal", modalidad="presencial")
    limpia, origenes = con_origen("Camarera\nContrato temporal y presencial", o,
                                  {"contrato": "indefinido", "modalidad": "hibrido"})
    assert (limpia.contrato, limpia.modalidad, limpia.remoto) == ("indefinido", "hibrido", False)
    assert ("contrato", "Dato de la fuente") in origenes and ("modalidad", "Dato de la fuente") in origenes


def test_sin_dato_de_la_fuente_queda_el_del_analizador():
    limpia, _ = con_origen("Camarera\nContrato temporal", OfertaExtraida(titulo="Camarera",
                                                                         contrato="temporal"), {})
    assert limpia.contrato == "temporal"


def _fuente_activa(motor_migrador):
    with motor_migrador.begin() as c:
        c.execute(text("update fuentes set activa=true where nombre='arbeitnow'"))


def _recibir(engine, datos, texto="Camarera\nContrato temporal en Valencia"):
    return servicio.recibir(engine, texto, fuente="arbeitnow", id_externo="a1", datos=datos)


def _fila(motor, oferta_id):
    with motor.begin() as c:
        return c.execute(text("select tipo_contrato, jornada, modalidad, contrato, remoto, analisis "
                              "from ofertas where id=:i"), {"i": oferta_id}).one()


@pytest.mark.bd
def test_una_reentrega_con_datos_distintos_los_cambia_sin_analizar_otra_vez(motor_app, motor_migrador,
                                                                            bd_limpia):
    _fuente_activa(motor_migrador)
    r = _recibir(motor_app, {"contrato": "indefinido", "jornada": "completa", "modalidad": None})
    f = _fila(motor_migrador, r["id"])
    assert (f.tipo_contrato, f.jornada, f.contrato) == ("indefinido", "completa", "indefinido")
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set analisis='hecho', estado='procesada', modalidad='presencial' "
                       "where id=:i"), {"i": r["id"]})
        c.execute(text("delete from tareas"))
    _recibir(motor_app, {"contrato": "indefinido", "jornada": "parcial", "modalidad": None})
    f = _fila(motor_migrador, r["id"])
    assert (f.jornada, f.modalidad, f.analisis) == ("parcial", "presencial", "hecho")
    with motor_migrador.begin() as c:
        assert c.execute(text("select count(*) from tareas")).scalar_one() == 0
        assert repo_ingesta.conocidas(c, c.execute(text(
            "select id from fuentes where nombre='arbeitnow'")).scalar_one())["datos"] == {
                "a1": {"contrato": "indefinido", "jornada": "parcial", "modalidad": None}}  # no es suya


@pytest.mark.bd
def test_al_reanalizar_se_parte_de_lo_que_da_la_fuente_ahora(motor_app, motor_migrador, bd_limpia):
    _fuente_activa(motor_migrador)
    r = _recibir(motor_app, {"contrato": "indefinido", "jornada": "completa", "modalidad": "remoto"})
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set analisis='hecho', estado='procesada' where id=:i"),
                  {"i": r["id"]})
    _recibir(motor_app, {"contrato": None, "jornada": "completa", "modalidad": None},
             texto="Camarera\nContrato de obra en Madrid")
    f = _fila(motor_migrador, r["id"])
    assert (f.tipo_contrato, f.jornada, f.modalidad, f.contrato, f.analisis) == (
        None, "completa", None, None, "pendiente")
    with motor_migrador.begin() as c:
        assert repo.para_procesar(c, r["id"])["de_fuente"] == {"jornada": "completa"}  # la sigue dando
        c.execute(text("update ofertas set analisis='hecho', estado='procesada' where id=:i"), {"i": r["id"]})
    _recibir(motor_app, {"contrato": None, "jornada": None, "modalidad": None},
             texto="Camarera\nContrato de obra en Sevilla")
    with motor_migrador.begin() as c:  # la que deja de dar no sobrevive al reanálisis
        assert repo.para_procesar(c, r["id"])["de_fuente"] == {}
        assert tuple(c.execute(text("select jornada, de_fuente from ofertas where id=:i"),
                               {"i": r["id"]}).one()) == (None, [])


# --- cada conector entrega los datos ------------------------------------------------------------
def _datos(api):
    return [(x.get("contrato"), x.get("jornada"), x.get("modalidad")) for x in api.extras]


def test_la_api_generica_entrega_los_datos_con_la_oferta_y_solo_reenvia_si_cambian():
    from ingesta_falsa import ApiFalsa, Web, correr, fuente, ofertas

    f = fuente(nombre="himalayas", mapeo={"lista": "jobs", "id": "id", "titulo": "title",
                                          "descripcion": "description", "ubicacion": "location",
                                          "url": "url"})
    cuerpo = ofertas(1)
    cuerpo["jobs"][0]["employmentType"] = "Full Time"
    api = ApiFalsa()
    correr(api, f, Web({"empleo.test/api": cuerpo}))
    assert _datos(api) == [(None, "completa", None)]
    api.datos = {"1": {"contrato": None, "jornada": "completa", "modalidad": None}}
    correr(api, f, Web({"empleo.test/api": cuerpo}))
    assert len(api.publicadas) == 1  # igual: no se vuelve a entregar
    api.datos = {}
    correr(api, f, Web({"empleo.test/api": cuerpo}))
    assert len(api.publicadas) == 2  # guardada sin el dato (antes de este bloque): se entrega


def test_workable_entrega_la_jornada_y_el_remoto_de_su_fichero():
    from test_s14_t26_conectores import HOY, TEXTO, _pasada, _xml

    job = (f"<job><title>Puesto</title><referencenumber>R1</referencenumber><city>Madrid</city>"
           f"<url>https://apply.workable.com/j/1</url><company>Acme</company><country>ES</country>"
           f"<date>{HOY}</date><jobtype>Part-time</jobtype><remote>true</remote>"
           f"<description>{TEXTO}</description></job>")
    api, _, _ = _pasada("workable", {"www.workable.com/boards/workable.xml": _xml(f"<source>{job}</source>")})
    assert _datos(api) == [(None, "parcial", "remoto")]


def test_teamtailor_entrega_la_modalidad_de_su_rss(monkeypatch):
    from test_s14_t26_conectores import _lista, _pasada, _rss, _titulos

    _lista(monkeypatch, "acme.teamtailor.com")
    xml = _rss("Puesto")
    xml = httpx.Response(200, text=xml.text.replace("</item>", "<remoteStatus>hybrid</remoteStatus></item>"),
                         headers=xml.headers)
    api, _, _ = _pasada("teamtailor", {"acme.teamtailor.com/jobs.rss": xml})
    assert _titulos(api) == ["Puesto"] and _datos(api) == [(None, None, "hibrido")]
