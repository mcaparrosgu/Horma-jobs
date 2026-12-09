"""Lo que se le da al agente `rellenador-formulario` y lo que se acepta de él (spec 011, RF-11.7). Código
puro: sin cita literal en una fuente que haya visto, no hay origen y la propuesta no se usa."""
import re

from horma.tools.datos_delicados import filtrar, tiene_dato_delicado
from horma.tools.preguntas_entrevista import _plano

MAX_CARACTERES = 12_000
_NUMERO = re.compile(r"\d+")
_ANIO = re.compile(r"\b(?:19|20)\d\d\b")


def guardadas_visibles(respuestas: list[dict], reutilizar: list[str]) -> list[dict]:
    """Solo con «Pregunta parecida» marcada; las más recientes primero, sin «Prefiero no contarlo» y sin
    líneas con datos delicados (RF-15.5). `respuestas`: de la más antigua a la más reciente."""
    if "parecida" not in reutilizar:
        return []
    salida: list[dict] = []
    total = 0
    for r in reversed(respuestas):
        texto = "" if r.get("prefiere_no") else filtrar(r.get("respuesta") or "")[0].strip()
        if not texto:
            continue
        total += len(texto) + len(r["pregunta"])
        if total > MAX_CARACTERES:
            break
        salida.append({"pregunta": r["pregunta"], "respuesta": texto})
    return salida


def _numeros_sin_respaldo(valor: str, cita: str) -> bool:
    """Una cifra vale si está en la cita o son los años entre dos de los suyos."""
    citados = set(_NUMERO.findall(cita))
    anios = [int(a) for a in _ANIO.findall(cita)]
    citados |= {str(abs(a - b)) for a in anios for b in anios}
    return any(n not in citados for n in _NUMERO.findall(valor))


def verificadas(propuestas: list[dict], cv: str, guardadas: list[dict]) -> dict[str, tuple[str, str]]:
    """campo → (valor, origen), solo lo que se puede comprobar."""
    fuentes = {"perfil": [_plano(cv)], "guardada": [_plano(g["respuesta"]) for g in guardadas]}
    salida: dict[str, tuple[str, str]] = {}
    for p in propuestas:
        valor, cita = (p.get("valor") or "").strip(), _plano(p.get("cita") or "")
        origen = p.get("fuente")
        if not valor or len(cita) < 3 or origen not in fuentes:
            continue
        if not any(cita in f for f in fuentes[origen]):
            continue
        if _numeros_sin_respaldo(valor, cita) or tiene_dato_delicado(valor):
            continue
        salida[p["campo"]] = (valor, origen)
    return salida
