"""Requisitos eliminatorios de una oferta (RF-13.21 a RF-13.23; S11). Código puro, sin modelo.
Un requisito es eliminatorio si no consta en el perfil y es un idioma con nivel, una titulación o un permiso
de trabajo o de residencia, o si la oferta lo llama «imprescindible», «obligatorio» o «indispensable».
El permiso nunca se deduce: sale siempre como «Horma no lo sabe»; la discapacidad exigida, igual, y sin mirar
el perfil (D-408). Los eliminatorios avisan y no frenan."""

import re
import unicodedata

from horma.tools.medir_ats import ACREDITACIONES

NIVELES = ("a1", "a2", "b1", "b2", "c1", "c2")
_MARCA = re.compile(r"\b(imprescindible|obligatori[oa]|indispensable)s?\b")
_PERMISO = re.compile(r"\b(permiso|autorizacion) de (trabajo|residencia)\b|\bresidencia legal\b"
                      r"|\bautorizacion para trabajar\b")
# La discapacidad se exige con el certificado, el grado con porcentaje o la propia palabra marcada o sola;
# nombrarla («experiencia con personas con discapacidad») no es exigirla (D-408).
_DISCAPACIDAD = re.compile(
    r"\b(certificado|grado|reconocimiento)( oficial)? de (la )?(discapacidad|minusvalia)\b"
    r"|\b(discapacidad|minusvalia)\b[^.;%]{0,40}?\b\d{2} ?%"
    r"|\b(imprescindible|obligatori[oa]|indispensable|requisito):? (tener |contar con |poseer |acreditar )?"
    r"(una )?(discapacidad|minusvalia)\b"
    r"|^(discapacidad|minusvalia)( reconocida)?( (imprescindible|obligatoria|indispensable))?\W*$")
# Trabajar tramitando certificados de otros tampoco es exigirlo.
_TRAMITE = re.compile(r"\b(tramit\w+|gestion\w*|valoracion)( (de|del|el|la|los|las))* "
                      r"(certificados?|grados?|reconocimientos?)\b")
_VALORABLE = re.compile(r"\b(valorar\w*|valorable|valorad[oa]|deseable|preferible|preferentemente|plus)\b")
_TITULACION = re.compile(r"\b(grado|licenciatura|licenciado|licenciada|diplomatura|master|doctorado|"
                         r"titulacion|titulo|ciclo formativo|formacion profesional|bachillerato|"
                         r"ingenieria|ingeniero|ingeniera)\b")
_IDIOMAS = ("ingles", "frances", "aleman", "italiano", "portugues", "catalan", "euskera", "gallego",
            "valenciano", "arabe", "chino", "ruso", "rumano")
_NIVEL_PALABRA = re.compile(r"\b(" + "|".join(NIVELES) + r")\b")
# Palabras que no dicen qué se pide (no cuentan para saber si «consta»).
_VACIAS = frozenset(
    "de del la las el los un una y o en con para por que se es al a su sus como mas muy ser tener "
    "imprescindible obligatorio obligatoria indispensable imprescindibles obligatorios se valorara "
    "valorable experiencia minima titulacion titulo grado superior medio nivel conocimientos"
    .split())


def plano(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto)
    return "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()


def _palabras(texto: str) -> list[str]:
    return re.findall(r"[^\W_]+", plano(texto))


def _valores(x) -> list[str]:
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [t for v in x.values() for t in _valores(v)]
    if isinstance(x, (list, tuple)):
        return [t for v in x for t in _valores(v)]
    return []


def texto_del_perfil(perfil: dict | None, cv_maestro: str = "") -> str:
    """Todo lo que ella ha dicho de sí: los valores del perfil y su CV maestro (sin los nombres de campo)."""
    return plano(" \n ".join([*_valores(perfil or {}), cv_maestro or ""]))


def pide_espanol(requisito: str) -> bool:
    """Pide español o castellano y ningún otro idioma («Español nativo», no «Español e inglés»)."""
    p = plano(requisito)
    return bool(re.search(r"\b(espanol|castellano|spanish)\b", p)) and not any(
        re.search(rf"\b{i}\b", p) for i in _IDIOMAS)


def _idioma_y_nivel(requisito: str) -> tuple[str, str | None] | None:
    p = plano(requisito)
    for idioma in _IDIOMAS:
        if re.search(rf"\b{idioma}\b", p):
            n = _NIVEL_PALABRA.search(p)
            return idioma, (n.group(1) if n else None)
    return None


