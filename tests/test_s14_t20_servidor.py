"""Spec 014 · T15, T17, T19, T20 y T22 en el servidor: avisos y pausa, repetidas, marcas, vigencia y
exclusiones."""
# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures
    activar,
    ajustes_prueba,
    app,
    bearer,
    cliente,
    crear_clave,
    entrar,
)

from horma.schemas.preferencias import Preferencias
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.web.db import sesion_sin_usuaria, sesion_sistema
from horma.web.services import ingesta as servicio
from horma.web.services import ofertas as servicio_ofertas

pytestmark = pytest.mark.bd


@pytest.fixture
def fuente(cliente, motor_app):
    return activar(motor_app)


def _sql(motor, consulta, **p):
    with sesion_sistema(motor) as s:
        r = s.execute(text(consulta), p)
        return [tuple(f) for f in r.all()] if r.returns_rows else []


def _dar(motor, i, fuente="arbeitnow", **extra):
    extra.setdefault("url", f"https://empresa.es/oferta/{i}")
    return servicio_ofertas.recibir(motor, f"Oferta {i}", fuente=fuente, id_externo=str(i), **extra)["id"]


def _pasada(motor, vistos=(), *, completa=True, motivo=None, sin_cambios=False, descubiertas=None,
            fuente="arbeitnow", **mas):
    fid = _sql(motor, "select id from fuentes where nombre=:n", n=fuente)[0][0]
    eid = _sql(motor, "insert into ejecuciones_ingesta (fuente_id, estado, iniciada_en) values "
                      "(:f, 'en_curso', now()) returning id", f=fid)[0][0]
    embudo = {"descubiertas": len(vistos) if descubiertas is None else descubiertas}
    servicio.cerrar_ejecucion(motor, eid, recibidas=len(vistos), nuevas=0, repetidas=0, errores=0,
                              motivo=motivo, completa=completa, sin_cambios=sin_cambios, embudo=embudo,
                              peticiones={"200": 1}, vistos=[str(v) for v in vistos], **mas)
    return eid


def _estado(motor):
    return {i: (a, c is not None, m) for i, a, c, m in _sql(
        motor, "select id_externo, ausencias, cerrada_en, motivo_cierre from ofertas order by id")}


def test_dos_pasadas_completas_sin_ella_la_cierran_y_si_vuelve_se_reabre(motor_app, fuente):
    for i in (1, 2):
        _dar(motor_app, i)
    _pasada(motor_app, [1], completa=False)
    assert _estado(motor_app)["2"] == (0, False, None)  # una incompleta no suma ausencia
    _pasada(motor_app, [1])
    assert _estado(motor_app)["2"] == (1, False, None)
    _pasada(motor_app, [1], motivo="a → 503")
    assert _estado(motor_app)["2"] == (1, False, None)
    _pasada(motor_app, [1])
    assert _estado(motor_app)["2"] == (2, True, "ausente")
    primera = _sql(motor_app, "select vista_primera from ofertas where id_externo='2'")
    _pasada(motor_app, [1, 2])
    assert _estado(motor_app)["2"] == (0, False, None)
    assert _sql(motor_app, "select vista_primera from ofertas where id_externo='2'") == primera


def test_la_fecha_de_cierre_la_cierra_y_un_304_no_suma_ausencias(motor_app, fuente):
    _dar(motor_app, 1, caduca_en=datetime.now(UTC) - timedelta(hours=1))
    _dar(motor_app, 2)
    _pasada(motor_app, sin_cambios=True)
    assert _estado(motor_app) == {"1": (0, True, "fecha de cierre"), "2": (0, False, None)}


def test_a_los_30_dias_de_cerrada_se_borra_si_no_tiene_candidatura(motor_app, motor_migrador, fuente):
    ids = {i: _dar(motor_app, i) for i in (1, 2, 3)}
    with motor_migrador.begin() as c:
        c.execute(text("update ofertas set cerrada_en = now() - interval '31 days' where id_externo in "
                       "('1', '2')"))
        c.execute(text("update ofertas set cerrada_en = now() - interval '29 days' where id_externo = '3'"))
    with sesion_sin_usuaria(motor_app) as s:
        u = s.execute(text("select obtener_o_crear_usuaria('google-T20')")).scalar_one()
    with motor_migrador.begin() as c:
        c.execute(text("insert into matches (usuaria_id, oferta_id, perfil_version, nota, condiciones) "
                       "values (:u, :o, 1, 80, 'alto')"), {"u": u, "o": ids[1]})
        c.execute(text("insert into candidaturas (usuaria_id, oferta_id) values (:u, :o)"),
                  {"u": u, "o": ids[2]})
    _pasada(motor_app, completa=False)
    assert set(_estado(motor_app)) == {"2", "3"}


