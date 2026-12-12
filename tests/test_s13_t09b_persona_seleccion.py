"""Spec 013 · T09b: persona de selección y saludo de la carta (RF-13.10, D-057, D-060, S19)."""
import json
from pathlib import Path

from conftest import respuesta_analizador

from horma.evals import correr_set
from horma.flows import procesar_oferta
from horma.llm.simulado import ProveedorSimulado
from horma.schemas.oferta import Oferta, PersonaSeleccion
from horma.tools.rubrica_carta import comprobar_carta
from horma.tools.saludo import saludo_de_la_carta

RAIZ = Path(__file__).resolve().parent.parent


def _oferta(persona=None, empresa="Transportes Ebro"):
    base = json.loads((RAIZ / "evals/ofertas/casos/01-camarera-hosteleria/esperado.json")
                      .read_text(encoding="utf-8"))
    return Oferta.model_validate({**base, "empresa": empresa, "persona_seleccion": persona})


def test_los_tres_saludos():
    laura = _oferta({"nombre": "Laura García", "trato": "sra"})
    assert saludo_de_la_carta(laura) == "Hola, Sra. Laura García:"
    assert saludo_de_la_carta(_oferta({"nombre": "Alex Martín", "trato": None})) == "Hola, Alex Martín:"
    assert saludo_de_la_carta(_oferta()) == "Hola, equipo de selección de Transportes Ebro:"
    assert saludo_de_la_carta(_oferta(empresa=None)) == "Hola, equipo de selección:"


def test_una_oferta_guardada_sin_los_campos_sigue_cargando():
    base = json.loads((RAIZ / "evals/ofertas/casos/01-camarera-hosteleria/esperado.json")
                      .read_text(encoding="utf-8"))
    base.pop("persona_seleccion", None)
    assert Oferta.model_validate(base).persona_seleccion is None


def test_un_nombre_que_no_esta_literal_en_la_oferta_se_borra():
    texto = "Camarera en Bar Luna. Escribe a nuestra técnica de selección."
    base = _oferta().model_dump(mode="json")
    extraida = {k: v for k, v in base.items() if k in ("titulo", "empresa", "idiomas", "requisitos")}
    extraida["persona_seleccion"] = {"nombre": "Marta Inventada", "trato": "sra"}
    tax = base["taxonomia"]
    prov = ProveedorSimulado([respuesta_analizador(
        extraida, {"generica": False, "fraude": False, "senales_fraude": [], "dominio_empresa": None}, tax)])
    o = procesar_oferta.crear(proveedor=prov, resolver=None).run({"texto": texto})["oferta"]
    assert o["persona_seleccion"] is None
    assert PersonaSeleccion(nombre="Ana").trato is None


def test_la_carta_con_otro_saludo_falla_la_rubrica():
    carta = "Hola, Sra. Marta Inventada:\nTexto.\nUn saludo"
    errores = comprobar_carta(carta, "", "", "", (), "Hola, equipo de selección de Transportes Ebro:")
    assert any("El saludo debe ser" in e for e in errores)


def test_el_set_ofertas_simulado_pasa_con_los_tres_casos_nuevos():
    r = correr_set("ofertas", raiz=RAIZ / "evals", simulado=True)
    assert r["aprobado"] and r["casos"] >= 32
