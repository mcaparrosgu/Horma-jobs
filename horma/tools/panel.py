"""Lo que el panel de tres lectores manda a la vuelta única (RF-13.16). Código puro.

Solo vuelve al redactor lo que las fuentes respaldan: un criterio que el `lector-ia` no ve en el CV pero
que el perfil sí tiene, y una pregunta de la persona de selección en «no». Un criterio que las fuentes no
respaldan es un hueco y NUNCA se pide añadirlo.
"""

from horma.agents.juez_candidatura.schemas import TEXTO_PREGUNTA
from horma.tools.eliminatorios import consta, texto_del_perfil


def criterios_con_respaldo(lectura: list[dict], fuentes: list[str]) -> list[dict]:
    """Los criterios que el CV no muestra y las fuentes sí respaldan."""
    texto = texto_del_perfil(None, " ".join(f for f in fuentes if f))
    return [c for c in lectura if not c["muestra"] and consta(c["criterio"], texto)]


def pistas(lectura: list[dict], preguntas: list[dict], fuentes: list[str]) -> dict[str, list[str]]:
    cv = [f"El lector automático no encuentra prueba de «{c['criterio']}» en el CV, y tu perfil lo respalda: "
          "escríbelo con las mismas palabras de tu perfil." for c in criterios_con_respaldo(lectura, fuentes)]
    de = {"cv": [], "carta": []}
    for p in preguntas:
        if p["respuesta"] == "no":
            doc = "cv" if p["id"] in ("E1", "E2", "E3", "E4", "E5") else "carta"
            motivo = f" {p['motivo']}" if p.get("motivo") else ""
            de[doc].append(f"La persona que selecciona responde «no» a «{TEXTO_PREGUNTA[p['id']]}».{motivo} "
                           "Arréglalo solo con lo que dicen tus fuentes; si no hay de dónde sacarlo, déjalo.")
    return {"cv": [*cv, *de["cv"]], "carta": de["carta"]}
