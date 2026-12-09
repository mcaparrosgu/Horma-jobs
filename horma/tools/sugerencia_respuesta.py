"""Respuesta sugerida (spec 016, RF-16.38; D-289 a D-293): qué se le da al agente y qué comprueba el código.
Nada de esto se guarda. Si la sugerencia no pasa la comprobación, se cambia por una orientación general
escrita aquí, con huecos y sin otra llamada."""
import re

from horma.tools.datos_delicados import filtrar, tiene_dato_delicado
from horma.tools.preguntas_entrevista import _ART9, _plano

MAX_CARACTERES = 12_000
MAX_PALABRAS = 120
_HUECO = re.compile(r"\[[^\]]*\]")
_PALABRA = re.compile(r"\w+(?:[.,]\d+)?")   # palabra o cifra entera
_ATRIBUCION = re.compile(r"\b(eres|tienes (?:un|una) (?:gran|buen|buena))\b", re.I)

GENERAL = ("Podrías contar primero la situación: [qué pasaba y cuándo]. Después, qué hiciste tú en concreto: "
           "[tu parte, paso a paso]. Y por último, qué resultó de ello: "
           "[el resultado, aunque no tenga cifra]. "
           "Si algo no lo recuerdas con exactitud, mejor dilo con tus palabras que inventarlo.")


def para_el_agente(respuestas: list[dict]) -> list[dict]:
    """Las respuestas guardadas que pueden verse: con texto, sin «Prefiero no contarlo» ni las del formulario;
    las más recientes primero y hasta 12.000 caracteres. `respuestas`: de la más antigua a la más reciente.
    Se pasan otra vez por el filtro de datos delicados (RF-15.5, D-290)."""
    salida: list[dict] = []
    total = 0
    for r in reversed(respuestas):
        if r.get("prefiere_no") or r.get("origen") == "formulario" or not (r.get("respuesta") or "").strip():
            continue
        respuesta = filtrar(r["respuesta"])[0].strip()
        if not respuesta:
            continue
        total += len(respuesta) + len(r["pregunta"])
        if total > MAX_CARACTERES:
            break
        salida.append({"pregunta": r["pregunta"], "respuesta": respuesta})
    return salida


def _datos_sueltos(texto: str) -> list[str]:
    """Cifras, años y nombres propios de un texto, sin lo que va entre corchetes (los huecos)."""
    limpio = _HUECO.sub(" ", texto)
    datos = re.findall(r"\d+(?:[.,]\d+)?", limpio)
    for frase in re.split(r"[.!?¿¡]\s*", limpio):
        for palabra in frase.split()[1:]:
            p = palabra.strip("«»\"'“”,;()")
            if p[:1].isupper():
                datos.append(p)
    return datos


def condicional(texto: str) -> bool:
    return texto.startswith("Podrías")


def larga(texto: str) -> bool:
    return len(texto.split()) > MAX_PALABRAS


def delicada(texto: str) -> bool:
    """Un dato delicado o un rasgo atribuido a ella."""
    return bool(tiene_dato_delicado(texto) or _ART9.search(_plano(texto)) or _ATRIBUCION.search(texto))


def con_hueco(texto: str) -> bool:
    return bool(_HUECO.search(texto))


def inventa(texto: str, citas: list[str], pregunta: str, cv: str, respuestas: list[dict]) -> bool:
    """Una cita que no está en las fuentes, o una cifra o un nombre que no están en sus citas ni en la
    pregunta."""
    fuentes = _plano("\n".join([cv, *(r["respuesta"] for r in respuestas)]))
    citas = [c for c in citas if c.strip()]
    if any(_plano(c) not in fuentes for c in citas):
        return True
    permitido = _plano(" ".join([*citas, pregunta]))
    # «20» no vale porque ponga «2020»; «CV» no es un dato suyo
    sueltos = set(_PALABRA.findall(permitido)) | {"cv"}
    return any(t not in sueltos for d in _datos_sueltos(texto) for t in _PALABRA.findall(_plano(d)))


def _falla(texto: str, citas: list[str], pregunta: str, cv: str, respuestas: list[dict]) -> bool:
    return (not condicional(texto) or larga(texto) or delicada(texto)
            or inventa(texto, citas, pregunta, cv, respuestas))


def comprobar(sugerencia: str, citas: list[str], pregunta: str, cv: str,
              respuestas: list[dict]) -> tuple[str, bool]:
    """(texto que se enseña, ¿es la general de código?)."""
    texto = " ".join(sugerencia.split())
    if _falla(texto, citas, pregunta, cv, respuestas):
        return GENERAL, True
    return texto, False
