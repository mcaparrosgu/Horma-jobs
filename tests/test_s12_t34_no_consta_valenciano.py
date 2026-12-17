"""Spec 012 · T34: lo que no consta del todo (RF-12.40), «valenciano» (RF-12.42) y el español (S17)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import text

from horma.flows.recomendar import crear
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.tools.no_consta import no_consta_del_todo
from horma.web.db import sesion_de, sesion_sistema
from horma.web.services import recomendaciones
from tests.test_f3_t14_t17_api import app, archivos, entrar  # noqa: F401
from tests.test_s12_t19_nota_usuaria import puntuada  # noqa: F401

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"
REQUISITOS = ["3 años de experiencia", "Carné de conducir", "Inglés B2", "Excel"]
VEREDICTO = "Compatible"


def _marca(i, cubierto, tipo="exigido"):
    return {"requisito": i, "tipo": tipo, "cubierto": cubierto}


# --- RF-12.40 -------------------------------------------------------------------------------------
def test_tres_anos_pedidos_y_marcados_a_medias_el_detalle_lo_dice():
    r = no_consta_del_todo([_marca(1, "a_medias")], REQUISITOS, "Tienes experiencia como camarera.", [],
                           VEREDICTO)
    assert r == [{"requisito": "3 años de experiencia", "a_medias": True}]


def test_dos_como_mucho_y_primero_los_que_no_constan():
    marcas = [_marca(1, "a_medias"), _marca(2, "no"), _marca(4, "no")]
    r = no_consta_del_todo(marcas, REQUISITOS, "", [], VEREDICTO)
    assert [x["requisito"] for x in r] == ["Carné de conducir", "Excel"]
    assert [x["a_medias"] for x in r] == [False, False]


def test_no_repite_lo_que_ya_dicen_los_motivos_ni_los_eliminatorios():
    marcas = [_marca(2, "no"), _marca(3, "no"), _marca(4, "no")]
    motivos = "No consta el carné de conducir que pide la oferta."
    eliminatorios = [{"tipo": "falta", "requisito": "Inglés B2", "mensaje": "Suele ser eliminatorio"}]
    r = no_consta_del_todo(marcas, REQUISITOS, motivos, eliminatorios, VEREDICTO)
    assert [x["requisito"] for x in r] == ["Excel"]


def test_lo_valorable_lo_cubierto_y_la_nota_baja_no_salen():
    marcas = [_marca(1, "si"), _marca(2, "no", "valorable"), _marca(3, "no", "no_aplica")]
    assert no_consta_del_todo(marcas, REQUISITOS, "", [], VEREDICTO) == []
    assert no_consta_del_todo([_marca(1, "no")], REQUISITOS, "", [], "No te la recomendamos") == []
    assert no_consta_del_todo(None, REQUISITOS, "", [], VEREDICTO) == []
    assert no_consta_del_todo([_marca(1, "no")], REQUISITOS, "", [], None) == []


def _node(codigo):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no disponible")
    salida = subprocess.run([node, "-e", codigo], capture_output=True, text=True, encoding="utf-8",
                            check=True)
    return json.loads(salida.stdout)


def test_el_texto_dice_no_consta_o_no_consta_del_todo():
    textos = (ESTATICOS / "textos.js").read_text(encoding="utf-8")
    funcion = re.search(r"tambienPide: (\(requisito, aMedias\) =>\s*`.*?`),", textos, re.S).group(1)
    codigo = f"const t = {funcion}; console.log(JSON.stringify([t('Excel', false), t('3 años', true)]));"
    assert _node(codigo) == ["También pide «Excel» y en tu perfil no consta. Puedes intentarlo.",
                             "También pide «3 años» y en tu perfil no consta del todo. Puedes intentarlo."]
    assert "TEXTOS.tambienPide(" in (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")


# --- RF-12.42 en el flujo -------------------------------------------------------------------------
def _o(texto):
    return {"fuente": "cv", "cv_id": 1, "fragmento": texto}


def _perfil(idiomas):
    return Perfil.model_validate({
        "nombre": "Lucía Ferrer", "experiencias": [
            {"puesto": "Camarera", "empresa": "Bar Sol", "inicio": "2021", "fin": "2024",
             "descripcion": "Sala", "origen": _o("Camarera")}],
        "idiomas": idiomas,
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []}}).model_dump(mode="json")


def _oferta(requisitos, idiomas=()):
    return {"oferta_id": 1, "oferta": {
        "titulo": "Camarero/a de sala", "requisitos": requisitos, "idiomas": list(idiomas),
        "auditoria": {"fantasma": False, "fraude": False, "salario_publicado": False},
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []}}}


def _match(explicacion, marcas, nota=80):
    return {"oferta_id": 1, "nota": nota, "condiciones": "medio", "relacion": "mismo_puesto",
            "marcas": marcas, "explicacion": explicacion, "cita_perfil": "Camarero/a",
            "cita_oferta": "Experiencia en sala"}


def _recomendar(perfil, oferta, match):
    prov = ProveedorSimulado([{"matches": [match]}])
    prefs = Preferencias().model_dump(mode="json")
    e = crear(proveedor=prov).run({"perfil": perfil, "preferencias": prefs, "candidatas": [oferta]})
    return e["recomendaciones"][0]


EXPLICACION = ("Tienes catalán C1 en tu perfil.\nLa oferta pide experiencia en sala.\n"
               "Eres Camarera en Bar Sol.")
DOS = "Eres Camarera en Bar Sol.\nLa oferta pide experiencia en sala."
SALA = [_marca(1, "si")]


def test_valenciano_en_el_cv_se_lee_valenciano_en_el_motivo():
    perfil = _perfil([{"idioma": "ca", "nivel": "C1", "origen": _o("Valenciano C1")}])
    m = _recomendar(perfil, _oferta(["Experiencia en sala"]), _match(EXPLICACION, SALA))
    assert "Tienes valenciano C1" in m["explicacion"] and "catal" not in m["explicacion"]


def test_catalan_si_la_oferta_pide_catalan_o_si_el_cv_dice_catalan():
    perfil = _perfil([{"idioma": "ca", "nivel": "C1", "origen": _o("Valenciano C1")}])
    pide = _oferta(["Experiencia en sala", "Catalán B2"])
    m = _recomendar(perfil, pide, _match(EXPLICACION, [_marca(1, "si"), _marca(2, "si")]))
    assert "catalán" in m["explicacion"]
    perfil = _perfil([{"idioma": "ca", "nivel": "C1", "origen": _o("Catalán C1")}])
    assert "catalán" in _recomendar(perfil, _oferta(["Experiencia en sala"]), _match(EXPLICACION, SALA))[
        "explicacion"]


def test_espanol_nativo_no_mueve_la_nota_si_el_cv_no_lo_lista():
    marcas = [_marca(1, "si"), _marca(2, "no")]
    oferta = _oferta(["Experiencia en sala", "Español nativo"])
    m = _recomendar(_perfil([]), oferta, _match(DOS, marcas))
    assert [x["tipo"] for x in m["marcas"]] == ["exigido", "no_aplica"]
    sin_espanol = _recomendar(_perfil([]), _oferta(["Experiencia en sala"]),
                              _match(DOS, SALA))
    assert m["nota"] == sin_espanol["nota"]
    con_espanol = _perfil([{"idioma": "es", "nivel": "B1", "origen": _o("Español B1")}])
    m = _recomendar(con_espanol, oferta, _match(DOS, marcas))
    assert [x["tipo"] for x in m["marcas"]] == ["exigido", "exigido"]


# --- en la lista (BD) -----------------------------------------------------------------------------
@pytest.mark.bd
def test_la_lista_trae_lo_que_no_consta_del_todo_y_no_lleva_las_marcas(motor_app, puntuada):  # noqa: F811
    u, oferta = puntuada
    with sesion_sistema(motor_app) as s:
        s.execute(text("update ofertas set requisitos = cast(:r as jsonb) where id = :o"),
                  {"r": json.dumps(["3 años de experiencia en sala"]), "o": oferta})
    with sesion_de(motor_app, u) as s:
        s.execute(text("update matches set nota = 60, marcas = cast(:m as jsonb) where oferta_id = :o"),
                  {"m": json.dumps([_marca(1, "a_medias")]), "o": oferta})
    [fila] = recomendaciones.listar(motor_app, u)
    assert fila["no_consta"] == [{"requisito": "3 años de experiencia en sala", "a_medias": True}]
    assert "marcas" not in fila
    with sesion_de(motor_app, u) as s:
        s.execute(text("update matches set nota = 20 where oferta_id = :o"), {"o": oferta})
    assert recomendaciones.listar(motor_app, u)[0]["no_consta"] == []
