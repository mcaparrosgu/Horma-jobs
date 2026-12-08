"""013, T15 (8-dic): el resumen del CV, frase a frase, y «Manejo/Manejé» como el mismo dato. Casos 11, 25 y 32
de la pasada única: antes fallaban por el verificador, no por el redactor."""
from horma.evals import _cabeceras
from horma.tools.verificar_trazabilidad import verificar_trazabilidad

MAESTRO = """# Ana Ferrer
## Experiencia
Camarera · Bar Sol · 2021-2024
- Atención de mesas y barra en un bar de 40 plazas
- Gestión de la caja al cierre
- Manejo de TPV y de comandas
## Formación
Técnico en Servicios de Restauración · IES Ausiàs March · 2017-2019
"""


BAR = "Atención de mesas y barra en un bar de 40 plazas."


def _t(frase, fragmento):
    return {"frase": frase, "fragmento": fragmento, "fragmentos": []}


TRAZA = [
    _t("Camarera en Bar Sol entre 2021 y 2024.", "Camarera · Bar Sol · 2021-2024"),
    _t(BAR, BAR[:-1]),
    _t("Gestión de la caja al cierre.", "Gestión de la caja al cierre"),
    _t("Manejé TPV y comandas.", "Manejo de TPV y de comandas"),
    _t("Manejo de TPV y de comandas.", "Manejo de TPV y de comandas"),
]


def test_caso_11_manejo_y_manejé_son_el_mismo_dato():   # una frase por línea
    cv = ("# Ana Ferrer\n\n## Resumen\nCamarera en Bar Sol entre 2021 y 2024.\n"
          "Atención de mesas y barra en un bar de 40 plazas.\nManejé TPV y comandas.\n")
    assert verificar_trazabilidad(cv, TRAZA, [MAESTRO]) == []


def test_caso_25_un_resumen_en_una_linea_lleva_la_traza_de_cada_frase():
    cv = ("# Ana Ferrer\n\n## Resumen\nCamarera en Bar Sol entre 2021 y 2024. Atención de mesas y barra en "
          "un bar de 40 plazas. Gestión de la caja al cierre. Manejo de TPV y de comandas.\n")
    assert verificar_trazabilidad(cv, TRAZA, [MAESTRO]) == []


def test_una_frase_del_resumen_sin_traza_sigue_fallando():
    cv = "# Ana Ferrer\n\n## Resumen\nCamarera en Bar Sol entre 2021 y 2024. Hablo francés con fluidez.\n"
    errores = verificar_trazabilidad(cv, TRAZA, [MAESTRO])
    assert len(errores) == 1 and "Hablo francés" in errores[0]


def test_una_frase_con_un_dato_inventado_en_el_resumen_sigue_fallando():
    cv = "# Ana Ferrer\n\n## Resumen\nAtención de mesas y barra en un bar de 80 plazas.\n"
    traza = [_t(BAR.replace("40", "80"), BAR[:-1])]
    assert verificar_trazabilidad(cv, traza, [MAESTRO])


def test_caso_32_el_resumen_con_puntos_medios_no_cuenta_como_cabecera():
    cv = ("# Ana Ferrer\n\n## Resumen\nCamarera · Bar Sol · 2021-2024. Manejo de TPV y de comandas.\n\n"
          "## Experiencia\nCamarera · Bar Sol · 2021-2024\n")
    assert _cabeceras(cv, sin_titular=True) == {"camarera · bar sol · 2021-2024"}
