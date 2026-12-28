"""Spec 021, T13 · repaso del rediseño: logo y nombre (RF-21.1b, D-423) y títulos de grupo."""
import re
from pathlib import Path

from test_s21_t01_base_visual import leer, reglas, tema

RAIZ = Path(__file__).resolve().parent.parent / "horma"


def reglas_de(selector: str) -> str:
    return " ".join(c for s, c in reglas(leer("estilo.css")) if s == selector)


# --- RF-21.1b · tamaños de la marca ---------------------------------------------------------------
def test_la_marca_mide_32_y_30_y_en_la_portada_60_y_54():
    t = tema("claro")
    assert (t["--fs-marca"], t["--marca-h"]) == ("32px", "30px")
    assert (t["--fs-marca-portada"], t["--marca-h-portada"]) == ("60px", "54px")
    assert (t["--fs-marca-portada-m"], t["--marca-h-portada-m"]) == ("44px", "40px")


def test_la_cabecera_toma_los_tamanos_de_sus_tokens():
    assert "font-size: var(--fs-marca)" in reglas_de(".cabecera .marca")
    h = reglas_de(".cabecera .marca::before")
    assert "width: var(--marca-h)" in h and "height: var(--marca-h)" in h
    portada = reglas_de(".cabecera-portada .marca")
    assert "var(--fs-marca-portada)" in portada and "var(--fs-marca-portada-m)" in portada
    h = reglas_de(".cabecera-portada .marca::before")
    assert "var(--marca-h-portada)" in h and "var(--marca-h-portada-m)" in h


def test_solo_la_portada_lleva_la_marca_grande():
    assert 'class="cabecera cabecera-portada"' in leer("index.html")
    for nombre in ("ofertas.html", "perfil.html", "cerrada.html", "costes.html", "privacidad.html"):
        assert "cabecera-portada" not in leer(nombre), nombre


# --- títulos de grupo dentro de su zona («Filtros») -----------------------------------------------
def test_el_titulo_de_un_grupo_va_dentro_de_su_zona():
    titulo = reglas_de("fieldset.grupo > legend")
    assert "float: left" in titulo and "width: 100%" in titulo
    assert "clear: both" in reglas_de("fieldset.grupo > legend + *")


# --- alineación -----------------------------------------------------------------------------------
def test_la_flecha_va_a_la_derecha_aunque_el_contador_este_oculto():
    regla = reglas_de("details > summary:has(> .estado:not(:empty):not([hidden]))::after")
    assert "margin-left: 10px" in regla


def test_el_boton_de_subir_archivos_mide_como_los_demas():
    assert "font-size: 1rem" in reglas_de(".selector-archivo")


def test_hay_aire_entre_un_boton_y_el_panel_que_le_sigue():
    assert "margin-top: 1rem" in reglas_de("#candidatura > section:not(.panel) + .panel")


def test_los_requisitos_que_descartan_van_juntos():
    assert 'nodo("ul", null, "lista lista-compacta")' in leer("candidatura.js")
    assert "padding: 4px 0" in reglas_de(".lista-compacta > li")


def test_la_muestra_de_color_lleva_el_radio_de_los_campos():
    assert "border-radius: var(--radius-field)" in reglas_de(".muestra-color")


# --- RF-21.62 · «tú» y masculino genérico ---------------------------------------------------------
def test_los_textos_ya_vistos_hablan_en_masculino_generico():
    assert "Autónomo o freelance" in leer("comun.js")
    assert "de alta como autónomo" in leer("textos.js")
    condiciones = (RAIZ / "tools" / "evaluar_condiciones.py").read_text(encoding="utf-8")
    assert "Autónomo o freelance" in condiciones


def test_ningun_texto_de_la_web_ni_del_servidor_habla_de_usuarias():
    estatico, web, visibles = RAIZ / "web" / "static", RAIZ / "web", []
    ficheros = [*estatico.glob("*.js"), *estatico.glob("*.html"), *(web / "services").glob("*.py"),
                web / "alertas.py", web / "queue" / "worker.py", web / "auth" / "sesion.py"]
    for f in ficheros:
        sin_docstrings = re.sub(r'"""[\s\S]*?"""', "", f.read_text(encoding="utf-8"))
        for linea in sin_docstrings.splitlines():
            for cadena in re.findall(r'"([^"\n]*)"|>([^<>{}\n]+)<', linea):
                texto = "".join(cadena)
                if re.search(r"\b(Usuarias?|administradoras?|de esta usuaria|la usuaria no)\b", texto):
                    visibles.append(f"{f.name}: {texto}")
    assert not visibles


# --- sin código sin uso ---------------------------------------------------------------------------
def test_ninguna_clase_de_estilo_css_sin_uso():
    estatico = RAIZ / "web" / "static"
    css = re.sub(r"/\*[\s\S]*?\*/", "", leer("estilo.css"))
    clases = {c for sel, _ in reglas(css) for c in re.findall(r"\.(-?[A-Za-z_][\w-]*)", sel)}
    ficheros = [*estatico.rglob("*.js"), *estatico.rglob("*.html"), *RAIZ.rglob("*.py")]
    fuentes = "\n".join(f.read_text(encoding="utf-8") for f in ficheros)
    sin_uso = [c for c in sorted(clases) if not re.search(rf"(?<![\w-]){re.escape(c)}(?![\w-])", fuentes)]
    assert not sin_uso


def test_la_espera_de_la_entrevista_usa_la_barra_de_la_guia():
    js = leer("entrevista.js")
    assert 'nodo("progress")' not in js
    assert "barraAvance(c, " in js.split("function vistaPreparando()")[1].split("\n}")[0]


def test_hay_aire_antes_de_los_ajustes_de_la_entrevista():
    assert "margin-top: 1rem" in reglas_de("#ajustes-entrevista")
