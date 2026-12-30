"""Spec 011, T53 (RF-11.36c y 11.36f): en Ofertas, la oferta de una alerta lleva «De tu alerta de
<portal>», se filtra con «De mis alertas», avisa si no tiene enlace y, al preparar la candidatura, pide el
texto sin leer el portal. La del catálogo cruzada con una alerta lleva la marca y no pide nada."""
# ruff: noqa: F811 - fixtures importadas
import json

import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, perfil_hecho, usuaria  # noqa: F401
from test_s21_t05_ofertas import _fn, _leer, _node

from horma.tools.alertas.base import OfertaAlerta
from horma.web.services import alertas, candidaturas

CON_ENLACE = OfertaAlerta("indeed", "Auxiliar administrativa", "Gestiones Ficticias", "Zaragoza",
                          id_externo="0123456789abcdef",
                          enlace="https://es.indeed.com/viewjob?jk=0123456789abcdef")
SIN_ENLACE = OfertaAlerta("infojobs", "Recepcionista", "Hotel Inventado", "Zaragoza")


def _sql(motor, sentencia, **datos):
    with motor.begin() as c:
        r = c.execute(text(sentencia), datos)
        return r.all() if r.returns_rows else None


@pytest.fixture
def con_alertas(app, motor_app, motor_migrador):
    c, h = entrar(app)
    u = usuaria(motor_migrador)
    perfil_hecho(motor_app, u)
    alertas.guardar(motor_app, u, [CON_ENLACE, SIN_ENLACE])
    ids = dict(_sql(motor_migrador, "select alerta_portal, id from ofertas where alerta_portal is not null"))
    return c, h, u, ids


def _del_catalogo(motor_migrador, repetida: int) -> int:
    """Una oferta del catálogo, abierta, de la que la de la alerta queda repetida."""
    ((nueva,),) = _sql(motor_migrador,
                       "insert into ofertas (texto_crudo, titulo, estado, analisis, fantasma, fraude) "
                       "values ('Oferta entera', 'Auxiliar', 'procesada', 'hecho', false, false) "
                       "returning id")
    _sql(motor_migrador, "update ofertas set repetida_de = :n where id = :i", n=nueva, i=repetida)
    return nueva


def _lista(c) -> dict[int, dict]:
    return {o["id"]: o for o in c.get("/api/recomendaciones").json()["recomendaciones"]}


@pytest.mark.bd
def test_la_lista_da_el_portal_y_no_la_cuenta_como_anadida(con_alertas):
    c, _, _, ids = con_alertas
    lista = _lista(c)
    for portal, i in ids.items():
        assert (lista[i]["alerta_portal"], lista[i]["resumen_de_alerta"], lista[i]["propia"]) == (
            portal, True, False)
    assert c.get("/api/ofertas/propias").json() == []


@pytest.mark.bd
def test_la_del_catalogo_cruzada_lleva_la_marca_solo_para_su_duena(con_alertas, app, motor_migrador):
    c, _, _, ids = con_alertas
    catalogo = _del_catalogo(motor_migrador, ids["indeed"])
    lista = _lista(c)
    assert (lista[catalogo]["alerta_portal"], lista[catalogo]["resumen_de_alerta"]) == ("indeed", False)
    assert ids["indeed"] not in lista
    otro, _ = entrar(app, "google-B")
    assert _lista(otro)[catalogo]["alerta_portal"] is None


@pytest.mark.bd
def test_la_original_dice_de_que_alerta_viene(con_alertas):
    c, _, _, ids = con_alertas
    o = c.get(f"/api/ofertas/{ids['infojobs']}/original").json()
    assert (o["alerta_portal"], o["resumen_de_alerta"]) == ("infojobs", True)
    assert (o["propia"], o["url"]) == (False, None)


