"""011, parte 2, bloque B: la regla de envío (RF-11.3b, 11.3c; T13) y RT-10 por regla (T12). Sin BD."""
import pytest

from horma.schemas import candidatura as c
from horma.tools.regla_envio import Candidata, Puesto, Regla, empresa_norm, entra

REGLA = Regla(compatibilidad_minima=75)
PUESTOS = [Puesto("Camarera", True), Puesto("Dependienta", False)]


def candidata(**cambios) -> Candidata:
    base = dict(titulo="Camarero/a de sala", empresa="Bar Luna S.L.", nota=80, pasa_filtros=True,
                vigente=True, portal="Teamtailor", automatico=True, exige_cuenta=False)
    return Candidata(**{**base, **cambios})


def test_cumple_todo_entra():
    assert entra(candidata(), REGLA, PUESTOS).estado == "entra"


@pytest.mark.parametrize("cambios, motivo", [
    ({"pasa_filtros": False}, "filtros"),
    ({"titulo": "Enfermera"}, "puesto"),
    ({"titulo": "Dependienta de moda"}, "puesto"),          # puesto no activo para el envío
    ({"nota": 74}, "compatibilidad"),
    ({"nota": None}, "compatibilidad"),
    ({"vigente": False}, "vigente"),
    ({"automatico": False, "portal": None}, "canal"),
    ({"exige_cuenta": True}, "canal"),
    ({"admitido": False}, "canal"),
])
def test_cada_condicion_sola_la_deja_fuera(cambios, motivo):
    r = entra(candidata(**cambios), REGLA, PUESTOS)
    assert (r.estado, r.motivo) == ("fuera", motivo)


def test_empresa_excluida_o_con_candidatura_reciente():
    regla = Regla(compatibilidad_minima=75, excluidos=("luna",))
    assert entra(candidata(), regla, PUESTOS).motivo == "empresa_excluida"
    recientes = {empresa_norm("BAR LUNA, S.L.")}
    assert entra(candidata(), REGLA, PUESTOS, recientes=recientes).motivo == "candidatura_reciente"


def test_sin_empresa_no_cuenta_como_repetida():
    assert entra(candidata(empresa=None), REGLA, PUESTOS, recientes={""}).estado == "entra"


def test_un_eliminatorio_que_no_consta_queda_pendiente():
    assert entra(candidata(eliminatorios=("inglés B2",)), REGLA, PUESTOS).estado == "pendiente"
    # Si además falla otra condición, ni siquiera queda pendiente.
    assert entra(candidata(eliminatorios=("x",), nota=10), REGLA, PUESTOS).estado == "fuera"


PARES = [  # (puesto de envío, título de la oferta, ¿es su puesto?)
    ("Camarera", "Camarero/a para restaurante", True),
    ("Camarera", "Ayudante de cocina", False),
    ("Dependienta", "Dependiente/a de moda", True),
    ("Dependienta", "Responsable de almacén", False),
    ("Auxiliar administrativo", "Auxiliar administrativa contable", True),
    ("Auxiliar administrativo", "Auxiliar de enfermería", False),
    ("Auxiliar administrativo", "Administrativo de sistemas", False),
    ("Jefe de sala", "Jefa de sala", True),
    ("Jefe de sala", "Jefe de obra", False),
    ("Recepcionista", "Recepcionista de hotel", True),
    ("Recepcionista", "Operario de producción", False),
]


@pytest.mark.parametrize("puesto, titulo, es", PARES)
def test_ningun_rol_ajeno_entra(puesto, titulo, es):
    r = entra(candidata(titulo=titulo), REGLA, [Puesto(puesto, True)])
    assert (r.estado == "entra") is es


def test_un_puesto_generico_solo_vale_en_su_familia():
    p = [Puesto("Manager", True)]
    c1 = candidata(titulo="Manager", familia_perfil="hosteleria", familia_oferta="tecnologia")
    c2 = candidata(titulo="Manager", familia_perfil="hosteleria", familia_oferta="hosteleria")
    assert entra(c1, REGLA, p).motivo == "puesto"
    assert entra(c2, REGLA, p).estado == "entra"


# --- RT-10 en la máquina de estados (T12) ------------------------------------------------------------
def test_la_regla_activa_y_consentida_aprueba():
    assert c.aprobacion_por_regla("borrador", activa=True, pausada=False, consentida=True) == "aprobada"


@pytest.mark.parametrize("activa, pausada, consentida", [
    (False, False, True), (True, True, True), (True, False, False),   # apagada, pausada, sin o retirado
])
def test_sin_regla_vigente_no_aprueba(activa, pausada, consentida):
    with pytest.raises(c.TransicionInvalida):
        c.aprobacion_por_regla("borrador", activa=activa, pausada=pausada, consentida=consentida)


def test_la_regla_solo_aprueba_un_borrador():
    with pytest.raises(c.TransicionInvalida):
        c.aprobacion_por_regla("enviada", activa=True, pausada=False, consentida=True)
