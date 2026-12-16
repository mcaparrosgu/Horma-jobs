# ruff: noqa: E501 - nombres de test largos
"""F27 · H10 (parte que no depende de H1; RF-15.4, RF-15.5, RF-15.7, RT-21). Sin base.
1) Lo que los servicios entregan a los agentes ya va sin lo delicado que el filtro detecta hoy.
2) Una respuesta inválida con marcador no devuelve al modelo el dato repuesto, en ningún agente.
3) La vía de lotes solo lleva textos de ofertas: ni nombre, ni contacto, ni nada de la usuaria."""
import json

import pytest
from test_nfr04_prompts import NOMBRE, PROHIBIDO, SEMILLA, Registro, _entrada, _valor

from horma.agents.analizador_oferta.agent import AnalizadorOferta
from horma.agents.analizador_oferta.schemas import TextoOferta
from horma.agents.registry import AGENTES
from horma.llm import contexto, lotes
from horma.llm.proveedor import Respuesta
from horma.tools.datos_delicados import limpiar

DELICADO = ("Estado civil: soltera\nFecha de nacimiento: 14/03/1990\nTengo una discapacidad reconocida del 33 %\n"
            "Nacionalidad: ecuatoriana\nTengo dos hijos\nDNI 12345678Z\nSoy de religión católica\nAfiliada a un sindicato")
DATOS_DELICADOS = ("soltera", "14/03/1990", "discapacidad", "ecuatoriana", "dos hijos", "12345678Z", "católica", "sindicato")
CON_DELICADO = f"{SEMILLA}\n{DELICADO}\nCamarera en Bar Sol, 2020-2023"


def test_el_filtro_quita_hoy_cada_dato_del_texto_sembrado():
    limpio, quitadas = limpiar(CON_DELICADO)
    assert len(quitadas) == len(DELICADO.splitlines())
    assert "Camarera en Bar Sol" in limpio
    for dato in DATOS_DELICADOS:
        assert dato not in limpio


def _entrada_limpia(agente):
    """La entrada del agente con cada cadena pasada por el filtro, como la entregan los servicios."""
    esquema = agente.entrada.model_json_schema()
    bruto = json.loads(json.dumps(_valor(esquema, esquema.get("$defs", {}))).replace(json.dumps(SEMILLA)[1:-1], json.dumps(CON_DELICADO)[1:-1]))

    def limpiar_todo(v):
        if isinstance(v, str):
            return limpiar(v)[0]
        if isinstance(v, dict):
            return {k: limpiar_todo(x) for k, x in v.items()}
        if isinstance(v, list):
            return [limpiar_todo(x) for x in v]
        return v
    return agente.entrada.model_validate(limpiar_todo(bruto))


@pytest.mark.parametrize("nombre", sorted(AGENTES))
def test_lo_que_llega_a_cada_agente_ya_filtrado_sale_sin_lo_delicado_ni_el_contacto(nombre):
    agente = AGENTES[nombre]
    registro = Registro()
    with contexto.de_usuaria({"nombre": NOMBRE}):
        try:
            agente.run(_entrada_limpia(agente), proveedor=registro)
        except Exception:  # noqa: BLE001 - la respuesta vacía no valida: solo importa lo enviado
            pass
    assert registro.peticiones, f"{nombre} no llamó al proveedor"
    for peticion in registro.peticiones:
        for dato in (*PROHIBIDO, *DATOS_DELICADOS):
            assert dato not in peticion, f"{nombre} recibió «{dato}»"


class Invalida(Registro):
    """Responde con una lista que lleva marcadores: no valida contra ningún esquema de agente (todos son objetos),
    y al reponerlos el error de validación llevaría el nombre y el contacto reales."""

    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        self.peticiones.append(usuario)
        return Respuesta(texto=json.dumps(["[NOMBRE_1] [CORREO_1] [TELEFONO_1] [DIRECCION_1] [ENLACE_1]"]),
                         tokens_entrada=1, tokens_salida=1)


@pytest.mark.parametrize("nombre", sorted(AGENTES))
def test_la_respuesta_invalida_con_marcador_no_devuelve_el_dato_en_el_reintento(nombre):
    agente = AGENTES[nombre]
    registro = Invalida()
    with contexto.de_usuaria({"nombre": NOMBRE}):
        try:
            agente.run(_entrada(agente), proveedor=registro)
        except Exception as e:  # noqa: BLE001 - se espera SalidaInvalida
            for dato in PROHIBIDO:
                assert dato not in str(e), f"{nombre}: el error lleva «{dato}»"
    assert len(registro.peticiones) >= 2, f"{nombre} no reintentó"
    for peticion in registro.peticiones:
        for dato in PROHIBIDO:
            assert dato not in peticion, f"{nombre} recibió «{dato}» en el reintento"
    assert "Tu respuesta anterior no cumplía el esquema" in registro.peticiones[1]


def test_la_peticion_de_lotes_solo_lleva_el_texto_de_la_oferta():
    oferta = TextoOferta(texto="Camarera en Madrid. Escribir a rrhh@empresa-inventada.es", fuente="portal", url="https://portal.example/1")
    with contexto.de_usuaria({"nombre": NOMBRE}):
        p = lotes.peticion(AnalizadorOferta, oferta, "7")
    assert set(json.loads(p["usuario"])) == {"texto", "fuente", "url"}   # la entrada no tiene hueco para la usuaria
    assert set(TextoOferta.model_fields) == {"texto", "fuente", "url"}
    for dato in PROHIBIDO:
        assert dato not in json.dumps(p, ensure_ascii=False), dato


def test_las_peticiones_de_lotes_se_leen_del_catalogo_con_sesion_de_sistema_no_de_una_usuaria():
    import inspect

    from horma.web.queue import lotes as cola

    fuente = inspect.getsource(cola.peticiones)
    assert "sesion_sistema" in fuente and "sesion_de" not in fuente and "usuaria" not in fuente
