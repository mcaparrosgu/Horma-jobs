"""Repaso a 390 px (spec 021, RF-21.1, 21.6 y 21.7; D-460): arreglos que se comprueban sin navegador."""

from pathlib import Path

ESTATICOS = Path(__file__).resolve().parent.parent / "horma" / "web" / "static"


def leer(nombre):
    return (ESTATICOS / nombre).read_text(encoding="utf-8")


def test_velo_negro_fijo_en_los_dos_temas():
    assert "--scrim: rgb(0 0 0 / 0.55)" in leer("tokens.css")
    css = leer("estilo.css")
    assert css.count("background: var(--scrim)") == 2 and "color-mix" not in css


def test_placeholder_y_aviso_vacio_y_deshabilitado_legibles():
    css = leer("estilo.css")
    assert "::placeholder{ color: var(--muted); opacity: 1; }" in css
    assert "#aviso:empty{ min-height: 0; margin: 0; }" in css
    assert "button:disabled, button:disabled:hover{ background: var(--surface-2); color: var(--muted);" in css
    assert "opacity: 0.55" not in css


def test_las_tablas_de_admin_ajustan_linea_en_movil():
    css = leer("estilo.css")
    assert ".tabla-datos td, .tabla-costes td{ white-space: normal;" in css


def test_ofertas_propias_sin_raya_y_catalogo_en_masculino_generico():
    js = leer("ofertas.js")
    assert "estado(o.analizada_en ? `${TEXTOS.anadidaPorTi} · analizada el" in js
    assert "Añadida por un usuario" in leer("catalogo.js")
    assert "Añadida por una usuaria" not in leer("catalogo.js")


def test_borrar_va_en_gris_y_solo_el_si_borrar_en_rojo_d460():
    css = leer("estilo.css")
    assert "button.secundario.peligro, button.secundario.peligro:hover{ color: var(--error); }" in css
    assert 'id="confirmar-borrar" class="secundario peligro"' in leer("configuracion.html")
    assert 'type="submit" class="secundario">Excluir y borrar sus ofertas' in leer("ingesta.html")
    assert 'id="borrar" type="button" class="secundario" hidden' in leer("aviso.html")
    assert '"Sí, borrar", async' in leer("candidatura.js")
    assert '"secundario peligro"' in leer("candidatura.js")
    assert leer("perfil.js").count('"secundario peligro"') == 2


def test_admin_sin_botones_de_color_y_titulos_de_tarjeta_sin_linea_gruesa():
    css = leer("estilo.css")
    assert "body:has(.cabecera-admin) :is(main, dialog) :is(button, a.boton):not(" in css
    assert ".tarjeta a.titulo-oferta{ text-decoration: none; }" in css
