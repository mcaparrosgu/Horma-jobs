"""«Cómo lo leerán» (RF-13.18, RF-13.19): las tres líneas de la candidatura, sin modelo. Código puro.

- Programas de selección: lo que dice el lector del PDF (`leer_pdf`), recalculado sobre el texto final.
- IA de selección: lo que leyó el `lector-ia` al preparar; si ella edita, «Leído antes de tus cambios».
- Persona de selección: las mejoras del juez (preguntas en «no») o «Nada que mejorar»; igual si edita.
Sin las palabras de RF-6.8 (nada de «ATS», «match» ni «trazabilidad»)."""

from horma.agents.juez_candidatura.schemas import MEJORA_PREGUNTA
from horma.tools.eliminatorios import consta, texto_del_perfil
from horma.tools.lector_ia import resumen
from horma.tools.sin_jerga import hay_jerga

LEIDO_ANTES = "Leído antes de tus cambios"
LEEN_BIEN = "Leen bien tu CV"
NADA_QUE_MEJORAR = "Nada que mejorar"

_COMO_ARREGLARLO = {
    "texto": "Revisa que el texto del CV esté entero y sin caracteres raros.",
    "orden": "Deja cada puesto seguido: cargo, empresa, fechas y lo que hiciste.",
    "contacto": "Revisa tu nombre y tu contacto en Perfil.",
    "oculto": "Es un fallo de Horma, no tuyo: ya hemos avisado.",
    "metadatos": "Es un fallo de Horma, no tuyo: ya hemos avisado.",
    "fuentes": "Es un fallo de Horma, no tuyo: ya hemos avisado.",
    "peso": "Es un fallo de Horma, no tuyo: ya hemos avisado.",
}


def linea_programas(fallos: list[tuple[str, str, str]] | None, editada: bool = False) -> dict:
    """`fallos`: (documento, clave, mensaje) del lector de PDF; None si no se pudo comprobar. El aviso del
    teléfono no es un fallo de lectura: va aparte, en `notas`, y no cambia el estado."""
    if fallos is None:
        return {"estado": "sin_comprobar", "texto": "No se ha podido comprobar el PDF ahora.", "fallos": [],
                "notas": [], "con_cambios": False}
    notas = [m for _, clave, m in fallos if clave == "sin_telefono"]
    graves = [(d, c, m) for d, c, m in fallos if c != "sin_telefono"]
    piezas = []
    for documento, clave, mensaje in graves:
        arreglo = _COMO_ARREGLARLO.get(clave)
        piezas.append({"documento": documento, "clave": clave,
                       "texto": f"{mensaje} {arreglo}" if arreglo else mensaje})
    texto = "Hay algo que se lee mal" if piezas else LEEN_BIEN
    return {"estado": "falla" if piezas else "bien", "texto": texto, "fallos": piezas, "notas": notas,
            "con_cambios": editada}


def linea_ia(lectura: list[dict], fuentes: list[str], editada: bool) -> dict | None:
    """Sin lectura (candidaturas anteriores) no hay línea."""
    if not lectura:
        return None
    perfil = texto_del_perfil(None, " ".join(f for f in fuentes if f))
    faltan = [{"criterio": c["criterio"], "en_perfil": consta(c["criterio"], perfil)}
              for c in lectura if not c["muestra"]]
    return {"texto": resumen(lectura), "faltan": faltan, "leido_antes": editada}


def _mejora(pregunta: dict) -> str:
    """El motivo del juez; vacío o con jerga, la frase en llano de su pregunta (RF-13.19b)."""
    motivo = (pregunta.get("motivo") or "").strip()
    return MEJORA_PREGUNTA.get(pregunta["id"], "") if not motivo or hay_jerga(motivo) else motivo


def linea_persona(preguntas: list[dict], editada: bool) -> dict | None:
    """`preguntas`: las del juez (id, respuesta, motivo). Sin ninguna, el juez no llegó a leer: sin línea."""
    if not preguntas:
        return None
    mejoras = [_mejora(p)
               for p in preguntas if p["respuesta"] == "no"]
    return {"texto": "Sugiere mejoras" if mejoras else NADA_QUE_MEJORAR, "mejoras": [m for m in mejoras if m],
            "leido_antes": editada}
