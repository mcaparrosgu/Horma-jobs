"""Lote D repetido (10-dic): saludo y despedida sin comprobar, mismas fuentes al editar, sin «viñeta»,
«Volver a leer» (RF-13.19, RF-13.19b, RF-12.18, RF-13.28). Sin modelo real."""
# ruff: noqa: F401, F811  (fixtures importadas de otro módulo)
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f3_t14_t17_api import _escenario, app, archivos

from horma.llm.simulado import ProveedorSimulado
from horma.tools.como_leeran import linea_persona, linea_programas
from horma.tools.rubrica_cv import comprobar_cv
from horma.tools.sin_jerga import sin_jerga
from horma.tools.verificar_trazabilidad import verificar_trazabilidad
from horma.web.db import sesion_de
from horma.web.queue.worker import procesar_una

ESTATICOS = Path(__file__).parents[1] / "horma" / "web" / "static"


def test_el_saludo_y_la_despedida_de_la_carta_no_se_comprueban():
    carta = ("Hola, equipo de selección de Resorts & Hotels España:\n"
             "Atendí mesas en Bar Sol.\n"
             "Un saludo,\nAna Pérez")
    traza = [{"frase": "Atendí mesas en Bar Sol.", "fragmento": "Atendí mesas en Bar Sol"}]
    assert verificar_trazabilidad(carta, traza, ["Atendí mesas en Bar Sol"], por_frase=True) == []


def test_una_frase_inventada_se_sigue_marcando():
    carta = "Hola, equipo:\nLlevé un buffet de 220 cubiertos.\nUn saludo"
    errores = verificar_trazabilidad(carta, [], ["Atendí mesas"], por_frase=True)
    assert errores == ["Frase sin origen en la traza: «Llevé un buffet de 220 cubiertos.»"]


def test_sin_jerga_cambia_vineta_por_linea():
    assert sin_jerga("Más viñetas, una viñeta. Viñetas") == "Más líneas, una línea. Líneas"


def test_lo_que_escribe_el_modelo_con_jerga_sale_en_llano():
    motivo = "Los puestos más recientes (auxiliar y prácticas) no tienen viñetas."
    r = linea_persona([{"id": "E2", "respuesta": "no", "motivo": motivo}], editada=False)
    assert "viñeta" not in " ".join(r["mejoras"]).lower() and "qué hiciste" in r["mejoras"][0]


def test_ningun_aviso_del_codigo_dice_vineta():
    cv = "## Experiencia\nCamarera · Bar Sol · 2020\n- Atendí mesas."
    errores, sugerencias = comprobar_cv(cv, "", "Camarera", "Bar Luna")
    orden = linea_programas([("cv", "orden", "Las líneas no salen en orden.")])["fallos"][0]["texto"]
    assert "viñeta" not in " ".join([*errores, *sugerencias, orden]).lower()


def test_ninguna_pantalla_dice_vineta():
    for archivo in [*ESTATICOS.glob("*.js"), *ESTATICOS.glob("*.html")]:
        for n, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
            codigo = linea.split("//")[0]
            assert "iñeta" not in codigo, f"{archivo.name}:{n}"


def test_el_editor_no_ofrece_botones_de_formato():
    js = (ESTATICOS / "editor.js").read_text(encoding="utf-8")
    assert "toolbar" not in js and "execCommand(\"bold\")" not in js


def _editar(c, h, cid):
    d = c.get(f"/api/candidaturas/{cid}").json()
    nuevo = d["cv_contenido"] + "\nCamarera en un catering"
    assert c.patch(f"/api/candidaturas/{cid}", headers=h, json={"cv_contenido": nuevo}).status_code == 200
    return nuevo


@pytest.mark.bd
def test_al_editar_las_respuestas_de_su_entrevista_siguen_siendo_fuente(app, motor_app):
    from horma.web.repositories import entrevista

    frase = "Llevé el buffet con 220 cubiertos diarios."
    inventada = "Dirigí tres hoteles."
    carta = f"Hola, equipo de selección de Hotel Sol:\n{frase}\n{inventada}\nUn saludo"
    c, h, u, cb, oferta, cid = _escenario(app, motor_app, carta_contenido=carta,
                                          carta_traza=[{"frase": frase, "fragmento": frase}])
    with sesion_de(motor_app, u) as s:
        entrevista.guardar_respuesta(s, u, origen="formulario", clave="logro:x", catalogo=None,
                                     pregunta="¿Cuántos cubiertos?", normalizada="cuantos cubiertos",
                                     respuesta=frase, prefiere_no=False)
    _editar(c, h, cid)
    avisos = c.get(f"/api/candidaturas/{cid}").json()["avisos"]
    dudosas = [a["frase"] for a in avisos if a["documento"] == "carta" and a["tipo"] == "dudoso"]
    assert dudosas == [inventada]   # lo que está en sus datos no se marca; lo que no está, sí


LECTOR = {"criterios": [{"criterio": f"Requisito {i}", "muestra": False, "cita": ""} for i in range(4)]}
JUEZ = {"veredicto_cv": "aprobado", "veredicto_carta": "aprobado", "problemas": [],
        "preguntas": [{"id": "E2", "respuesta": "no", "motivo": "Falta el alcance."}]}


@pytest.mark.bd
def test_volver_a_leer_repite_la_lectura_sobre_el_texto_editado(app, motor_app):
    c, h, u, cb, oferta, cid = _escenario(app, motor_app)
    assert c.post(f"/api/candidaturas/{cid}/releer", headers=h).status_code == 409   # sin cambios
    nuevo = _editar(c, h, cid)
    assert c.post(f"/api/candidaturas/{cid}/releer", headers=h).status_code == 202
    assert c.get(f"/api/candidaturas/{cid}").json()["releyendo"]
    prov = ProveedorSimulado([LECTOR, JUEZ])
    estados = []
    while (estado := procesar_una(motor_app, prov, resolver=None)) is not None:
        estados.append(estado)
    with sesion_de(motor_app, u) as s:
        print(estados, [dict(f._mapping) for f in s.execute(text("select * from tareas"))])
    assert "catering" in prov.llamadas[0]["usuario"]
    d = c.get(f"/api/candidaturas/{cid}").json()
    assert not d["releyendo"] and d["cv_contenido"] == nuevo
    linea = d["como_lo_leeran"]
    assert linea["ia"]["texto"] == "0 de 4 requisitos con prueba en tu CV" and not linea["ia"]["leido_antes"]
    assert linea["persona"]["mejoras"] == ["Falta el alcance."] and not linea["persona"]["leido_antes"]
