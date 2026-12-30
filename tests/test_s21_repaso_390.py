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


def test_admin_sin_botones_de_color_y_titulos_de_tarjeta_con_subrayado_fino():
    css = leer("estilo.css")
    assert "body:has(.cabecera-admin) :is(main, dialog) :is(button, a.boton):not(" in css
    assert ".tarjeta a.titulo-oferta{ text-decoration-thickness: 1px; }" in css
    assert "text-decoration: none; }\n.tarjeta a.titulo-oferta" not in css


def test_los_avisos_de_costes_llegan_con_su_texto_y_no_se_pintan_como_porcentaje():
    from horma.web.services.costes import con_texto

    filas = [
        {"tipo": "envio_tanda", "valor": 2, "umbral": 1},
        {"tipo": "cobro_importe", "valor": 9.5, "umbral": 12},
        {"tipo": "gasto_dia", "valor": 1.5, "umbral": 1},
        {"tipo": "tasa_errores", "valor": 0.2, "umbral": 0.1},
    ]
    r = con_texto(filas)
    assert r[0]["nombre"] == "La tanda de envíos no ha salido" and r[0]["cifras"] == "2 tanda(s) con fallo"
    assert r[1]["nombre"] == "Un cobro no coincide con su compra" and "%" not in r[1]["cifras"]
    assert r[2]["cifras"] == "1.5000 USD (umbral 1.0000 USD)"
    assert r[3]["cifras"] == "20.0 % (umbral 10.0 %)"
    js = leer("costes.js")
    assert "a.nombre" in js and "a.cifras" in js and "NOMBRE_ALERTA" not in js


def test_repaso_390_b_estructura_y_espacios():
    css = leer("estilo.css")
    # «Días» y compañía: sin caja dentro de la caja a cualquier ancho (no solo en móvil)
    assert "\n.panel fieldset.grupo{ background: transparent; box-shadow: none; padding-inline: 0;" in css
    assert "padding-bottom: 0; }\n.panel fieldset.grupo legend" in css
    assert ".panel fieldset.grupo legend{ padding-inline: 0; }" in css
    assert ".fila > form.editor{ flex: 1 1 100%; min-width: 0; }" in css  # 12
    assert ".aun-vacio > button.boton-texto{ padding-inline: 0; }" in css  # 24
    assert ".fila:has(> details) > :is(button, .boton){ flex: 1 1 100%; }" in css  # 27
    assert "#subir-doc > label{ flex: 1 1 100%; }" in css
    assert ".tarjeta-detalle form.editor > p.suave{ margin-bottom: 1.4rem; }" in css  # 34
    assert ".ideas-medir > p{ margin: 12px 0; }" in css  # 36
    assert ".cv-hoja{ padding-inline: 16px; }" in css  # 39
    assert "#vigia > li{ min-height: 0; padding-block: 6px; }" in css  # 40


def test_la_factura_va_a_la_derecha_de_su_compra_como_los_demas_enlaces():
    js = leer("configuracion.js")
    assert 'const linea = nodo("div", null, "linea");' in js
    assert "linea.append(dato, ver);" in js


def test_la_captura_de_recuperar_se_simula_sin_tocar_la_base():
    js = (ESTATICOS.parent.parent.parent / "tests" / "capturas.js").read_text(encoding="utf-8")
    assert "'**/api/cuenta/baja'" in js and "recuperar.html" in js