def test_una_cerrada_o_repetida_no_se_puntua(motor_app, motor_migrador, fuente):
    a = _dar(motor_app, 1, url="https://boards.greenhouse.io/acme/jobs/42")
    b = _dar(motor_app, 2, url="https://acme.es/empleo?gh_jid=42")
    c = _dar(motor_app, 3)
    with motor_migrador.begin() as conexion:
        conexion.execute(text("update ofertas set estado='procesada', fantasma=false, fraude=false"))
        conexion.execute(text("update ofertas set cerrada_en=now() where id=:i"), {"i": c})
    consulta = buscar_ofertas(Preferencias())
    assert [f[0] for f in _sql(motor_app, consulta.sql, **consulta.parametros)] == [a]
    assert _sql(motor_app, "select id, repetida_de from ofertas where id=:i", i=b) == [(b, a)]


def test_dos_dependientes_con_distinta_url_siguen_siendo_dos(motor_app, fuente):
    _dar(motor_app, 1)
    _dar(motor_app, 2)
    _dar(motor_app, 3, url_candidatura="https://acme.wd3.myworkdayjobs.com/es/job/Madrid/x_R1?utm_source=a")
    _dar(motor_app, 4, url="https://ett.es/4",
         url_candidatura="https://acme.wd3.myworkdayjobs.com/es/job/Madrid/x_R1/")
    filas = _sql(motor_app, "select id_externo, repetida_de is not null from ofertas order by id")
    assert filas == [("1", False), ("2", False), ("3", False), ("4", True)]


def test_la_oferta_lleva_las_marcas_de_su_fuente_y_sus_codigos(motor_app, fuente):
    _sql(motor_app, "update fuentes set extracto=true, empleo_publico=true where id=:i", i=fuente)
    servicio_ofertas.recibir(motor_app, "x" * 5000, fuente="arbeitnow", id_externo="1",
                             lugar={"municipio_ine": "28006", "provincia_ine": "28", "comunidad_ine": "13"})
    fila = _sql(motor_app, "select sin_texto_completo, empleo_publico, municipio_ine, length(texto_crudo) "
                           "from ofertas")[0]
    assert fila[:3] == (True, True, "28006") and fila[3] <= 1000


def _alertas(motor):
    return _sql(motor, "select tipo, detalle from alertas order by id")


def test_una_caida_de_mas_de_la_mitad_avisa_y_no_retira_nada(motor_app, fuente):
    for i in range(10):
        _dar(motor_app, i)
    for _ in range(3):
        _pasada(motor_app, range(10))
    _pasada(motor_app, range(4))  # un 60 % menos
    assert {v[0] for v in _estado(motor_app).values()} == {0}
    assert _alertas(motor_app) == [("ingesta_caida", "arbeitnow")]
    assert _sql(motor_app, "select estado, activa from fuentes where id=:i", i=fuente) == [("aviso", True)]
    _pasada(motor_app, range(10))
    assert _sql(motor_app, "select estado from fuentes where id=:i", i=fuente) == [("activa",)]


def test_un_cero_donde_habia_avisa_y_un_cero_de_siempre_no(motor_app, fuente):
    _pasada(motor_app)
    assert _alertas(motor_app) == []
    _dar(motor_app, 1)
    for _ in range(3):
        _pasada(motor_app, [1])
    _pasada(motor_app)
    assert _alertas(motor_app) == [("ingesta_caida", "arbeitnow")]
    assert _estado(motor_app)["1"][0] == 0


def test_tres_pasadas_fallidas_seguidas_pausan_la_fuente(motor_app, fuente):
    for _ in range(2):
        _pasada(motor_app, completa=False, motivo="a → 503")
    assert _sql(motor_app, "select activa from fuentes where id=:i", i=fuente) == [(True,)]
    _pasada(motor_app, completa=False, motivo="a → 503")
    assert _sql(motor_app, "select activa, estado from fuentes where id=:i", i=fuente) == [(False, "pausada")]
    assert _alertas(motor_app) == [("ingesta_pausa", "arbeitnow")]


def test_la_ejecucion_guarda_su_embudo_con_los_minutos(motor_app, fuente):
    _dar(motor_app, 1)
    eid = _pasada(motor_app, [1])
    completa, embudo, peticiones = _sql(
        motor_app, "select completa, embudo, peticiones from ejecuciones_ingesta where id=:i", i=eid)[0]
    assert completa and peticiones == {"200": 1}
    assert embudo["descubiertas"] == 1 and embudo["minutos"] >= 0 and embudo["retiradas"] == 0


