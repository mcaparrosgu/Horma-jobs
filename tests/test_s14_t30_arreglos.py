"""Spec 014 · arreglos de los fallos vistos en T30 (D-184)."""
# ruff: noqa: E501, F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
from datetime import UTC, datetime

import httpx
import pytest
from test_f1_t10_t15_api_ingesta import (  # noqa: F401 - fixtures
    activar,
    ajustes_prueba,
    app,
    bearer,
    cliente,
    crear_clave,
)
from test_s14_t26_conectores import _pasada

from horma.web.queue import programador

pytestmark = pytest.mark.bd


@pytest.mark.usefixtures("bd_limpia")
def test_el_programador_programa_una_fuente_workday(motor_app):
    activar(motor_app, "workday-santander")  # su calificación vale al host entero, no al dominio registrable
    assert programador.comprobar(motor_app, datetime.now(UTC)) == 1


@pytest.mark.usefixtures("bd_limpia")
def test_el_cierre_de_una_pasada_admite_un_sitemap_grande(cliente):
    """Roche: `vistos` con miles de URL pasa de 64 KB y daba 413; la ruta de cierre tiene su propio tope."""
    clave = crear_clave(cliente, "ingesta")
    vistos = [f"https://roche.wd3.myworkdayjobs.com/es/jobs/job/oferta-{i:06d}" for i in range(2_000)]
    cuerpo = {"recibidas": 0, "nuevas": 0, "repetidas": 0, "errores": 0, "vistos": vistos}
    r = cliente.post("/api/ingesta/ejecuciones/999999/fin", json=cuerpo, headers=bearer(clave))
    assert r.status_code != 413, r.text


@pytest.mark.usefixtures("bd_limpia")
def test_guardar_el_estado_de_una_fuente_admite_mas_de_64_kb(cliente):
    """SAE: su estado llegó a 63 KB y el 7-dic dio 413 al guardarlo, con la pasada en error (T50)."""
    clave = crear_clave(cliente, "ingesta")
    ciclo = [f"01-2026-{i:06d}" for i in range(8_000)]
    r = cliente.put("/api/ingesta/fuentes/inexistente/estado", json={"estado_incremental": {"ciclo": ciclo}},
                    headers=bearer(clave))
    assert r.status_code != 413, r.text


def _ecyl(**campos):
    ruta = "analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets/ofertas-de-empleo/exports/json"
    datos = [{"identificador": "1", "titulo": "Camarero", "fecha_publicacion": datetime.now(UTC).date().isoformat(),
              "enlace_al_contenido": "https://jcyl.test/1", "descripcion": "<p>Sala.</p>", **campos}]
    api, _, _ = _pasada("ecyl", {ruta: httpx.Response(200, json=datos)})
    return api.publicadas[0]


@pytest.mark.parametrize("campos", [{"localidad_asset": "1179297958332"}, {}])
def test_ecyl_sin_localidad_o_con_codigo_numerico_cae_en_su_comunidad(campos):
    o = _ecyl(**campos)
    assert "Ubicación: Castilla y León, España" in o.texto and o.datos["ubicacion"] == "Castilla y León, España"


def test_ecyl_con_localidad_en_texto_la_conserva():
    assert "Ubicación: León" in _ecyl(localidad_asset="León").texto


# --- lugar.py: un país no es un municipio ------------------------------------------------------------------
from horma.tools import lugar  # noqa: E402


@pytest.mark.parametrize("texto", ["Canada", "Andorra", "Albania, Andorra, Austria, Belarus, Belgium",
                                   "Canada, United States", "Cañada, Canadá", "Georgia", "Jordan", "Panama"])
def test_un_pais_no_se_toma_por_un_municipio(texto):
    assert lugar.reconocer(texto) == lugar.Lugar()


@pytest.mark.parametrize("texto, provincia", [("Andorra, Teruel", "44"), ("Andorra (Teruel), España", "44"),
                                              ("Cañada, Alicante", "03")])
def test_el_municipio_homonimo_vale_si_lleva_su_provincia_o_espana(texto, provincia):
    r = lugar.reconocer(texto)
    assert r.espana and r.provincia == provincia


@pytest.mark.parametrize("texto", ["Worldwide", "Remote", "EMEA", "Europe", "Anywhere"])
def test_un_ambito_sin_pais_no_es_un_lugar_de_espana(texto):
    assert lugar.reconocer(texto) == lugar.Lugar()


