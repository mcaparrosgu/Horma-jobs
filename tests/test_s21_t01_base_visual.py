"""Spec 021, T01 · base visual (RF-21.1 a 21.9): acento, radios, sombra, letra, contraste y aviso."""
import re
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).parents[1] / "horma" / "web" / "static"
VERDE, VERDE_FUERTE = "#c2f8cb", "#1f7a3a"
RADIOS = {"--radius-field": "8px", "--radius-panel": "12px",
          "--radius-window": "20px", "--radius-pill": "999px"}


def leer(nombre: str) -> str:
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def sin_comentarios(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def reglas(css: str) -> list[tuple[str, str]]:
    """Pares (selector, declaraciones) de las reglas sin anidar; las `@media` aportan las de dentro."""
    return [(s.strip(), d) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", sin_comentarios(css))]


def tema(cual: str) -> dict[str, str]:
    """Tokens resueltos (sin `var()`) del tema «claro» u «oscuro»."""
    css = sin_comentarios(leer("tokens.css"))
    trozos = dict(reglas(css))
    valores = dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", trozos[":root"]))
    if cual == "oscuro":
        valores |= dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", trozos[':root[data-theme="dark"]']))

    def resolver(v: str) -> str:
        return re.sub(r"var\((--[a-z0-9-]+)\)", lambda m: resolver(valores[m.group(1)]), v).strip()

    return {k: resolver(v) for k, v in valores.items()}


def luz(color: str) -> float:
    def canal(c: int) -> float:
        x = c / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = (canal(int(color[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    claro, oscuro = sorted((luz(a), luz(b)), reverse=True)
    return (claro + 0.05) / (oscuro + 0.05)


# --- RF-21.1 · el acento, en dos tokens ----------------------------------------------------------
def test_cada_color_de_acento_aparece_una_sola_vez_y_solo_en_tokens():
    tokens = sin_comentarios(leer("tokens.css")).lower()
    assert tokens.count(VERDE) == 1 and tokens.count(VERDE_FUERTE) == 1
    otros = [p for p in ESTATICOS.rglob("*") if p.suffix in {".css", ".html", ".js", ".webmanifest", ".svg"}]
    for p in otros:
        if p.name == "tokens.css":
            continue
        texto = p.read_text(encoding="utf-8").lower()
        for valor in (VERDE, VERDE_FUERTE, "#c8f031"):
            assert valor not in texto, f"{p.name}: {valor}"
    assert "#c8f031" not in tokens


def test_los_tokens_que_repetian_el_color_salen_del_acento():
    css = sin_comentarios(leer("tokens.css"))
    for token, origen in (("--bar-fill", "--accent"), ("--tab-active-bg", "--accent"),
                          ("--btn-border", "--accent-strong")):
        assert set(re.findall(token + r"\s*:\s*([^;]+);", css)) == {f"var({origen})"}, token
    assert "--accent-text" not in css and "--accent-text" not in leer("estilo.css")
    assert tema("claro")["--accent-strong"].lower() == VERDE_FUERTE
    assert tema("oscuro")["--accent-strong"].lower() == VERDE


# --- RF-21.1 y 21.2 · colores (D-404) ------------------------------------------------------------
@pytest.mark.parametrize("cual, bg, surface", [("claro", "#fbfbfb", "#ffffff"),
                                               ("oscuro", "#0f1113", "#1a1d20")])
def test_fondo_zonas_y_verde_son_los_elegidos(cual, bg, surface):
    t = tema(cual)
    assert (t["--bg"].lower(), t["--surface"].lower(), t["--accent"].lower()) == (bg, surface, VERDE)
    if cual == "claro":
        assert (t["--line"].lower(), t["--ink"].lower()) == ("#dee0e2", "#1a1c1e")


@pytest.mark.parametrize("cual", ["claro", "oscuro"])
def test_contraste_del_texto_de_los_campos_del_foco_y_de_las_barras(cual):
    t = tema(cual)
    assert contraste(t["--on-accent"], t["--accent"]) >= 4.5
    for fondo in (t["--bg"], t["--surface"], t["--surface-2"]):
        assert contraste(t["--ink"], fondo) >= 4.5             # textos y enlaces
        assert contraste(t["--muted"], fondo) >= 4.5
        assert contraste(t["--error"], fondo) >= 4.5
        assert contraste(t["--accent-strong"], fondo) >= 3     # foco y líneas
    for fondo in (t["--bg"], t["--surface"]):
        assert contraste(t["--field-border"], fondo) >= 3      # campos (RF-6.7)
    assert contraste(t["--accent-strong"], t["--bar-track"]) >= 3   # el borde del relleno, de la pista


def test_los_textos_y_enlaces_no_van_en_verde():
    for selector, cuerpo in reglas(leer("estilo.css")):
        for propiedad, valor in re.findall(r"(?<![a-z-])(color)\s*:\s*([^;]+)", cuerpo):
            assert "--accent" not in valor, f"{selector}: {propiedad}"


@pytest.mark.parametrize("selector", [
    "button, .boton", ".pestana.activa", ".estado.bien", ".barra-compat > span", ".barra-avance .relleno",
    ".rango-tramo", ".cabecera .marca::before",
])
def test_cada_relleno_verde_lleva_su_borde(selector):
    todas = reglas(leer("estilo.css"))
    cuerpo = " ; ".join(c for s, c in todas if s == selector)
    assert re.search(r"var\(--(accent|tab-active-bg|bar-fill)\)", cuerpo), selector
    assert re.search(r"border[a-z-]*\s*:[^;]*var\(--(accent-strong|btn-border)\)", cuerpo), selector


def test_el_deslizador_usa_el_verde_con_su_borde():
    css = dict(reglas(leer("estilo.css")))
    for tirador in ("::-webkit-slider-thumb", "::-moz-range-thumb"):
        cuerpo = css[f'.rango-pista input[type="range"]{tirador}']
        assert "var(--accent)" in cuerpo and "var(--accent-strong)" in cuerpo


def test_las_zonas_van_en_el_color_de_superficie():
    todas = reglas(leer("estilo.css"))
    for selector in (".panel", "fieldset.grupo"):
        assert any("background: var(--surface)" in c for s, c in todas if s == selector), selector


def test_el_pastel_no_dibuja_lineas_ni_texto():
    for selector, cuerpo in reglas(leer("estilo.css")):
        for propiedad, valor in re.findall(r"([a-z-]+)\s*:\s*([^;]+)", cuerpo):
            if "var(--accent)" in valor:
                assert propiedad in ("background", "accent-color"), f"{selector}: {propiedad}"


# --- RF-21.3 y 21.4 · radios, sombra y bordes ----------------------------------------------------
def test_los_radios_salen_de_cuatro_tokens():
    tokens = tema("claro")
    assert {k: tokens[k] for k in RADIOS} == RADIOS
    for selector, cuerpo in reglas(leer("estilo.css")):
        for valor in re.findall(r"border-radius\s*:\s*([^;]+)", cuerpo):
            validos = {"0", "var(--radius-round)", *(f"var({k})" for k in RADIOS)}
            assert valor.strip() in validos, selector


def test_una_sola_sombra_y_solo_en_lo_que_flota():
    assert "--shadow" in tema("claro") and "--shadow" in tema("oscuro")
    flotan = ("dialog.ventana", ".ayuda-globo, .ayuda-texto", "details.grupo > .casillas", ".aviso-dato",
              ".cabecera.con-menu", ".con-menu nav")
    con_sombra = {s for s, c in reglas(leer("estilo.css")) if "box-shadow" in c}
    assert con_sombra and con_sombra <= set(flotan)
    for s, c in reglas(leer("estilo.css")):
        for valor in re.findall(r"box-shadow\s*:\s*([^;]+)", c):
            assert valor.strip() in {"var(--shadow)", "none"}, s


def test_los_paneles_en_gris_claro_y_los_campos_con_su_borde():
    assert tema("claro")["--panel-border"] == tema("claro")["--line"]
    css = dict(reglas(leer("estilo.css")))
    assert "var(--field-border)" in css["input, select, textarea"]


# --- RF-21.5 · letra -----------------------------------------------------------------------------
def test_titulo_y_etiquetas_sin_mayusculas_ni_monoespaciada():
    t = tema("claro")
    assert (t["--fs-h1"], t["--fs-h1-m"], t["--fs-label"]) == ("36px", "28px", "13px")
    css = dict(reglas(leer("estilo.css")))
    for selector in (".etiqueta-mono, label:not(.casilla), th, summary.etiqueta-mono",
                     "fieldset.grupo legend",
                     ".estado", ".barra-avance .texto"):
        assert "uppercase" not in css[selector] and "--f-mono" not in css[selector], selector


# --- RF-21.7 · aviso de error --------------------------------------------------------------------
def test_el_aviso_de_error_ocupa_su_fila_y_no_flota_sobre_lo_de_debajo():
    regla = dict(reglas(leer("estilo.css")))["#aviso.error"]
    assert "display: block" in regla and "flex-basis: 100%" in regla
    assert "sticky" not in regla and "fixed" not in regla and "absolute" not in regla


def test_los_iconos_de_la_app_llevan_el_verde_y_no_la_lima():
    from PIL import Image

    for nombre in ("favicon.ico", "icono-192.png", "icono-512.png", "icono-maskable-512.png"):
        imagen = Image.open(ESTATICOS / "iconos" / nombre).convert("RGBA")
        colores = {c[:3] for _, c in imagen.getcolors(100000)}
        assert (194, 248, 203) in colores and (200, 240, 49) not in colores, nombre


def test_el_tono_fuerte_solo_dibuja_bordes_finos_y_foco():
    """D-404: un solo verde; el oscuro, nunca en una línea gruesa."""
    for selector, cuerpo in reglas(leer("estilo.css")):
        for propiedad, valor in re.findall(r"(?<![a-z-])(border[a-z-]*)\s*:\s*([^;]+)", cuerpo):
            if "--accent-strong" in valor:
                fino = propiedad == "border-color" or valor.startswith("var(--bw)")
                assert fino, f"{selector}: {propiedad}"
