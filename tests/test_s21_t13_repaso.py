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
    assert "margin-bottom: 1rem" in reglas_de("#candidatura > section:not(.panel)")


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


# --- RF-21.6 · como mucho un botón de color a la vez ----------------------------------------------
def test_en_ofertas_anadir_y_aplicar_van_en_gris_y_el_color_es_de_preparar():
    assert '<button id="abrir-anadir" class="secundario"' in leer("ofertas.html")
    js = leer("ofertas.js")
    assert 'nodo("button", TEXTOS.envio.aplicar, "secundario")' in js
    assert '"Preparar candidatura", "primario-mov")' in js


def test_con_un_editor_o_un_aviso_abierto_la_accion_de_la_pantalla_pasa_a_gris():
    regla = [(s, c) for s, c in reglas(leer("estilo.css")) if s.startswith("main:has(.editor")]
    assert len(regla) == 1
    selector, cuerpo = regla[0]
    for parte in (".ideas-medir", "[data-manda]", ".primario", ".primario-mov", "a.boton:not(.secundario)"):
        assert parte in selector, parte
    assert "background: var(--surface-2)" in cuerpo


def test_en_candidaturas_solo_el_primer_boton_de_la_lista_lleva_color():
    js = leer("candidaturas.js")
    assert 'querySelectorAll(".pendiente > button, a.boton, button:not(.secundario, .boton-texto)")' in js
    assert 'b.classList.toggle("primario", !i)' in js and 'b.classList.toggle("secundario", i > 0)' in js
    assert 'id="guardadas" class="panel" data-manda' in leer("candidaturas.html")
    assert "forma.dataset.manda" in leer("uso.js")


def test_la_accion_de_cada_pantalla_va_marcada_para_ceder_el_color():
    assert 'boton("Aprobar y descargar", aprobarYDescargar, "primario")' in leer("candidatura.js")
    assert 'b.classList.toggle("primario", i === 0)' in leer("perfil.js")


# --- D-432 · el orden de la portada, «Por hacer», «Tus datos» y «Cuenta» --------------------------
def test_el_logo_de_la_portada_va_en_la_misma_columna_que_el_texto():
    assert "max-width: 860px" in reglas_de("main.landing")
    cabecera = reglas_de(".cabecera-portada")
    assert "max-width: 860px" in cabecera and "margin: 0 auto" in cabecera


def test_cada_tarea_va_en_una_linea_con_el_boton_al_final():
    js = leer("perfil.js")
    aviso = js.split("function avisoTarea(a)")[1].split("\n}\n")[0]
    assert aviso.index('"Dar por visto"') < aviso.index('hueco ? "Añadir"')   # el botón, a la derecha
    assert ".acciones-aviso button:not(.boton-texto)" in js
    assert "acciones.prepend(descartar)" in js.split("function pregunta(p, i)")[1].split("\n}\n")[0]
    html = leer("perfil.html")
    assert html.index('id="t-por-hacer"') < html.index('id="ver-demas"') < html.index('id="lista-tareas"')
    assert "display: flex" in reglas_de("#lista-tareas > li")


def test_tus_datos_junta_lo_vacio_y_no_lleva_tarjetas_dentro():
    js = leer("perfil.js")
    assert '"Aún vacío: "' in js
    assert "leer seccion-plegable" not in js
    assert "Salen arriba en tus CV y cartas. La IA no los ve." in js
    assert 'nodo("details", null, "leer")' not in js.split("function otrosResumenes")[1].split("function ")[0]


def test_la_cuenta_dice_quien_eres_y_los_enlaces_legales_van_en_una_fila():
    html, js = leer("configuracion.html"), leer("configuracion.js")
    for trozo in ('api("/api/perfil/contacto")', 'api("/api/envio")', "entras con Google"):
        assert trozo in js, trozo
    assert html.index('id="cuenta-quien"') < html.index('id="salir"') < html.index('id="t-horma"')
    pie = html.split('class="enlaces-legales"')[1].split("</ul>")[0]
    for ruta in ("/privacidad", "/proveedores", "/condiciones", "/aviso-legal"):
        assert f'href="{ruta}"' in pie
    assert "display: flex" in reglas_de(".enlaces-legales")


def test_un_formulario_que_siempre_esta_a_la_vista_no_le_quita_el_color_a_la_accion():
    selector = next(s for s, _ in reglas(leer("estilo.css")) if s.startswith("main:has(.editor"))
    assert ".editor:not([hidden]):not(.tarjeta)" in selector   # «Cerrar candidatura» está siempre ahí
    assert leer("candidatura.js").count('nodo("form", null, "editor tarjeta")') == 2


def test_las_filas_de_botones_guardan_su_aire():
    assert 'nodo("div", null, "acciones-datos")' in leer("pendientes.js")
    regla = reglas_de(".acciones-datos")
    assert "gap: 12px" in regla and "flex-wrap: wrap" in regla


# --- D-433 · bandas de la portada (RF-21.44b) ----------------------------------------------------
def test_las_tres_funciones_de_la_portada_van_en_bandas_acento_gris_y_blanco():
    assert leer("index.html").count('<div class="funcion">') == 3
    for n, fondo in ((1, "--accent"), (2, "--surface-2"), (3, "--surface")):
        assert f"background: var({fondo})" in reglas_de(f".funcion:nth-of-type({n})::before")
    assert "color: var(--on-accent)" in reglas_de(".funcion:nth-of-type(1)")


def test_las_bandas_van_a_todo_el_ancho_con_borde_curvo_y_sin_desbordar():
    banda = reglas_de(".funcion::before")
    assert "inset: 0 calc(50% - 50vw)" in banda and 'url("/static/portada/onda.svg")' in banda
    assert "overflow-x: clip" in reglas_de("body:has(main.landing)")
    onda = leer("portada/onda.svg")
    assert 'preserveAspectRatio="none"' in onda and " C" in onda
