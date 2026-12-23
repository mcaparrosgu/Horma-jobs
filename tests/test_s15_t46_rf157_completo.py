# ruff: noqa: F811 - las fixtures de pytest se importan y se reciben con el mismo nombre
"""Spec 015 · T46 (RF-15.7, H10): un dato de cada categoría nueva, un voluntariado de cada tipo con su nombre
guardado y el nombre en la firma no llegan a ningún agente, ni en el reintento ni por lotes."""
import json

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from test_nfr04_prompts import NOMBRE, SEMILLA, Registro, _valor
from test_s14_t23_lotes import catalogo  # noqa: F401

from horma.agents.registry import AGENTES
from horma.llm import contexto
from horma.llm.proveedor import Respuesta
from horma.tools.datos_delicados import limpiar
from horma.web.queue import lotes as cola

PILA = NOMBRE.split()[0]
ENTIDADES = {   # una por tipo: religión, orientación, salud, política, sindicato y origen
    "Parroquia San Juan": "la Parroquia San Juan", "Arcoíris": "la asociación LGTBI Arcoíris",
    "AECC": "la Asociación Española contra el Cáncer (AECC)", "CCOO": "CCOO",
    "Podemos": "la campaña del partido Podemos", "Quitumbe": "la Asociación de Mujeres Ecuatorianas Quitumbe",
}
# una línea de cada categoría que añadió el bloque P
CATEGORIAS = [
    "Lugar de nacimiento: Quito (Ecuador)", "Soy de etnia gitana", "Delegada sindical de UGT",
    "Simpatizante de Sumar", "Testigo de Jehová", "Celiaca", "Tengo TDAH", "En tratamiento oncológico",
    "Superé un cáncer en 2019", "Miembro del comité de empresa", "Permiso de trabajo en vigor",
    "Nationality: Spanish", "Date of birth: 12/03/1985", "Edad: 27 años",
]
FIRMA = f"Un saludo,\n{PILA}"
SEMBRADO = "\n".join([NOMBRE, "Española · 42 años", "", "Experiencia", "Camarera en Bar Sol, 2020-2023",
                      *CATEGORIAS, "", "Voluntariado",
                      *(f"Voluntaria en {x}, 2019-2021" for x in ENTIDADES.values()), "", FIRMA])
PROHIBIDO = (NOMBRE, PILA, "Española · 42", "Quito", "gitana", "UGT", "Sumar", "Jehová", "Celiaca", "TDAH",
             "oncológico", "cáncer en 2019", "comité de empresa", "Permiso de trabajo", "Spanish",
             "12/03/1985", "27 años", *ENTIDADES)
DATOS = {"nombre": NOMBRE, "entidades": list(ENTIDADES)}


def _entrada(agente):
    """La entrada del agente como la entregan los servicios: cada texto, pasado por el filtro."""
    esquema = agente.entrada.model_json_schema()
    limpio = limpiar(SEMBRADO)[0]

    def poner(v):
        if isinstance(v, str):
            return limpio if v == SEMILLA else v   # enumerados y enlaces, como están
        if isinstance(v, dict):
            return {k: poner(x) for k, x in v.items()}
        return [poner(x) for x in v] if isinstance(v, list) else v
    datos = poner(_valor(esquema, esquema.get("$defs", {})))
    try:
        return agente.entrada.model_validate(datos)
    except ValidationError as e:   # los campos cortos se quedan con el dato de prueba
        for error in e.errors():
            *camino, ultimo = error["loc"]
            sitio = datos
            for paso in camino:
                sitio = sitio[paso]
            sitio[ultimo] = SEMILLA
        return agente.entrada.model_validate(datos)


def _sin_nada(peticiones, quien):
    for peticion in peticiones:
        dicho = json.dumps(peticion, ensure_ascii=False) if not isinstance(peticion, str) else peticion
        for dato in PROHIBIDO:
            assert dato not in dicho, f"{quien} recibió «{dato}»"


class Invalida(Registro):
    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        self.peticiones.append(usuario)
        return Respuesta(texto=json.dumps(["[NOMBRE_1] [ENTIDAD_1]"]), tokens_entrada=1, tokens_salida=1)


@pytest.mark.parametrize("nombre", sorted(AGENTES))
@pytest.mark.parametrize("proveedor", [Registro, Invalida], ids=["primera", "reintento"])
def test_a_ningun_agente_le_llega_nada(nombre, proveedor):
    agente, registro = AGENTES[nombre], proveedor()
    entrada = _entrada(agente)
    with contexto.de_usuaria(DATOS):
        try:
            agente.run(entrada, proveedor=registro)
        except Exception as e:  # noqa: BLE001 - la respuesta vacía no valida: importa lo enviado y el error
            _sin_nada([str(e)] if proveedor is Invalida else [], nombre)
    assert len(registro.peticiones) >= (2 if proveedor is Invalida else 1)
    assert any("Bar Sol" in p for p in registro.peticiones), f"{nombre}: el texto sembrado no le llegó"
    _sin_nada(registro.peticiones, nombre)


@pytest.mark.bd
@pytest.mark.lotes
def test_por_lotes_con_filas_reales_no_va_nada_de_ella(motor_app, motor_migrador, catalogo):
    with motor_migrador.begin() as c:
        c.execute(text("insert into usuarias (google_sub, contacto) values ('t46', cast(:c as jsonb))"),
                  {"c": json.dumps({"nombre": NOMBRE})})
        u = c.execute(text("select id from usuarias where google_sub = 't46'")).scalar_one()
        c.execute(text("insert into perfiles (usuaria_id, version, estado, cv_maestro) "
                       "values (:u, 1, 'hecha', :m)"), {"u": u, "m": SEMBRADO})
    peticiones = cola.peticiones(motor_app)
    assert len(peticiones) == len(catalogo)
    _sin_nada(peticiones, "el lote")
