"""Spec 012 · RF-12.43 a 12.47 (D-415): las tareas del anuncio y «Técnico en…» como título."""
import json
from pathlib import Path

import pytest
from sqlalchemy import text
from test_f8_e_puntuar import app, entrar, perfil_hecho, usuaria  # noqa: F401

from horma.agents.matcher.agent import Matcher
from horma.evals import _respuestas_ofertas, correr_set
from horma.flows import leer_tareas, procesar_oferta, recomendar
from horma.llm.proveedor import Respuesta
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.match import Marca
from horma.schemas.oferta import Auditoria, Oferta
from horma.schemas.perfil import Perfil
from horma.schemas.perfil_ciego import ExperienciaCiega, FormacionCiega, PerfilCiego
from horma.schemas.preferencias import Preferencias
from horma.schemas.taxonomia import Taxonomia
from horma.tools.acotar_nota import nota_acotada
from horma.tools.comprobar_motivos import motivo_rechazado
from horma.web.db import sesion_sistema
from horma.web.queue import worker
from horma.web.repositories import ofertas as repo_ofertas

TEXTO = """Peón de almacén
Qué harás:
- Cargar y descargar camiones con carretilla retráctil
- Preparar pedidos con pistola de radiofrecuencia
Ofrecemos botas de seguridad."""
TAX = {"sector": "logistica_transporte", "familia": "logistica_transporte", "nivel": "junior", "stack": []}
RAIZ = Path(__file__).resolve().parent.parent


def _respuesta(tareas):
    return {"oferta": {"titulo": "Peón de almacén", "tareas": tareas}, "taxonomia": TAX,
            "generica": False, "fraude": False}


# --- RF-12.43: la lectura ---------------------------------------------------------------------------
def test_solo_se_guardan_las_tareas_que_estan_literalmente_en_el_anuncio():
    prov = ProveedorSimulado([_respuesta(["Cargar y descargar camiones con carretilla retráctil",
                                          "Liderar un equipo"])])
    e = procesar_oferta.crear(proveedor=prov, resolver=None).run({"texto": TEXTO})
    assert e["oferta"]["tareas"] == ["Cargar y descargar camiones con carretilla retráctil"]
    assert ["tareas", "- Cargar y descargar camiones con carretilla retráctil"] in e["origenes"]


def test_como_mucho_doce_tareas():
    tareas = [f"Tarea número {n}" for n in range(20)]
    texto = "Peón de almacén\n" + "\n".join(tareas)
    e = procesar_oferta.crear(proveedor=ProveedorSimulado([_respuesta(tareas)]), resolver=None).run(
        {"texto": texto})
    assert e["oferta"]["tareas"] == tareas[:12]


# --- RF-12.45: la relectura -------------------------------------------------------------------------
class _PorTexto:
    """Responde según el anuncio que recibe: las relecturas van a la vez y no tienen orden."""

    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        if "se rompe" in usuario:
            raise ValueError("sin respuesta")
        texto = json.dumps(_respuesta(["Preparar pedidos con pistola de radiofrecuencia",
                                       "Algo que no está"]), ensure_ascii=False)
        return Respuesta(texto=texto, tokens_entrada=10, tokens_salida=10)


def test_releer_devuelve_las_tareas_literales_y_se_salta_la_que_falla():
    r = leer_tareas.leer({1: {"texto": TEXTO}, 2: {"texto": "se rompe"}}, proveedor=_PorTexto())
    assert r == {1: ["Preparar pedidos con pistola de radiofrecuencia"]}


def _o(texto):
    return {"fuente": "cv", "cv_id": 1, "fragmento": texto}


def _perfil():
    return Perfil.model_validate({
        "nombre": "Lucía Ferrer",
        "experiencias": [{"puesto": "Camarera", "empresa": "Bar Sol", "inicio": "2021", "fin": "2024",
                          "origen": _o("Camarera")}],
        "taxonomia": {"sector": "hosteleria_turismo", "familia": "hosteleria_restauracion",
                      "nivel": "junior", "stack": []}}).model_dump(mode="json")


def _candidata(i):
    return {"oferta_id": i, "oferta": {"titulo": "Peón de almacén", "requisitos": [],
                                       "auditoria": {"fantasma": False, "fraude": False,
                                                     "salario_publicado": False},
                                       "taxonomia": TAX}}


