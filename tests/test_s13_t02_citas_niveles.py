"""Spec 013 · T02: varias citas por línea (RF-13.2, S2) y tabla de niveles de idioma (RF-13.1, S1).
Sin listas de verbos ni de cargos (D-054): cargos, cifras y nombres propios se comprueban como siempre."""
import pytest
from pydantic import ValidationError

from horma.schemas.candidatura import TrazaFrase
from horma.tools.cv_base_afectado import cv_base_afectado
from horma.tools.verificar_trazabilidad import verificar_trazabilidad

MAESTRO = """# Ana Inventada

## Resumen
Atención al cliente en sala y barra durante cuatro años.
Gestión de pedidos y cierre de caja en turnos de fin de semana.
Coordinaba a sus compañeras de turno, un equipo de 4 personas.

## Idiomas
Inglés: nivel medio
Francés: nivel básico
"""


def _cv(linea: str) -> str:
    return f"# Ana Inventada\n\n## Resumen\n{linea}\n"


def _traza(frase: str, *citas: str) -> list[dict]:
    extra = {"fragmentos": list(citas)} if len(citas) > 1 else {}
    return [{"frase": "Ana Inventada", "fragmento": "Ana Inventada"},
            {"frase": frase, "fragmento": citas[0], **extra}]


def test_una_linea_con_dos_citas_pasa():
    linea = "Atendí a clientes en sala y barra y gestioné los pedidos y el cierre de caja."
    traza = _traza(linea, "Atención al cliente en sala y barra durante cuatro años.",
                   "Gestión de pedidos y cierre de caja en turnos de fin de semana.")
    assert verificar_trazabilidad(_cv(linea), traza, MAESTRO) == []


def test_cada_cita_debe_estar_en_las_fuentes():
    linea = "Atendí a clientes en sala y barra y gestioné los pedidos."
    traza = _traza(linea, "Atención al cliente en sala y barra durante cuatro años.", "Algo que no está")
    errores = verificar_trazabilidad(_cv(linea), traza, MAESTRO)
    assert any("El fragmento no está en" in e and "Algo que no está" in e for e in errores)


def test_una_cifra_que_no_esta_en_las_citas_sigue_fallando():
    linea = "Atendí a clientes en sala y gestioné 300 pedidos."
    traza = _traza(linea, "Atención al cliente en sala y barra durante cuatro años.",
                   "Gestión de pedidos y cierre de caja en turnos de fin de semana.")
    errores = verificar_trazabilidad(_cv(linea), traza, MAESTRO)
    assert any("«300» no aparece" in e for e in errores)


def test_una_traza_guardada_con_una_sola_cita_sigue_valiendo():
    linea = "Atendí a clientes en sala y barra."
    traza = _traza(linea, "Atención al cliente en sala y barra durante cuatro años.")
    assert verificar_trazabilidad(_cv(linea), traza, MAESTRO) == []
    assert TrazaFrase.model_validate({"frase": "a", "fragmento": "b"}).citas == ["b"]


def test_mas_de_tres_citas_no_valen():
    with pytest.raises(ValidationError):
        TrazaFrase(frase="a", fragmento="b", fragmentos=["b", "c", "d", "e"])
    assert TrazaFrase(frase="a", fragmento="b", fragmentos=["b", "c", "d"]).citas == ["b", "c", "d"]


def test_lidere_con_una_cita_que_cuenta_que_coordinaba_pasa():
    linea = "Lideré un equipo de 4 personas."
    traza = _traza(linea, "Coordinaba a sus compañeras de turno, un equipo de 4 personas.")
    assert verificar_trazabilidad(_cv(linea), traza, MAESTRO) == []


def test_nivel_medio_puede_salir_como_b2():
    linea = "Inglés B2"
    assert verificar_trazabilidad(_cv(linea), _traza(linea, "Inglés: nivel medio"), MAESTRO) == []


def test_nivel_basico_como_c1_falla():
    linea = "Francés C1"
    errores = verificar_trazabilidad(_cv(linea), _traza(linea, "Francés: nivel básico"), MAESTRO)
    assert any("«c1» no aparece" in e for e in errores)


@pytest.mark.parametrize("dicho,escrito", [("nivel básico", "A2"), ("nivel intermedio", "B1"),
                                           ("nivel avanzado", "C1"), ("nativo", "C2"),
                                           ("intermedio alto", "B2")])
def test_la_tabla_cerrada_de_niveles(dicho, escrito):
    fuente = f"## Idiomas\nInglés: {dicho}\n"
    linea = f"Inglés {escrito}"
    assert verificar_trazabilidad(_cv(linea), _traza(linea, f"Inglés: {dicho}"), fuente) == []


def test_intermedio_alto_no_es_c1():
    fuente = "## Idiomas\nInglés: intermedio alto\n"
    linea = "Inglés C1"
    assert verificar_trazabilidad(_cv(linea), _traza(linea, "Inglés: intermedio alto"), fuente)


def test_el_nivel_del_cv_puede_decirse_con_palabras_si_el_perfil_dice_el_codigo():
    fuente = "## Idiomas\nInglés B2\n"
    linea = "Inglés medio"
    assert verificar_trazabilidad(_cv(linea), _traza(linea, "Inglés B2"), fuente) == []


def test_cv_base_afectado_mira_todas_las_citas():
    traza = _traza("x", "Atención al cliente en sala y barra durante cuatro años.", "Ya no existe")
    assert cv_base_afectado(traza, MAESTRO)
    una = _traza("x", "Atención al cliente en sala y barra durante cuatro años.")
    assert not cv_base_afectado(una, MAESTRO)
