# ruff: noqa: E501 - nombres de test largos
"""Spec 015 · T07 (RT-21, RF-15.7, NFR-04): ningún agente recibe el nombre ni el contacto de la usuaria.
Recorre todos los agentes del registro con una usuaria sembrada y guarda cada petición que llega al proveedor."""
import json

import pytest

from horma.agents.registry import AGENTES
from horma.llm import contexto

NOMBRE = "Lucía Fernández Gómez"
CORREO = "lucia.fernandez@correo-inventado.es"
TELEFONO = "+34 612 34 56 78"
DIRECCION = "C/ Mayor 12, 3.º B"
ENLACE = "https://lucia-fernandez.example/cv"
SEMILLA = f"{NOMBRE}, {CORREO}, {TELEFONO}, {DIRECCION}, {ENLACE}"
PROHIBIDO = ("Lucía", "LUCIA", "Fernández", "Gómez", "lucia.fernandez", "correo-inventado", "612 34 56 78",
             "Mayor 12", "lucia-fernandez")


class Registro:
    """Proveedor que guarda cada petición y responde algo que no valida: basta con ver lo que recibe."""

    def __init__(self):
        self.peticiones: list[str] = []

    def generar(self, *, modelo, sistema, usuario, esquema, timeout):
        from horma.llm.proveedor import Respuesta

        self.peticiones.append(usuario)
        return Respuesta(texto="{}", tokens_entrada=1, tokens_salida=1)


def _valor(esquema: dict, defs: dict):
    if "$ref" in esquema:
        return _valor(defs[esquema["$ref"].rsplit("/", 1)[1]], defs)
    if "enum" in esquema:
        return esquema["enum"][0]
    if "const" in esquema:
        return esquema["const"]
    for clave in ("anyOf", "oneOf"):
        if clave in esquema:
            return _valor(next(x for x in esquema[clave] if x.get("type") != "null"), defs)
    if "allOf" in esquema:
        return _valor(esquema["allOf"][0], defs)
    tipo = esquema.get("type")
    if tipo == "string":
        return ENLACE if esquema.get("format") in ("uri", "uri-reference", "url") else SEMILLA
    if tipo == "integer":
        return max(int(esquema.get("minimum", 1)), 1)
    if tipo == "number":
        return max(float(esquema.get("minimum", 1)), 1.0)
    if tipo == "boolean":
        return False
    if tipo == "array":
        return [_valor(esquema.get("items", {}), defs)] * max(1, esquema.get("minItems", 1))
    if tipo == "object" or "properties" in esquema:
        if "properties" not in esquema:
            return {"clave": _valor(esquema.get("additionalProperties") or {"type": "string"}, defs)}
        return {k: _valor(v, defs) for k, v in esquema["properties"].items()}
    return SEMILLA


def _entrada(agente):
    esquema = agente.entrada.model_json_schema()
    return agente.entrada.model_validate(_valor(esquema, esquema.get("$defs", {})))


@pytest.mark.parametrize("nombre", sorted(AGENTES))
def test_ningun_agente_recibe_el_nombre_ni_el_contacto(nombre):
    agente = AGENTES[nombre]
    registro = Registro()
    with contexto.de_usuaria({"nombre": NOMBRE}):
        try:
            agente.run(_entrada(agente), proveedor=registro)
        except Exception:  # noqa: BLE001 - la respuesta vacía no valida: solo importa lo enviado
            pass
    assert registro.peticiones, f"{nombre} no llamó al proveedor"
    for peticion in registro.peticiones:
        for dato in PROHIBIDO:
            assert dato not in peticion, f"{nombre} recibió «{dato}»"
        assert "[NOMBRE_1]" in peticion or "[CORREO_1]" in peticion   # y ve los marcadores en su lugar
        json.loads(peticion.split("\n\n", 1)[0])   # sigue siendo JSON válido (sin el aviso del reintento)


# --- De punta a punta: la subida y el worker (base real) ---
CV_SEMBRADO = (f"{NOMBRE}\n{CORREO} · {TELEFONO}\nVivo en {DIRECCION}\nEstado civil: soltera\n"
               "Fecha de nacimiento: 14/03/1990\nTengo una discapacidad reconocida del 33 %\n"
               "Camarera en Bar Sol, 2020-2023\nInglés B2\n")


@pytest.mark.bd
@pytest.mark.usefixtures("nombre_exigido", "juez_automatico")
def test_del_cv_subido_al_proveedor_no_llega_ni_el_contacto_ni_lo_delicado(motor_app, bd_limpia, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from test_f2_t15_t19_api import IdentidadFalsa

    from horma import config
    from horma.web.main import crear_app
    from horma.web.queue import worker

    monkeypatch.setenv("RUTA_ARCHIVOS", str(tmp_path / "archivos"))
    config.ajustes.cache_clear()
    with TestClient(crear_app(engine=motor_app, identidad=IdentidadFalsa()), follow_redirects=False) as c:
        c.get("/auth/google/callback?code=google-A")
        h = {"X-CSRF-Token": c.get("/api/yo").json()["csrf"]}
        r = c.post("/api/cv", headers=h, files={"archivo": ("cv.md", CV_SEMBRADO.encode())},
                   data={"clase": "fuente", "tu_nombre": NOMBRE})
        assert r.status_code == 201, r.text
        registro = Registro()
        worker.procesar_una(motor_app, registro)
    config.ajustes.cache_clear()
    assert registro.peticiones, "el worker no llamó al modelo"
    for peticion in registro.peticiones:
        for dato in (*PROHIBIDO, "soltera", "14/03/1990", "discapacidad"):
            assert dato not in peticion, dato