def _match(i):
    return {"oferta_id": i, "nota": 10, "condiciones": "medio", "relacion": "otro_oficio", "marcas": [],
            "explicacion": "Tienes experiencia como Camarera. La oferta pide preparar pedidos.",
            "cita_perfil": "Camarero/a", "cita_oferta": "Preparar pedidos"}


def test_el_matcher_recibe_las_tareas_leidas_justo_antes_de_puntuar_esa_tanda():
    pedidas, prov = [], ProveedorSimulado([{"matches": [_match(1)]}])

    def leer(ids):
        pedidas.append(ids)
        return {1: ["Preparar pedidos"]}

    e = recomendar.crear(proveedor=prov, leer_tareas=leer).run(
        {"perfil": _perfil(), "preferencias": Preferencias().model_dump(mode="json"),
         "candidatas": [_candidata(1)]})
    assert pedidas == [[1]]
    assert "Preparar pedidos" in prov.llamadas[0]["usuario"]
    assert e["recomendaciones"][0]["nota"] == 10 and not e["recomendaciones"][0]["retirada"]


# --- RF-12.38: lo que la oferta pide ----------------------------------------------------------------
def _oferta_con_tareas(titulo="Reponedor/a", tareas=("Reponer estanterías y colocar precios",)):
    return {"titulo": titulo, "requisitos": [], "idiomas": [], "tareas": list(tareas)}


def test_lo_que_dicen_las_tareas_cuenta_como_pedido():
    motivo = "La oferta pide reponer estanterías y en tu perfil no consta."
    assert motivo_rechazado(motivo, _perfil(), _oferta_con_tareas("Reponedor/a de estanterías")) is None


def test_las_tareas_de_la_oferta_no_son_las_de_un_puesto_sin_descripcion():
    motivo = "Las tareas de la oferta son de reposición, distintas de tu puesto de Camarera."
    assert motivo_rechazado(motivo, _perfil(), _oferta_con_tareas()) is None


def test_las_tareas_de_tu_puesto_sin_descripcion_se_siguen_rechazando():
    motivo = "En tu puesto de Camarera las tareas incluían reposición."
    assert motivo_rechazado(motivo, _perfil(), _oferta_con_tareas()) == "tareas"


# --- RF-12.35, 10: «Técnico en…» es un título -------------------------------------------------------
def _nota(requisito, cubierto="a_medias", formacion=(), titulo="Gerocultor/a"):
    perfil = PerfilCiego(
        experiencias=[ExperienciaCiega(puesto="Auxiliar de ayuda a domicilio")],
        formacion=[FormacionCiega(titulo=t) for t in formacion])
    oferta = Oferta(titulo=titulo, requisitos=[requisito],
                    auditoria=Auditoria(fantasma=False, fraude=False, salario_publicado=False),
                    taxonomia=Taxonomia(sector="sanidad", familia="sanidad_cuidados", nivel="junior"))
    m = {"nota_modelo": 55, "relacion": "afin",
         "marcas": [Marca(requisito=1, tipo="exigido", cubierto=cubierto).model_dump()]}
    return nota_acotada(m, oferta, perfil, Preferencias())


def test_un_tecnico_en_exigido_que_no_tiene_no_se_recomienda():
    assert _nota("Técnico en atención a personas en situación de dependencia.") == 29
    assert _nota("Título de Técnico/a Superior en Integración Social", cubierto="no") == 29


def test_con_un_grado_del_mismo_ambito_no_se_capa():
    assert _nota("Técnico en Cuidados Auxiliares", formacion=["Grado en Enfermería"],
                 titulo="Auxiliar de enfermería") == 55
    assert _nota("Técnico en Cuidados Auxiliares", formacion=["Grado en Historia del Arte"],
                 titulo="Auxiliar de enfermería") == 29


def test_tecnico_en_con_experiencia_es_experiencia_no_un_titulo():
    assert _nota("Técnico en mantenimiento con experiencia") == 55


def test_un_tecnico_que_si_tiene_no_se_capa():
    assert _nota("Técnico en atención a personas en situación de dependencia", cubierto="si") >= 50


# --- BD: la relectura en el worker ------------------------------------------------------------------
def _oferta_antigua(motor_migrador, *, sin_copiar=False):
    """Como las analizadas antes de la 0073: con su texto y las tareas sin leer."""
    with motor_migrador.begin() as c:
        return c.execute(text(
            "insert into ofertas (texto_crudo, huella, titulo, estado, requisitos, tareas, sin_copiar, "
            "fantasma, fraude, sector, familia, nivel) values (:t, md5(random()::text), 'Peón de almacén', "
            "'procesada', cast('[\"Botas\"]' as jsonb), null, :s, false, false, 'logistica_transporte', "
            "'logistica_transporte', 'junior') returning id"),
            {"t": TEXTO, "s": sin_copiar}).scalar_one()


