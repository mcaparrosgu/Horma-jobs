"""F27 · H3 y H10: el reintento de validación no devuelve al modelo el nombre ni el contacto ya repuestos
(RF-15.4, RT-21). El proveedor responde con un marcador en un campo que no valida; al reponerlo, el error de
Pydantic llevaría el dato real."""
import json

import pytest
from pydantic import BaseModel

from horma.llm import contexto
from horma.llm.gateway import SalidaInvalida, completar
from horma.llm.proveedor import Respuesta

NOMBRE = "Lucía Fernández Gómez"
CORREO = "lucia.fernandez@correo-inventado.es"
TELEFONO = "+34 612 34 56 78"


class Entrada(BaseModel):
    texto: str


class Salida(BaseModel):
    numero: int   # un marcador repuesto («Lucía…») no es un entero: la validación falla


class Registro:
    def __init__(self, marcador: str):
        self.marcador = marcador
        self.peticiones: list[str] = []

    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        self.peticiones.append(usuario)
        return Respuesta(texto=json.dumps({"numero": self.marcador}), tokens_entrada=1, tokens_salida=1)


@pytest.mark.parametrize("marcador, real", [("[NOMBRE_1]", NOMBRE), ("[CORREO_1]", CORREO)])
def test_el_reintento_no_lleva_el_dato_ya_repuesto(marcador, real):
    prov = Registro(marcador)
    with contexto.de_usuaria({"nombre": NOMBRE}), pytest.raises(SalidaInvalida) as exc:
        completar(agente="prueba", prompt="p", entrada=Entrada(texto=f"{NOMBRE} {CORREO}"),
                  esquema_salida=Salida, proveedor=prov)
    assert len(prov.peticiones) == 2   # una llamada y un reintento con el error de validación
    for peticion in prov.peticiones:
        for dato in ("Lucía", "Fernández", "Gómez", "lucia.fernandez", "correo-inventado", real):
            assert dato not in peticion, dato
    assert "Tu respuesta anterior no cumplía el esquema" in prov.peticiones[1]
    assert real not in str(exc.value)   # tampoco en el error que sube


def test_el_reintento_tapa_tambien_un_telefono_repuesto():
    prov = Registro("[TELEFONO_1]")
    with contexto.de_usuaria({"nombre": NOMBRE}), pytest.raises(SalidaInvalida):
        completar(agente="prueba", prompt="p", entrada=Entrada(texto=f"Llámame al {TELEFONO}"),
                  esquema_salida=Salida, proveedor=prov)
    assert all("612 34 56 78" not in p for p in prov.peticiones)