def _nivel_del_perfil(perfil: dict | None, idioma: str) -> tuple[bool, str | None]:
    """(el idioma consta, su nivel si lo dice como A1 a C2)."""
    for x in (perfil or {}).get("idiomas") or []:
        if plano(str(x.get("idioma", ""))) == idioma:
            n = _NIVEL_PALABRA.search(plano(str(x.get("nivel") or "")))
            return True, (n.group(1) if n else None)
    return False, None


def _niveles_de(idioma: str, texto: str) -> list[str]:
    """Los niveles que el texto da a ese idioma («Inglés B1», «inglés, nivel B2», «B2 de inglés»)."""
    otros = "|".join(i for i in _IDIOMAS if i != idioma)
    detras = rf"\b{idioma}\b(?:(?!\b(?:{otros})\b)[^.;]){{0,25}}?\b([abc][12])\b"
    delante = rf"\b([abc][12])\b\s+(?:de\s+|en\s+)?{idioma}\b"
    return re.findall(detras, texto) + re.findall(delante, texto)


def consta(requisito: str, texto_perfil: str) -> bool:
    significativas = [w for w in _palabras(requisito)
                      if w not in _VACIAS and (len(w) > 2 or w in NIVELES)]
    lengua = _idioma_y_nivel(requisito)
    if lengua and lengua[1]:   # D-331, F7: el nivel es el de ese idioma y vale uno igual o más alto
        idioma, nivel = lengua
        if not any(NIVELES.index(n) >= NIVELES.index(nivel)
                   for n in _niveles_de(idioma, plano(texto_perfil))):
            return False
        significativas = [w for w in significativas if w not in NIVELES]
    if not significativas:
        return True   # no dice qué se pide: no se puede afirmar que falte
    pal = set(_palabras(texto_perfil))
    return all(w in pal or (w in ACREDITACIONES and pal & ACREDITACIONES) for w in significativas)


def _eliminatorio(tipo: str, requisito: str, mensaje: str) -> dict:
    return {"tipo": tipo, "requisito": requisito, "mensaje": mensaje}


def eliminatorios(oferta, perfil: dict | None, cv_maestro: str = "") -> list[dict]:
    """Lista de `{tipo, requisito, mensaje}`; `tipo` es «falta» (no consta) o «confirmar»."""
    requisitos = [*getattr(oferta, "requisitos", []), *getattr(oferta, "idiomas", [])]
    texto = texto_del_perfil(perfil, cv_maestro)
    vistos: set[str] = set()
    salida: list[dict] = []
    for r in requisitos:
        r = str(r).strip()
        clave = plano(r)
        if not r or clave in vistos:
            continue
        vistos.add(clave)
        p = plano(r)
        discapacidad = [c for c in re.split(r"[.;]\s", p) if _DISCAPACIDAD.search(_TRAMITE.sub("", c))]
        if discapacidad:
            if any(_MARCA.search(c) or not _VALORABLE.search(c) for c in discapacidad):
                salida.append(_eliminatorio(
                    "confirmar", r,
                    "La oferta pide certificado de discapacidad. Horma no lo sabe: confírmalo tú."))
            if not _PERMISO.search(p):
                continue
        if _PERMISO.search(p):
            salida.append(_eliminatorio(
                "confirmar", r, f"La oferta pide {r[0].lower() + r[1:]}. Horma no lo sabe: confírmalo tú."))
            continue
        lengua = _idioma_y_nivel(r)
        if lengua and lengua[1]:
            idioma, nivel = lengua
            figura, tiene = _nivel_del_perfil(perfil, idioma)
            falta = (not figura) or (tiene is not None and NIVELES.index(tiene) < NIVELES.index(nivel))
            if falta:
                salida.append(_eliminatorio("falta", r, _suele(r)))
            continue
        if (_TITULACION.search(p) or _MARCA.search(p)) and not consta(r, texto):
            salida.append(_eliminatorio("falta", r, _suele(r)))
    return salida


def _suele(requisito: str) -> str:
    return (f"Suele ser eliminatorio: la oferta pide {requisito[0].lower() + requisito[1:]} "
            "y no consta en tu perfil.")


def sin_eliminatorios(huecos: list[dict], elim: list[dict]) -> list[dict]:
    """«No consta en tu CV» no repite lo que ya sale arriba como eliminatorio (RF-13.22)."""
    ya = {plano(e["requisito"]).strip(" .") for e in elim}
    return [h for h in huecos
            if not any(k and (k in plano(h["requisito"]) or plano(h["requisito"]).strip(" .") in k)
                       for k in ya)]
