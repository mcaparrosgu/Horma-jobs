"""Spec 014 · T08 (RT-19): fuera correos, teléfonos y nombres de personas; el resto no se toca."""
import pytest
from ingesta_falsa import ApiFalsa, Web, correr, fuente

from horma.ingesta.limpiar import limpiar
from horma.tools.normalizar import huella

# Datos personales inventados, con la forma de cada web.
ECYL = ("Interesados enviar CV a seleccion.rrhh@empresa-inventada.es o llamar al 983 12 34 56. "
        "Móvil: +34 600.123.456 / 666777888. Persona de contacto: Marta Pérez Gil. "
        "También maria (at) ejemplo.com y https://wa.me/34600111222")
MICHAEL_PAGE = ("Consultoría líder.\nNombre del consultor\nJuan García López\n"
                "Nombre del consultor: Lucía Sanz\nReferencia: 102030405")
PERSONALES = ["seleccion.rrhh", "983 12 34 56", "600.123.456", "666777888", "Marta", "Pérez", "maria",
              "34600111222", "Juan García", "Lucía", "Ana Ruiz", "91-123-45-67", "Pedro", "912 345 678",
              "600 11 22 33"]


@pytest.mark.parametrize("texto", [
    ECYL, MICHAEL_PAGE, "Preguntar por Ana Ruiz en el 91-123-45-67",
    "A la atención de Pedro Gómez, tlf. 912 345 678", "WhatsApp (+34) 600 11 22 33"])
def test_los_datos_personales_se_retiran(texto):
    limpio = limpiar(texto)
    assert not [d for d in PERSONALES if d in limpio], limpio


@pytest.mark.parametrize("texto", [
    "Salario: 24.000 - 30.000 € brutos/año", "Presupuesto de 600.000.000 €", "Facturación: 700 000 000 EUR",
    "Publicada: 2026-11-30. Cierre: 30/11/2026", "Ref. 912345678", "Expediente: 600123456",
    "https://empleo.test/oferta/912345678", "URL: https://empleo.test/j?id=666777888",
    "Contacto con clientes: atención telefónica en horario de 9 a 18",
    "Código postal 28001, convenio 99000875011981", "Python 3.11 y SAP S/4HANA",
])
def test_importes_fechas_e_identificadores_no_se_tocan(texto):
    assert limpiar(texto) == texto


def test_lo_que_llega_a_la_api_ya_va_limpio():
    oferta = {"title": "Dependiente/a", "description": ECYL, "contacto": "Marta Pérez", "location": "Madrid",
              "url": "https://empleo.test/oferta/1"}
    web = Web({"empleo.test/api": {"jobs": [{**oferta, "id": "1"}, oferta]}})
    api = ApiFalsa()
    correr(api, fuente(mapeo={"lista": "jobs", "id": "id", "titulo": "title", "descripcion": "description",
                              "empresa": "contacto", "ubicacion": "location", "url": "url"}), web)
    assert len(api.publicadas) == 2
    for o in api.publicadas:
        assert not [d for d in PERSONALES if d in o.texto], o.texto
    assert api.publicadas[1].id_externo == huella(api.publicadas[1].texto)  # el id no sale del texto sucio
