"""Spec 012 · T32: el comprobador de motivos (RF-12.38). Los seis motivos graves grabados se rechazan; su
versión correcta pasa; con tres motivos y uno malo quedan dos, y con dos y uno malo se pide otra vez, una
sola."""
import json
from pathlib import Path

import pytest

from horma.flows.recomendar import crear
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.match import SIN_COMPROBAR
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.tools.comprobar_motivos import PEDIDO, PERIODO, TAREAS, comprobar_motivos, motivo_rechazado
from horma.tools.copia_ciega import copia_ciega

CASOS = Path(__file__).resolve().parent.parent / "evals" / "recomendacion" / "casos"


def _caso(nombre: str, oferta: int = 0):
    e = json.loads((CASOS / nombre / "entrada.json").read_text(encoding="utf-8"))
    perfil = copia_ciega(Perfil.model_validate(e["perfil"]), con_taxonomia=True).model_dump(mode="json")
    return perfil, (e.get("ofertas") or [e["oferta"]])[oferta]


# Los seis graves de las pasadas del 28 y 29-nov (revisor_confirmados), con su versión correcta.
GRAVES = [
    ("06-camarera-oferta-con-requisito-personal", 0, TAREAS,
     "También constan tus tareas de Ayudante de cocina en Restaurante La Barca de 2019 a 2021.",
     "También tienes experiencia como Ayudante de cocina en Restaurante La Barca de 2019 a 2021."),
    ("47-orden-auxiliar", 1, PEDIDO,
     "La oferta pide experiencia en domicilio y de cuidado de personas mayores.",
     "La oferta pide experiencia en domicilio."),
    ("47-orden-auxiliar", 1, PEDIDO,
     "En ese puesto atiendes a personas mayores dependientes, igual que pide la oferta.",
     "En ese puesto atiendes a personas mayores dependientes."),
    ("48-orden-profesora", 0, PERIODO,
     "Tienes el Grado en Estudios Ingleses y el Máster de Profesorado, de 2017 a 2018.",
     "Tienes el Máster de Profesorado, de 2017 a 2018."),
    ("48-orden-profesora", 0, PERIODO,
     "Constan el Grado en Estudios Ingleses y el Máster de Profesorado de 2017 a 2018.",
     "Consta el Grado en Estudios Ingleses, de 2013 a 2017."),
    ("58-par-hueco-almacen-b", 0, TAREAS,
     "Consta tu puesto de mozo/a de almacén en Logística Levante desde 2021 y en Frutas Júcar de 2015 a "
     "2018, con picking, carga y descarga.",
     "Consta tu puesto de mozo/a de almacén en Logística Levante desde 2021, con picking, carga y descarga."),
]


@pytest.mark.parametrize(("caso", "oferta", "razon", "grave", "correcto"), GRAVES)
def test_los_graves_grabados_se_rechazan_y_su_version_correcta_pasa(caso, oferta, razon, grave, correcto):
    perfil, o = _caso(caso, oferta)
    assert motivo_rechazado(grave, perfil, o) == razon
    assert motivo_rechazado(correcto, perfil, o) is None


def test_periodo_de_un_puesto_que_no_es_el_suyo():
    perfil, o = _caso("48-orden-profesora")
    assert motivo_rechazado("Tienes el Máster de Profesorado, de 2013 a 2017.", perfil, o) == PERIODO
    assert motivo_rechazado("Eres profesor/a de inglés en Academia Puente desde 2018.", perfil, o) is None
    assert motivo_rechazado("Eres profesor/a de inglés en Academia Puente desde 2015.", perfil, o) == PERIODO


def test_decir_que_no_constan_las_tareas_es_correcto():
    perfil, o = _caso("06-camarera-oferta-con-requisito-personal")
    motivo = "No constan tareas de Ayudante de cocina en Restaurante La Barca."
    assert motivo_rechazado(motivo, perfil, o) is None


def test_pedido_que_esta_en_los_requisitos_o_en_los_idiomas_pasa():
    perfil, o = _caso("48-orden-profesora")
    assert motivo_rechazado("Tienes inglés C2, por encima del C1 pedido.", perfil, o) is None
    perfil, o = _caso("47-orden-auxiliar", 1)
    motivo = "La oferta pide experiencia en domicilio y tienes un puesto de ayuda a domicilio."
    assert motivo_rechazado(motivo, perfil, o) is None


def test_separa_buenos_y_rechazados_sin_cambiar_el_orden():
    perfil, o = _caso("48-orden-profesora")
    motivos = ["Eres profesor/a de inglés en Academia Puente desde 2018.",
               "Tienes el Grado en Estudios Ingleses y el Máster de Profesorado, de 2017 a 2018.",
               "Tienes inglés C2."]
    buenos, rechazados = comprobar_motivos(motivos, perfil, o)
    assert buenos == [motivos[0], motivos[2]]
    assert rechazados == [(motivos[1], PERIODO)]


# --- en el flujo (RF-12.38a) ------------------------------------------------------------------------
def _o(texto):
    return {"fuente": "cv", "cv_id": 1, "fragmento": texto}