def test_workable_con_limite_pequeno_lee_las_mas_recientes_aunque_el_fichero_empiece_por_las_viejas():
    from datetime import timedelta
    hoy = datetime.now(UTC).date()

    def job(i, dias):
        return (f"<job><title>Puesto {i}</title><referencenumber>R{i}</referencenumber>"
                f"<url>https://apply.workable.com/j/{i}</url><company>Acme</company><city>Madrid</city>"
                f"<country>ES</country><date>{hoy - timedelta(days=dias)}</date>"
                "<description>Atención al cliente en tienda, turnos rotativos, buen ambiente y formación.</description></job>")
    xml = f"<source>{job(1, 20)}{job(2, 10)}{job(3, 1)}</source>"
    api, fin, _ = _pasada("workable", {"www.workable.com/boards/workable.xml": httpx.Response(
        200, text=xml, headers={"Content-Type": "application/xml"})}, limite=1)
    assert [o.datos["titulo"] for o in api.publicadas] == ["Puesto 3"] and not fin["completa"]


# --- script: corrige el lugar y el país de lo ya guardado ------------------------------------------------------
@pytest.mark.usefixtures("bd_limpia")
def test_el_script_corrige_lo_guardado_y_solo_escribe_con_aplicar(motor_app):
    from sqlalchemy import text

    from horma.web.db import sesion_sistema
    from horma.web.services.corregir_lugar import corregir
    with sesion_sistema(motor_app) as s:
        f = {n: i for i, n in s.execute(text("select id, nombre from fuentes")).all()}
        for fuente, ubic, pais, mun in [("himalayas", "Canada", None, "03055"), ("ecyl", "1179297958332", None, None),
                                        ("himalayas", "Madrid, Spain", "ES", None)]:
            s.execute(text("insert into ofertas (texto_crudo, ubicacion, pais, municipio_ine, fuente_id) "
                           "values ('x', :u, :p, :m, :f)"), {"u": ubic, "p": pais, "m": mun, "f": f[fuente]})
    with sesion_sistema(motor_app) as s:
        assert corregir(s)["lugar"] == 3
        assert s.execute(text("select municipio_ine from ofertas order by id")).scalars().all() == ["03055", None, None]
    with sesion_sistema(motor_app) as s:
        assert corregir(s, aplicar=True)["revisadas"] == 3
    with sesion_sistema(motor_app) as s:
        filas = s.execute(text("select ubicacion, pais, municipio_ine, comunidad_ine from ofertas order by id")).all()
        assert filas == [("Canada", None, None, None), ("Castilla y León, España", "ES", None, "07"),
                         ("Madrid, Spain", "ES", "28079", "13")]
        assert corregir(s) == {"revisadas": 3, "lugar": 0, "pais": 0, "ubicacion": 0}


# --- Teamtailor y Workday: primero lo que apunta a España (D-184) -------------------------------------------
def test_teamtailor_con_limite_pequeno_lee_antes_los_tablones_de_espana(monkeypatch):
    from test_s14_t26_conectores import _lista, _rss, _titulos
    _lista(monkeypatch, "global.teamtailor.com", "acme-spain.teamtailor.com", "empleo.acme.es")
    rutas = {"global.teamtailor.com/jobs.rss": _rss("Fuera"), "acme-spain.teamtailor.com/jobs.rss": _rss("Dentro"),
             "empleo.acme.es/jobs.rss": _rss("Dentro2")}
    api, fin, _ = _pasada("teamtailor", rutas, limite=1)
    assert _titulos(api) == ["Dentro"] and not fin["completa"]
    api, fin, _ = _pasada("teamtailor", rutas, api, limite=1)
    assert _titulos(api)[1:] == ["Dentro2"]


def test_workday_con_limite_pequeno_pide_antes_las_fichas_cuyo_lugar_es_de_espana():
    from test_s14_t26_conectores import _posting, _titulos, _xml
    base = "santander.wd3.myworkdayjobs.com"
    sitemap = _xml(f"<urlset><url><loc>https://{base}/c/job/London/A_1</loc></url>"
                   f"<url><loc>https://{base}/c/job/Madrid---Sanofi/B_2</loc></url></urlset>")
    rutas = {f"{base}/SantanderCareers/siteMap.xml": sitemap, f"{base}/c/job/London/A_1": _posting("Fuera", "GB", "London"),
             f"{base}/c/job/Madrid---Sanofi/B_2": _posting("Dentro")}
    api, fin, _ = _pasada("workday-santander", rutas, limite=1)
    assert _titulos(api) == ["Dentro"] and not fin["completa"]
