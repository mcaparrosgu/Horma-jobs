"""Spec 021, T01 · base visual (RF-21.1 a 21.9): acento, radios, sombra, letra, contraste y aviso."""
import re
from pathlib import Path

import pytest

ESTATICOS = Path(__file__).parents[1] / "horma" / "web" / "static"
ACENTO = "#2bdfe1"
ANTERIORES = ("#c2f8cb", "#1f7a3a", "#c8f031")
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


# --- RF-21.1 · el acento, en un token -------------------------------------------------------------
def test_el_acento_aparece_una_sola_vez_y_solo_en_tokens():
    tokens = sin_comentarios(leer("tokens.css")).lower()
    assert tokens.count(ACENTO) == 1
    for p in ESTATICOS.rglob("*"):
        if p.suffix not in {".css", ".html", ".js", ".webmanifest", ".svg"}:
            continue
        texto = p.read_text(encoding="utf-8").lower()
        for valor in ANTERIORES + (() if p.name == "tokens.css" or p.suffix == ".svg" else (ACENTO,)):
            assert valor not in texto, f"{p.name}: {valor}"


def test_los_tokens_que_repetian_el_color_salen_del_acento():
    css = sin_comentarios(leer("tokens.css"))
    for token in ("--bar-fill", "--tab-active-bg"):
        assert set(re.findall(token + r"\s*:\s*([^;]+);", css)) == {"var(--accent)"}, token
    for token in ("--accent-strong", "--accent-text", "--btn-border", "--line", "--field-border",
                  "--panel-border", "--bw"):
        assert token not in css and token not in leer("estilo.css"), token


# --- RF-21.1 y 21.2 · colores (D-404 y D-416) ----------------------------------------------------
@pytest.mark.parametrize("cual, bg, surface", [("claro", "#fbfbfb", "#ffffff"),
                                               ("oscuro", "#0f1113", "#1a1d20")])
def test_fondo_zonas_y_acento_son_los_elegidos(cual, bg, surface):
    t = tema(cual)
    assert (t["--bg"].lower(), t["--surface"].lower(), t["--accent"].lower()) == (bg, surface, ACENTO)


@pytest.mark.parametrize("cual", ["claro", "oscuro"])
def test_contraste_del_texto_y_del_foco(cual):
    t = tema(cual)
    assert contraste(t["--on-accent"], t["--accent"]) >= 10        # texto oscuro sobre el acento
    for fondo in (t["--bg"], t["--surface"], t["--surface-2"]):
        for token in ("--ink", "--muted", "--error"):
            assert contraste(t[token], fondo) >= 4.5, token
    assert t["--focus"] == f"3px solid {t['--ink']}"               # RF-6.7c, en el color del texto


def test_los_textos_y_enlaces_no_van_en_verde():
    for selector, cuerpo in reglas(leer("estilo.css")):
        for propiedad, valor in re.findall(r"(?<![a-z-])(color)\s*:\s*([^;]+)", cuerpo):
            assert "--accent" not in valor, f"{selector}: {propiedad}"


# --- RF-21.2 y 21.4 · sin bordes ni separadores (D-416) ------------------------------------------
def test_ninguna_regla_dibuja_un_borde_ni_un_separador():
    for selector, cuerpo in reglas(leer("estilo.css")):
        if "chevron::after" in selector:   # el chevrón es un icono
            continue
        for propiedad, valor in re.findall(r"(?<![a-z-])(border[a-z-]*)\s*:\s*([^;]+)", cuerpo):
            if propiedad not in ("border-radius", "border-collapse"):
                assert valor.strip() in ("0", "none"), f"{selector}: {propiedad}: {valor}"
        if ":focus" not in selector:
            for valor in re.findall(r"(?<![a-z-])outline\s*:\s*([^;]+)", cuerpo):
                assert valor.strip() in ("0", "none"), f"{selector}: outline: {valor}"
        assert "accent-strong" not in cuerpo and "gradient(90deg" not in cuerpo, selector