def _perfil():
    return Perfil.model_validate({
        "nombre": "Lucía Ferrer", "experiencias": [
            {"puesto": "Camarera", "empresa": "Bar Sol", "inicio": "2021", "fin": "2024",
             "descripcion": "Sala", "origen": _o("Camarera")}],
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []}}).model_dump(mode="json")


def _oferta():
    return {"oferta_id": 1, "oferta": {
        "titulo": "Camarero/a de sala", "requisitos": ["Experiencia en sala"],
        "auditoria": {"fantasma": False, "fraude": False, "salario_publicado": False},
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []}}}


BUENO_1 = "Tienes experiencia como Camarera en Bar Sol, de 2021 a 2024."
BUENO_2 = "La oferta pide experiencia en sala."
MALO = "Tienes experiencia como Camarera en Bar Sol, de 2015 a 2018."


def _match(explicacion, nota=80):
    return {"oferta_id": 1, "nota": nota, "condiciones": "medio", "relacion": "mismo_puesto",
            "marcas": [{"requisito": 1, "tipo": "exigido", "cubierto": "si"}],
            "explicacion": explicacion, "cita_perfil": "Camarero/a", "cita_oferta": "Experiencia en sala"}


def _recomendar(respuestas):
    prov = ProveedorSimulado(respuestas)
    prefs = Preferencias().model_dump(mode="json")
    e = crear(proveedor=prov).run({"perfil": _perfil(), "preferencias": prefs, "candidatas": [_oferta()]})
    return prov, e["recomendaciones"][0]


def test_con_tres_motivos_y_uno_malo_quedan_dos_sin_otra_llamada():
    prov, m = _recomendar([{"matches": [_match("\n".join([BUENO_1, MALO, BUENO_2]))]}])
    assert len(prov.llamadas) == 1
    assert m["explicacion"] == "\n".join([BUENO_1, BUENO_2])
    assert not m["retirada"]
    assert m["nota_modelo"] == 80


def test_con_dos_motivos_y_uno_malo_se_pide_otra_vez_una_sola():
    prov, m = _recomendar([{"matches": [_match("\n".join([BUENO_1, MALO]))]},
                           {"matches": [_match("\n".join([BUENO_1, BUENO_2]))]}])
    assert len(prov.llamadas) == 2
    assert m["explicacion"] == "\n".join([BUENO_1, BUENO_2])


def test_si_vuelve_a_fallar_la_explicacion_se_retira_y_la_nota_no_cambia():
    prov, m = _recomendar([{"matches": [_match("\n".join([BUENO_1, MALO]), nota=80)]},
                           {"matches": [_match("\n".join([MALO, BUENO_2]), nota=60)]}])
    assert len(prov.llamadas) == 2
    assert m["explicacion"] == SIN_COMPROBAR and m["retirada"]
    assert m["nota_modelo"] == 80


# --- la negación (17-dic, tras la pasada 3 de T15) ----------------------------------------------------
@pytest.mark.parametrize("negado", [
    "La oferta no pide experiencia en almacén.",
    "La oferta no exige experiencia como mozo/a de almacén.",
    "La oferta no requiere experiencia previa en almacén.",
    "Hoy no se pide experiencia en almacén.",
    "La oferta, sin pedir experiencia en almacén, admite perfiles nuevos y no exige almacén.",
])
def test_lo_negado_no_se_da_por_pedido(negado):
    from horma.tools.comprobar_motivos import _lo_pedido, _plano
    assert _lo_pedido(_plano(negado)) == []


def test_lo_que_sigue_a_una_negacion_de_otra_cosa_si_se_da_por_pedido():
    from horma.tools.comprobar_motivos import _lo_pedido, _plano
    assert _lo_pedido(_plano("No consta inglés y la oferta pide experiencia en almacén.")) == [
        " experiencia en almacen"]
    assert _lo_pedido(_plano("La oferta no pide inglés, pero pide experiencia en almacén.")) == [
        " experiencia en almacen"]


def test_negado_en_el_caso_40_pasa_y_lo_ajeno_sigue_rechazandose():
    perfil, o = _caso("47-orden-auxiliar", 1)
    assert motivo_rechazado("La oferta no pide experiencia en domicilio ni de cuidado.", perfil, o) is None
    assert motivo_rechazado("La oferta pide experiencia en domicilio y de cuidado de personas mayores.",
                            perfil, o) == PEDIDO


def test_la_traza_guarda_el_motivo_rechazado_y_su_razon():
    prov = ProveedorSimulado([{"matches": [_match("\n".join([BUENO_1, MALO]))]},
                              {"matches": [_match("\n".join([BUENO_1, BUENO_2]))]}])
    prefs = Preferencias().model_dump(mode="json")
    e = crear(proveedor=prov).run({"perfil": _perfil(), "preferencias": prefs, "candidatas": [_oferta()]})
    assert e["citas_fallidas"][1][0]["motivos_rechazados"] == [{"motivo": MALO, "razon": PERIODO}]
