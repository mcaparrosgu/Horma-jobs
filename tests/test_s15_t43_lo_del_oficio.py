"""Spec 015 · T43 (RF-15.45): lo que habla del oficio, de los estudios o de otras personas no se quita, en
ninguna de las dos barreras; lo que habla de ella, sí."""
import pytest

from horma.flows.perfilar import _actividades_sin_sensibles, _limpiar_datos
from horma.tools.datos_delicados import tiene_dato_delicado
from horma.tools.rasgos_personales import rasgos_personales
from horma.web.services.perfil import _sin_sensibles

DEL_OFICIO = [
    "Técnico Superior en Imagen para el Diagnóstico",
    "Diagnóstico de averías en vehículos",
    "Profesora de Religión en primaria",
    "Enfermera en la Unidad de Salud Mental",
    "Integradora social con población gitana",
    "Practicante de Contabilidad en Banco Andino",
    "Colegio Madre de Dios",
    "Universidad Católica de Valencia",
    "Gestión de nóminas y afiliación a la Seguridad Social",
    "Tramitación de NIE y DNI para clientes",
    "Startup nacida en 2015",
    "Atención a niños de 3 a 6 años de edad",
    "Soy auxiliar de personas con discapacidad",
]
DE_ELLA = [
    "Atiendo a personas mayores y tengo discapacidad",
    "Trabajo con niños. Soy celiaca",
    "Mi diagnóstico es TDAH",
    "Tengo un diagnóstico de TEA",
]


@pytest.mark.parametrize("linea", DEL_OFICIO)
def test_lo_del_oficio_se_queda_en_el_filtro_y_en_el_perfil(linea):
    assert not tiene_dato_delicado(linea)
    assert rasgos_personales(linea, de_ella=True) == []
    experiencia = {"puesto": linea, "empresa": None, "origen": {"fragmento": linea}}   # extraído
    datos = {"experiencias": [experiencia]}
    assert _limpiar_datos(datos)[0] is False and len(datos["experiencias"]) == 1
    actividad = {"descripcion": linea, "inicio": "2020", "fin": None, "origen": {"fragmento": linea}}
    assert _actividades_sin_sensibles([actividad]) == ([actividad], [])
    assert _sin_sensibles({"puesto": linea, "descripcion": linea}) == (
        {"puesto": linea, "descripcion": linea}, False)   # escrito a mano


@pytest.mark.parametrize("linea", DE_ELLA)
def test_lo_suyo_se_quita_en_las_dos_barreras(linea):
    assert tiene_dato_delicado(linea)
    assert rasgos_personales(linea, de_ella=True)
    assert _sin_sensibles({"puesto": linea}) == (None, True)


def test_en_una_oferta_las_personas_jovenes_se_siguen_viendo():
    assert rasgos_personales("Buscamos personas jóvenes")