def test_los_controles_nativos_no_traen_el_borde_del_navegador():
    css = dict(reglas(leer("estilo.css")))
    assert "border: 0" in css["fieldset"] and "border: 0" in css["dialog"]
    assert "border: 0" in css["input, select, textarea"]


def test_campos_y_botones_secundarios_van_en_gris():
    css = dict(reglas(leer("estilo.css")))
    for selector in ("input, select, textarea", "button.secundario, .boton.secundario, .secundario"):
        assert "background: var(--surface-2)" in css[selector], selector


def test_lo_anadido_y_lo_quitado_se_distinguen_sin_color():
    css = dict(reglas(leer("estilo.css")))
    assert 'content: "+ "' in css[".linea-anadida::before"]
    assert 'content: "− "' in css[".linea-quitada::before"]


def test_las_zonas_van_en_el_color_de_superficie():
    todas = reglas(leer("estilo.css"))
    for selector in (".panel", "fieldset.grupo"):
        assert any("background: var(--surface)" in c for s, c in todas if s == selector), selector


def test_el_acento_no_dibuja_lineas_ni_texto():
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


def test_dos_sombras_la_de_lo_que_flota_y_la_leve_de_las_tarjetas_en_claro():
    assert tema("claro")["--shadow-card"] != "none" and tema("oscuro")["--shadow-card"] == "none"
    flotan = {"dialog.ventana", "dialog.panel-lateral", ".ayuda-globo, .ayuda-texto",
              "details.grupo > .casillas",
              ".aviso-dato", ".cabecera.con-menu", ".con-menu nav"}
    css = reglas(leer("estilo.css"))
    for s, c in css:
        for valor in re.findall(r"box-shadow\s*:\s*([^;]+)", c):
            assert valor.strip() in ({"var(--shadow)"} if s in flotan else {"var(--shadow-card)"}), s
    for selector in (".panel", ".tarjeta-oferta", "fieldset.grupo"):
        assert any("var(--shadow-card)" in c for s, c in css if s == selector), selector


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


def test_los_iconos_son_la_h_en_el_acento_sobre_fondo_claro():
    """RF-21.1b: el mismo icono en la pestaña, la app instalada y el iPhone."""
    from PIL import Image

    for nombre in ("favicon.ico", "icono-192.png", "icono-512.png", "icono-maskable-512.png",
                   "apple-touch-icon.png"):
        imagen = Image.open(ESTATICOS / "iconos" / nombre).convert("RGBA")
        colores = {c[:3] for _, c in imagen.getcolors(100000)}
        assert {(43, 223, 225), (251, 251, 251)} <= colores, nombre
        assert (26, 28, 30) not in colores and imagen.getpixel((0, 0)) == (251, 251, 251, 255), nombre
        assert not colores & {(200, 240, 49), (194, 248, 203)}, nombre


# --- RF-21.1b · el logo (D-417) ------------------------------------------------------------------
def test_la_marca_es_la_h_en_el_acento_y_se_precarga():
    marca = dict(reglas(leer("estilo.css")))[".cabecera .marca::before"]
    assert "background: var(--accent)" in marca and "/static/iconos/marca.svg" in marca
    assert "<path" in leer("iconos/marca.svg") and "/static/iconos/marca.svg" in leer("sw.js")


def test_el_tono_fuerte_solo_dibuja_bordes_finos_y_foco():
    """D-404: un solo verde; el oscuro, nunca en una línea gruesa."""
    for selector, cuerpo in reglas(leer("estilo.css")):
        for propiedad, valor in re.findall(r"(?<![a-z-])(border[a-z-]*)\s*:\s*([^;]+)", cuerpo):
            if "--accent-strong" in valor:
                fino = propiedad == "border-color" or valor.startswith("var(--bw)")
                assert fino, f"{selector}: {propiedad}"
