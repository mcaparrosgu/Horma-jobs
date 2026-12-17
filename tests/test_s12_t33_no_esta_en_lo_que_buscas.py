"""Spec 012 · T33: «No está en lo que buscas» (RF-12.39) y el título del porqué según el veredicto
(RF-12.41)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from horma.schemas.oferta import Oferta
from horma.schemas.preferencias import Preferencias
from horma.tools.evaluar_condiciones import FUERA_DE_LO_QUE_BUSCA, faltas

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def _oferta(titulo, familia="administracion_oficina"):
    return Oferta.model_validate({
        "titulo": titulo, "requisitos": [],
        "auditoria": {"fantasma": False, "fraude": False, "salario_publicado": False},
        "taxonomia": {"sector": "otros", "familia": familia, "nivel": "junior", "stack": []}})


def test_una_oferta_de_un_puesto_sin_marcar_ensena_la_linea_y_al_marcarlo_se_va():
    prefs = Preferencias(puestos=["Camarero/a"])
    assert faltas(_oferta("Administrativo/a contable"), prefs) == [FUERA_DE_LO_QUE_BUSCA]
    assert faltas(_oferta("Camarera de sala"), prefs) == []
    marcado = Preferencias(puestos=["Camarero/a", "Administrativo/a"])
    assert faltas(_oferta("Administrativo/a contable"), marcado) == []


def test_sin_puestos_marcados_no_sale():
    assert faltas(_oferta("Administrativo/a contable"), Preferencias()) == []
    assert faltas(_oferta("Administrativo/a contable"), Preferencias(familias=["hosteleria_restauracion"])) \
        == []


def test_la_linea_va_con_las_otras_condiciones_sin_repetirse():
    prefs = Preferencias(puestos=["Camarero/a"], solo_salario=True)
    assert faltas(_oferta("Administrativo/a"), prefs) == [FUERA_DE_LO_QUE_BUSCA, "No dice el sueldo"]


def test_casa_por_sus_otras_formas_y_por_la_familia_marcada():
    prefs = Preferencias(puestos=["Camarero/a"], sinonimos={"Camarero/a": ["Mesero/a"]})
    assert faltas(_oferta("Mesera"), prefs) == []
    por_familia = Preferencias(puestos=["Camarero/a"], familias=["administracion_oficina"])
    assert faltas(_oferta("Administrativo/a"), por_familia) == []


def test_un_puesto_generico_solo_casa_con_la_familia_del_perfil():
    prefs = Preferencias(puestos=["Manager"])
    de_ventas = _oferta("Store manager", "ventas_comercial")
    de_software = _oferta("Store manager", "datos_ia")
    assert faltas(de_ventas, prefs, familia_perfil="ventas_comercial") == []
    assert faltas(de_software, prefs, familia_perfil="ventas_comercial") == [FUERA_DE_LO_QUE_BUSCA]


def _node(codigo):
    node = shutil.which("node")
    if not node:
        pytest.skip("node no disponible")
    salida = subprocess.run([node, "-e", codigo], capture_output=True, text=True, encoding="utf-8",
                            check=True)
    return json.loads(salida.stdout)


def test_con_la_misma_nota_va_detras_de_la_que_si_busca():
    js = (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")
    funciones = "".join(re.search(rf"function {n}\(\w+\) \{{.*?\n\}}", js, re.S).group(0)
                        for n in ("fechaOrden", "ordenar"))
    codigo = funciones + f"""
let vista = {{ orden: "compatibles" }};
const o = (id, faltas) => ({{ id, nota: 60, nota_usuaria: null, faltas, creada_en: "2026-11-01" }});
console.log(JSON.stringify(ordenar([o(1, ["{FUERA_DE_LO_QUE_BUSCA}"]), o(2, [])]).map((x) => x.id)));"""
    assert _node(codigo) == [2, 1]


def test_el_titulo_del_porque_sigue_al_veredicto():
    textos = (ESTATICOS / "textos.js").read_text(encoding="utf-8")
    funcion = re.search(r"porqueTitulo: (\(nota\) => .*?),   // RF-12.41", textos).group(1)
    codigo = f"const t = {funcion}; console.log(JSON.stringify([t(45), t(49), t(50), t(90), t(null)]));"
    assert _node(codigo) == ["Por qué no te la recomendamos", "Por qué no te la recomendamos",
                             "Por qué te la recomendamos", "Por qué te la recomendamos",
                             "Por qué te la recomendamos"]
    assert "TEXTOS.porqueTitulo(o.nota)" in (ESTATICOS / "ofertas.js").read_text(encoding="utf-8")