def test_excluir_un_dominio_borra_sus_ofertas_y_no_se_pide_mas(cliente, motor_app, fuente):
    _dar(motor_app, 1, url="https://jobs.vetado.es/1")
    _dar(motor_app, 2)
    h = entrar(cliente)
    r = cliente.post("/api/ingesta/exclusiones", json={"dominio": "https://Vetado.es/", "motivo": "lo piden"},
                     headers=h)
    assert r.status_code == 201, r.text
    assert set(_estado(motor_app)) == {"2"}
    servicio.pedir_ejecucion(motor_app, fuente, 5)
    encargo = servicio.reclamar_ejecucion(motor_app)
    assert encargo["excluidos"] == ["vetado.es"] and encargo["antiguedad_dias"] == 60
    assert servicio_ofertas.recibir(motor_app, "Otra", fuente="arbeitnow", id_externo="3",
                                    url="https://jobs.vetado.es/3")["excluida"] is True
    assert set(_estado(motor_app)) == {"2"}


def test_volver_a_incluir_un_dominio_deja_entrar_otra_vez(cliente, motor_app, fuente):
    h = entrar(cliente)
    cliente.post("/api/ingesta/exclusiones", json={"dominio": "vetado.es", "motivo": "prueba"}, headers=h)
    assert cliente.delete("/api/ingesta/exclusiones/vetado.es", headers=h).status_code == 204
    assert cliente.get("/api/ingesta/exclusiones").json() == []
    _dar(motor_app, 3, url="https://jobs.vetado.es/3")
    assert set(_estado(motor_app)) == {"3"}
    assert cliente.delete("/api/ingesta/exclusiones/vetado.es", headers=h).status_code == 404


def test_un_410_la_cierra_sin_esperar_a_dos_ausencias(motor_app, fuente):
    _dar(motor_app, 1)
    _pasada(motor_app, [], completa=False, retiradas=["1"])
    assert _estado(motor_app)["1"] == (0, True, "responde 410")


def test_por_tablones_solo_cuenta_lo_leido_y_un_tablon_saltado_se_retira(motor_app, fuente):
    for i in ("a.test/1", "b.test/2", "c.test/3"):
        _dar(motor_app, i)
    leido = {"tablones": {"leidos": ["a.test"], "saltados": ["b.test"]}, "completa": False}
    _pasada(motor_app, [], **leido)
    estado = _estado(motor_app)
    assert estado["a.test/1"] == (1, False, None) and estado["b.test/2"] == (0, True, "tablón vetado")
    assert estado["c.test/3"] == (0, False, None)  # no leído en esta pasada
    _pasada(motor_app, [], **leido)
    assert _estado(motor_app)["a.test/1"] == (2, True, "ausente")


def _vigentes(motor):
    return {i for i, in _sql(motor, "select id_externo from ofertas where vigente_hasta > now()")}


def test_lo_que_una_fuente_vuelve_a_ensenar_sigue_vigente_aunque_nunca_se_lea_entera(motor_app, fuente):
    """D-176: Jobicy solo enseña las últimas; verla es prueba de que sigue publicada."""
    for i in (1, 2):
        _dar(motor_app, i)
    _sql(motor_app, "update ofertas set vigente_hasta = now() - interval '1 hour'")
    _pasada(motor_app, [1], completa=False)
    assert _vigentes(motor_app) == {"1"}
    assert _estado(motor_app)["2"] == (0, False, None)  # ni se cierra ni suma ausencia


def test_un_304_solo_renueva_lo_que_estaba_en_la_ultima_lectura(motor_app, fuente):
    for i in (1, 2):
        _dar(motor_app, i)
    _pasada(motor_app, [1, 2], completa=False)
    _pasada(motor_app, [2], completa=False)  # la 1 ya no sale en el feed
    _sql(motor_app, "update ofertas set vigente_hasta = now() - interval '1 hour'")
    _pasada(motor_app, [], sin_cambios=True)
    assert _vigentes(motor_app) == {"2"}


def test_una_fuente_de_apify_vale_30_dias_y_se_cierra_a_los_30_sin_verse(motor_app, fuente):
    """D-249: solo entrega lo nuevo, así que no hay ausencias; la oferta vale y se cierra por antigüedad."""
    _sql(motor_app, "update fuentes set via = 'apify' where nombre = 'arbeitnow'")
    for i in (1, 2):
        _dar(motor_app, i)
    horas = _sql(motor_app, "select extract(epoch from vigente_hasta - now()) / 3600 "
                 "from ofertas limit 1")[0][0]
    assert 719 < horas <= 720
    _sql(motor_app, "update ofertas set vista_ultima = now() - interval '31 days' where id_externo = '2'")
    _pasada(motor_app, [1], completa=False)
    assert _estado(motor_app)["2"] == (0, True, "sin verse en 30 días")
    assert _estado(motor_app)["1"] == (0, False, None)
