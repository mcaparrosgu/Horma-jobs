"""Spec 013 · T07 (parte de código): rúbricas del CV y de la carta, tratamiento y oferta sin carta."""

from horma.tools.medir_ats import medir_ats
from horma.tools.rubrica_carta import comprobar_carta, tratamientos_mezclados
from horma.tools.rubrica_cv import comprobar_cv
from horma.tools.tratamiento import pide_carta, tratamiento

OFERTA = (
    "Camarero de sala en Hotel Marina. Se encarga de atender a los clientes en sala y barra con rapidez "
    "y trato amable. Se ofrece contrato indefinido."
)
CV = """# Ana Inventada

## Resumen
Camarera de sala con cuatro años de experiencia en restauración y atención al público.

## Experiencia
**Camarera** · Bar Sol · 2020-2022
- Atendí sala y barra en turnos de fin de semana.
- Preparé el cierre de caja de cada turno.
"""


def test_un_cv_correcto_no_da_errores():
    errores, _ = comprobar_cv(CV, OFERTA, "Camarero de sala", "Hotel Marina")
    assert errores == []


def test_seis_palabras_copiadas_de_la_oferta_fallan_y_el_titulo_del_puesto_no():
    copia = CV.replace(
        "Atendí sala y barra en turnos de fin de semana.",
        "Atender a los clientes en sala y barra con rapidez y trato amable.",
    )
    errores, _ = comprobar_cv(copia, OFERTA, "Camarero de sala", "Hotel Marina")
    assert any("Copia palabras seguidas de la oferta" in e for e in errores)
    titulo = CV.replace(
        "Atendí sala y barra en turnos de fin de semana.", "Trabajé como camarero de sala en un hotel."
    )
    assert comprobar_cv(titulo, OFERTA, "Camarero de sala en Hotel Marina", "")[0] == []


def test_seis_vinetas_en_un_puesto_fallan():
    vinetas = "\n".join(f"- Hice la tarea {chr(97 + i)} del turno con orden." for i in range(6))
    errores, _ = comprobar_cv(CV.split("- Atendí")[0] + vinetas + "\n", OFERTA)
    assert any("6 viñetas" in e for e in errores)


def test_resumen_largo_vineta_larga_y_verbo_repetido_fallan():
    largo = " ".join(["palabra"] * 81)
    assert any(
        "resumen" in e
        for e in comprobar_cv(
            CV.replace(
                "Camarera de sala con cuatro años de experiencia en restauración y atención al público.",
                largo,
            ),
            "",
        )[0]
    )
    vineta = "- " + " ".join(["dato"] * 31)
    assert any("31 palabras" in e for e in comprobar_cv(CV + vineta + "\n", "")[0])
    repetido = CV + "- Atendí mesas.\n- Atendí pedidos.\n- Atendí llamadas.\n"
    assert any("«atendi»" in e for e in comprobar_cv(repetido, "")[0])


def test_los_minimos_son_sugerencias_no_errores():
    errores, sugerencias = comprobar_cv(CV.replace("- Preparé el cierre de caja de cada turno.\n", ""), "")
    assert errores == [] and len(sugerencias) >= 1


CARTA = (
    "Hola, equipo de selección de Hotel Marina:\n"
    + "\n".join(
        f"El puesto de Camarero de sala me interesa porque llevo cuatro años atendiendo mesas {x}. "
        "Ordeno la barra, cobro y cierro la caja de cada turno con calma. Aprendí a trabajar con "
        "rapidez en la temporada alta y a tratar con amabilidad a cada cliente del local."
        for x in ("en una cafetería de barrio", "durante los fines de semana", "con equipos de seis personas")
    )
    + "\nMe gustaría contarlo en una entrevista.\nUn saludo"
)


def test_una_carta_correcta_pasa():
    assert comprobar_carta(CARTA, OFERTA, "Camarero de sala", "Hotel Marina") == []


def test_vuestra_y_ustedes_mezclados_fallan():
    assert tratamientos_mezclados("Me interesa vuestra oferta. Les escribo a ustedes.")
    errores = comprobar_carta(
        CARTA + "\nMe interesa vuestra oferta y espero que ustedes me lean.",
        OFERTA,
        "Camarero de sala",
        "Hotel Marina",
    )
    assert any("mezcla" in e for e in errores)


def test_quedo_a_su_disposicion_esta_en_la_lista_negra():
    errores = comprobar_carta(
        CARTA.replace("Un saludo", "Quedo a su disposición.\nUn saludo"),
        OFERTA,
        "Camarero de sala",
        "Hotel Marina",
    )
    assert any("lista negra" in e for e in errores)


def test_la_carta_corta_sin_empresa_y_con_todos_los_parrafos_iguales_falla():
    errores = comprobar_carta(
        "Hola:\nTrabajé en un bar.\nTrabajé en otro bar.\nTrabajé en un hotel.\nUn saludo",
        OFERTA,
        "Camarero de sala",
        "Hotel Marina",
    )
    texto = " ".join(errores)
    assert "palabras" in texto and "no nombra la empresa" in texto and "empiezan igual" in texto


def test_manejo_de_ordenador_no_sale_como_hueco():
    oferta = {"requisitos": ["Manejo de ordenador", "Carné de manipulador"], "taxonomia": {"stack": []}}
    m = medir_ats(CV, oferta, CV)
    assert m["ausentes_sin_origen"] == ["Carné de manipulador"]


def test_el_tratamiento_sale_de_la_oferta_y_la_carta_se_puede_no_pedir():
    assert tratamiento("Te ofrecemos un contrato. Únete a nuestro equipo y tienes formación.") == "tu"
    assert tratamiento("Le ofrecemos un puesto. Envíe su currículum.") == "usted"
    assert tratamiento("Camarero de sala.", "usted") == "usted"
    assert pide_carta(OFERTA) and not pide_carta("Camarero. Sin carta de presentación, solo el CV.")
    assert pide_carta("Adjunta tu carta de presentación obligatoria. Sin carta de presentación no se mira.")


def test_medir_ats_da_las_tres_sugerencias_sin_forzar():
    from horma.tools.medir_ats import medir_ats
    oferta = {"titulo": "Camarera de sala", "requisitos": [], "taxonomia": {"stack": []}}
    cv = "# Ana\n\n## Experiencia\nCamarera de sala · Bar Sol · 2020-2022\n- Manejo de TPV y de caja.\n"
    m = medir_ats(cv, oferta, cv)
    texto = " ".join(m["sugerencias"])
    assert "Camarera de sala" in texto and "TPV" in texto
    ya = ("# Ana\nCamarera de sala con TPV (terminal punto de venta)\n"
          "## Experiencia\nCamarera de sala · Bar Sol · 2020\n")
    assert medir_ats(ya, oferta, ya)["sugerencias"] == []