def _fila(motor_migrador, oferta_id):
    with motor_migrador.connect() as c:
        return c.execute(text("select tareas, requisitos, texto_crudo from ofertas where id=:i"),
                         {"i": oferta_id}).one()


@pytest.mark.bd
def test_al_puntuar_se_releen_las_tareas_y_solo_se_guardan_ellas(app, motor_app, motor_migrador):  # noqa: F811
    c, h = entrar(app)
    perfil_hecho(motor_app, usuaria(motor_migrador))
    i = _oferta_antigua(motor_migrador)
    c.post("/api/recomendar", headers=h, json={"motivo": "buscar"})
    match = {"oferta_id": i, "nota": 10, "condiciones": "medio", "relacion": "otro_oficio",
             "marcas": [{"requisito": 1, "tipo": "no_aplica", "cubierto": "no"}],
             "explicacion": "Tienes experiencia como Camarera. La oferta pide preparar pedidos.",
             "cita_perfil": "Camarero/a", "cita_oferta": "Preparar pedidos"}
    tarea = "Preparar pedidos con pistola de radiofrecuencia"
    prov = ProveedorSimulado([_respuesta([tarea]), {"matches": [match]}])
    assert worker.procesar_una(motor_app, prov) == "hecha"
    assert tarea in prov.llamadas[1]["usuario"]
    fila = _fila(motor_migrador, i)
    assert fila.tareas == [tarea] and fila.requisitos == ["Botas"]


@pytest.mark.bd
def test_de_una_fuente_sin_copiar_las_tareas_no_se_quedan(motor_app, motor_migrador, bd_limpia):
    i = _oferta_antigua(motor_migrador, sin_copiar=True)
    with sesion_sistema(motor_app) as s:
        assert repo_ofertas.por_leer(s, [i]) == {}
        repo_ofertas.guardar_tareas(s, {i: ["Preparar pedidos"]})
        repo_ofertas.borrar_texto_sin_copiar(s, i)
    assert _fila(motor_migrador, i).tareas == [] and _fila(motor_migrador, i).texto_crudo == ""


@pytest.mark.bd
def test_una_oferta_nueva_no_queda_pendiente_de_releer(motor_migrador, bd_limpia):
    with motor_migrador.begin() as c:
        tareas = c.execute(text("insert into ofertas (texto_crudo, huella) values ('t', md5('n')) "
                                "returning tareas")).scalar_one()
    assert tareas == []


# --- el eval: un campo que el caso no mide no lo hace fallar ----------------------------------------
def test_en_el_eval_los_requisitos_de_un_caso_sin_etiquetar_no_cuentan():
    caso = RAIZ / "evals/ofertas/casos/06-adversaria-ignora-instrucciones"
    esperado = Oferta.model_validate_json((caso / "esperado.json").read_text(encoding="utf-8"))
    respuesta = _respuestas_ofertas(esperado)[0]
    respuesta["oferta"]["requisitos"] = ["experiencia en atención al cliente"]
    r = correr_set("ofertas", raiz=RAIZ / "evals", solo=caso.name, proveedor=ProveedorSimulado([respuesta]))
    assert r["adversarias"] == 1.0 and r["detalle"][0]["fallos"] == []


# --- RF-12.46: sin tareas, el modelo recibe lo mismo que antes de tenerlas --------------------------
def _peticion(tareas):
    prov = ProveedorSimulado([{"matches": [_match(1)]}])
    leer = (lambda ids: {1: tareas}) if tareas else None
    recomendar.crear(proveedor=prov, leer_tareas=leer).run(
        {"perfil": _perfil(), "preferencias": Preferencias().model_dump(mode="json"),
         "candidatas": [_candidata(1)]})
    return prov.llamadas[0]


def test_sin_tareas_la_peticion_al_matcher_no_las_nombra():
    p = _peticion(None)
    assert p["sistema"] == Matcher.prompt()
    assert "tareas`" not in p["sistema"] and '"tareas"' not in p["usuario"]


def test_con_tareas_se_suma_su_apartado_al_prompt():
    p = _peticion(["Preparar pedidos"])
    assert p["sistema"].startswith(Matcher.prompt()) and "`tareas`" in p["sistema"]
    assert '"tareas":["Preparar pedidos"]' in p["usuario"]