@pytest.mark.bd
@pytest.mark.parametrize("portal", ["indeed", "infojobs"])
def test_preparar_pide_el_texto_sin_leer_el_portal(con_alertas, motor_migrador, monkeypatch, portal):
    c, h, _, ids = con_alertas

    def sin_leer(*a, **k):
        raise AssertionError("no se lee el portal de una alerta")

    monkeypatch.setattr(candidaturas, "_url_legible", sin_leer)
    monkeypatch.setattr(candidaturas, "_leer_original", sin_leer)
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": ids[portal]})
    assert r.json() == {"pedir_texto": candidaturas.MOTIVO_PEGAR_ALERTA}
    assert _sql(motor_migrador, "select count(*) from candidaturas") == [(0,)]


@pytest.mark.bd
def test_sin_texto_prepara_con_el_extracto(con_alertas, motor_migrador):
    c, h, _, ids = con_alertas
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": ids["indeed"], "con_extracto": True})
    candidatura = r.json()["id"]
    assert c.get(f"/api/candidaturas/{candidatura}").json()["texto_parcial"] == "extracto"


@pytest.mark.bd
def test_el_texto_pegado_es_una_oferta_anadida_y_sobre_ella_se_prepara(con_alertas, motor_migrador):
    c, h, _, _ = con_alertas
    texto = ("Oferta de empleo: auxiliar administrativa en Gestiones Ficticias, Zaragoza. Requisitos: un año "
             "de experiencia y manejo de Excel. Ofrecemos contrato indefinido y jornada completa.")
    pegada = c.post("/ofertas", headers=h, json={"texto": texto}).json()
    assert pegada.get("nueva"), pegada
    _sql(motor_migrador, "update ofertas set estado = 'procesada' where id = :i", i=pegada["id"])
    r = c.post("/api/candidaturas", headers=h, json={"oferta_id": pegada["id"]})
    assert r.json()["id"]


# --- La pantalla (las funciones reales de ofertas.js, en node) -----------------------------------
def test_de_mis_alertas_cuenta_las_suyas_y_las_cruzadas():
    codigo = _fn("enFiltros") + """
const todas = [{ id: 1 }, { id: 2, alerta_portal: 'indeed', resumen_de_alerta: true },
  { id: 3, alerta_portal: 'infojobs', resumen_de_alerta: false }, { id: 4, propia: true }];
let vista;
const ids = (v) => { vista = v; return todas.filter(enFiltros).map((o) => o.id); };
console.log(JSON.stringify([ids({}), ids({ alertas: true })]));"""
    assert _node(codigo) == [[1, 2, 3, 4], [2, 3]]


def test_el_filtro_de_alertas_se_ve_con_quitar():
    codigo = _fn("filtrosQueEsconden") + """
let vista = { min: 0, max: 100, alertas: true };
const enRango = () => true;
console.log(JSON.stringify(filtrosQueEsconden([]).map((f) => [f.texto, f.quitar])));"""
    assert _node(codigo) == [["De mis alertas", {"alertas": False}]]


def test_los_textos_de_las_alertas():
    textos = _leer("textos.js")
    codigo = textos[:textos.index("// --- Uso y avisos")] + (
        "console.log(JSON.stringify([TEXTOS.deAlerta('indeed'), TEXTOS.sinEnlaceAlerta('infojobs'), "
        "TEXTOS.deAlerta('linkedin')]));")
    assert _node(codigo) == ["De tu alerta de Indeed", "Sin enlace: búscala en InfoJobs por su título.",
                             "De tu alerta de LinkedIn"]
    vistos = json.dumps(_node(codigo)).lower()
    assert not any(p in vistos for p in ("match", "ats", "trazabilidad", "aplicar"))


def test_la_tarjeta_y_la_casilla():
    tarjeta, html = _fn("tarjeta"), _leer("ofertas.html")
    for texto in ("TEXTOS.deAlerta(o.alerta_portal)", "TEXTOS.sinEnlaceAlerta(o.alerta_portal)"):
        assert texto in tarjeta
    assert 'id="ver-alertas"' in html
    assert '"ver-alertas"' in _leer("ofertas.js")
