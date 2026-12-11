"""Qué se retoca y qué se rehace en la vuelta única, y el empalme (017, RF-17.30 y 17.32). Código puro.

Un trozo es siempre un pedazo literal del documento: así se sustituye sin tocar nada más."""
import re

from horma.agents.juez_candidatura.schemas import TEXTO_PREGUNTA
from horma.tools.comprobaciones import COMPROBACIONES
from horma.tools.eliminatorios import consta, texto_del_perfil
from horma.tools.muletillas_ia import muletillas_ia
from horma.tools.panel import criterios_con_respaldo, e2_con_cifra
from horma.tools.rasgos_personales import rasgos_personales
from horma.tools.rubrica_carta import (
    FRASE_MEDIA_MAX,
    PALABRAS_MAX,
    partes_de_la_carta,
)
from horma.tools.rubrica_cv import _plano, palabras

TROZOS_MAX = 6   # más trozos en un documento: sale mejor rehacerlo (RF-17.30)

_FIN_DE_FRASE = re.compile(r"(?<=[.!?])\s+")
_VINETA = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+")
_TU = re.compile(r"\b(tu|tus|te|ti|contigo|vuestra|vuestro|vuestras|vuestros|vosotros|vosotras)\b")
_USTED = re.compile(r"\b(usted|ustedes|su equipo|sus instalaciones|su disposicion|le)\b")


def _oraciones(texto: str) -> list[str]:
    return [f.strip() for f in _FIN_DE_FRASE.split(texto) if f.strip()]


def _lineas(documento: str) -> list[str]:
    """Las líneas con texto (sin títulos), sin la marca de viñeta."""
    return [_VINETA.sub("", x).strip() for x in documento.splitlines()
            if x.strip() and not x.lstrip().startswith("#")]


def unidades(documento: str, nombre: str) -> list[str]:
    """Frases de la carta, o líneas del CV: para saber qué hay antes y después de un trozo."""
    if nombre == "cv":
        return _lineas(documento)
    return [f for linea in _lineas(documento) for f in _oraciones(linea)]


def _secciones(cv: str) -> list[tuple[str, str]]:
    """(título sin tildes, texto literal) de cada sección; lo de antes del primer título, con título «»."""
    marcas = list(re.finditer(r"^[ \t]*##+[ \t]+(.*)$", cv, re.M))
    salida = [("", cv[: marcas[0].start()] if marcas else cv)]
    for i, m in enumerate(marcas):
        fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(cv)
        salida.append((_plano(m.group(1)).strip(), cv[m.end():fin]))
    return [(titulo, texto.strip("\r\n")) for titulo, texto in salida]


def resumen_del_cv(cv: str) -> str | None:
    for titulo, texto in _secciones(cv):
        if titulo in ("resumen", "perfil", "perfil profesional", "sobre mi") and texto.strip():
            return texto.strip()
    return None


def titular_del_cv(cv: str) -> str | None:
    previo = _secciones(cv)[0][1].strip()
    marcas = re.search(r"^[ \t]*##", cv, re.M)
    return previo.splitlines()[0].strip() if previo and marcas else None


def puestos_del_cv(cv: str) -> list[str]:
    """El texto literal de cada puesto de Experiencia: su cabecera y sus líneas."""
    puestos: list[str] = []
    for titulo, texto in _secciones(cv):
        if not titulo.startswith("experiencia"):
            continue
        actual: list[str] = []
        for linea in texto.splitlines(keepends=True):
            cabecera = not _VINETA.match(linea) and (" · " in linea or linea.lstrip().startswith("**"))
            if cabecera and actual:
                puestos.append("".join(actual).strip())
                actual = []
            if cabecera or actual:
                actual.append(linea)
        if actual:
            puestos.append("".join(actual).strip())
    return puestos


def _frase_en(documento: str, nombre: str, trozo: str, cumple) -> str:
    """Dentro de una línea de varias frases, la que de verdad falla."""
    oraciones = _oraciones(trozo)
    if nombre == "carta" and len(oraciones) > 1:
        return next((f for f in oraciones if cumple(f)), trozo)
    return trozo


def _otro_tratamiento(frases: list[str], tratamiento: str | None) -> list[str]:
    patron = _TU if tratamiento == "usted" else _USTED
    return [f for f in frases if patron.search(_plano(f))]


def _fijos(fallo: dict, cv: str, carta: str, tratamiento: str | None) -> list[str]:
    """Los trozos de un fallo que no trae el suyo: los fija la tabla (RF-17.35). Vacío = no hay."""
    clave = fallo["clave"]
    fila = COMPROBACIONES[clave]
    _, parrafos, _ = partes_de_la_carta(carta)
    frases = [f for p in parrafos for f in _oraciones(p)]
    if clave == "cv_resumen_largo":
        return [r] if (r := resumen_del_cv(cv)) else []
    if clave in ("cv_puesto_lineas", "cv_verbo_repetido"):
        return [p for p in puestos_del_cv(cv) if fallo["trozo"] and p.startswith(fallo["trozo"])]
    if clave == "carta_longitud":
        if not parrafos:
            return []
        largo = sum(len(palabras(p)) for p in parrafos) > PALABRAS_MAX
        return [(max if largo else min)(parrafos, key=lambda p: len(palabras(p)))]
    if clave == "carta_frases_largas":
        largas = [f for f in frases if len(palabras(f)) >= FRASE_MEDIA_MAX]
        return largas or ([max(frases, key=lambda f: len(palabras(f)))] if frases else [])
    if clave == "carta_no_nombra":
        return parrafos[:1]
    if clave == "carta_inicios_iguales":
        return [_oraciones(p)[0] for p in parrafos[1:]]
    if clave in ("carta_tratamientos", "E10"):
        return _otro_tratamiento(frases, tratamiento)
    donde = fila.trozo_fijo
    if donde == "resumen":
        salida = [r] if (r := resumen_del_cv(cv)) else []
        if clave == "E5" and (t := titular_del_cv(cv)):
            salida.append(t)
        return salida
    if donde == "puestos":
        return puestos_del_cv(cv)[:2]
    if donde == "primera_frase":
        return frases[:1]
    if donde == "parrafo_1":
        return parrafos[:1]
    if donde == "parrafo_2":
        return parrafos[1:2]
    if donde == "penultimo_parrafo":
        return parrafos[-2:-1]
    return []


def _localizar(fallo: dict, cv: str, carta: str, tratamiento: str | None) -> list[str]:
    nombre = fallo["documento"]
    documento = cv if nombre == "cv" else carta
    trozo = (fallo.get("trozo") or "").strip()
    clave = fallo["clave"]
    if clave in ("cv_puesto_lineas", "cv_verbo_repetido") or not trozo:
        return [t for t in _fijos(fallo, cv, carta, tratamiento) if t and t in documento]
    if clave == "muletilla":
        trozo = _frase_en(documento, nombre, _VINETA.sub("", trozo), muletillas_ia)
    elif clave == "rasgo_personal":
        trozo = _frase_en(documento, nombre, _VINETA.sub("", trozo), rasgos_personales)
    if trozo in documento:
        return [trozo]
    sin_vineta = _VINETA.sub("", trozo).strip()
    return [sin_vineta] if sin_vineta and sin_vineta in documento else []


def fallos_del_juicio(problemas: list[dict], preguntas: list[dict], lectura: list[dict],
                      fuentes: list[str], cv: str, cv_traza: list, cv_maestro: str,
                      sin_carta: bool) -> list[dict]:
    """Los fallos del juez y del panel, con la forma de los de código (RF-17.29 y 17.35)."""
    fallos = [{"clave": f"juez_{p['tipo']}", "documento": p["documento"], "trozo": p.get("frase") or None,
               "motivo": p.get("motivo") or ""} for p in problemas]
    for p in preguntas:
        if p["respuesta"] != "no":
            continue
        documento = COMPROBACIONES[p["id"]].documento
        if (documento == "carta" and sin_carta) or (p["id"] == "E2" and not e2_con_cifra(cv, cv_maestro)):
            continue   # E2 sin cifra: se queda en «Cómo lo leerán» (RF-17.34)
        motivo = f"{TEXTO_PREGUNTA[p['id']]} {p.get('motivo') or ''}".strip()
        fallos.append({"clave": p["id"], "documento": documento, "trozo": p.get("frase") or None,
                       "motivo": motivo})
    for c in criterios_con_respaldo(lectura, fuentes):
        lineas = [x for f in fuentes for x in _lineas(f)
                  if consta(c["criterio"], texto_del_perfil(None, x))]
        frase = next((t["frase"] for t in cv_traza
                      if any(cita in x or x in cita for x in lineas
                             for cita in [t["fragmento"], *t.get("fragmentos", [])])), None)
        fallos.append({"clave": "lector_criterio", "documento": "cv", "trozo": frase,
                       "motivo": f"No se ve «{c['criterio']}» y las fuentes lo respaldan: escríbelo con sus "
                                 "palabras.", "respaldo": lineas[:3]})
    return fallos


def _respaldo(texto: str, fuentes: list[str], cuantas: int = 3) -> list[str]:
    """Las líneas de las fuentes que más palabras comparten con el trozo."""
    mias = {p for p in palabras(texto) if len(p) > 3}
    lineas = list(dict.fromkeys(x for f in fuentes for x in _lineas(f)))
    puntos = [(len(mias & set(palabras(x))), x) for x in lineas]
    return [x for n, x in sorted(puntos, key=lambda p: -p[0]) if n >= 2][:cuantas]


def _sin_solapes(trozos: list[dict]) -> list[dict]:
    """Si un trozo está dentro de otro del mismo documento, van juntos en el grande, con todas sus reglas."""
    salida: list[dict] = []
    for t in sorted(trozos, key=lambda t: -len(t["texto"])):
        grande = next((x for x in salida
                       if x["documento"] == t["documento"] and t["texto"] in x["texto"]), None)
        if grande is None:
            salida.append(t)
            continue
        for k in ("reglas", "claves", "respaldo"):
            grande[k] = list(dict.fromkeys([*grande[k], *t[k]]))
    return salida


def decidir_vuelta(fallos: list[dict], *, cv: str, carta: str, cv_traza: list, carta_traza: list,
                   fuentes: list[str], fuentes_carta: list[str], tratamiento: str | None,
                   cv_maestro: str = "") -> dict:
    """{"cv": None | "retoque" | "rehacer", "carta": …, "saludo": bool, "trozos": [...]}. Una sola vuelta:
    rehacer solo si una comprobación lo pide, hay más de `TROZOS_MAX` trozos o uno no se localiza; si se
    rehace el CV, la carta también."""
    modo: dict[str, str | None] = {"cv": None, "carta": None}
    trozos: dict[tuple[str, str], dict] = {}
    saludo = False
    for f in fallos:
        fila, nombre = COMPROBACIONES[f["clave"]], f["documento"]
        if fila.remedio == "codigo":
            saludo = True
            continue
        if fila.remedio == "aviso":
            continue
        localizados = [] if fila.remedio == "rehacer" else _localizar(f, cv, carta, tratamiento)
        if not localizados:
            modo[nombre] = "rehacer"
            continue
        modo[nombre] = modo[nombre] or "retoque"
        for texto in localizados:
            t = trozos.setdefault((nombre, texto), {
                "documento": nombre, "texto": texto, "claves": [], "reglas": [], "respaldo": []})
            regla = " ".join(x for x in (f["motivo"], fila.instruccion) if x)
            t["claves"] = list(dict.fromkeys([*t["claves"], f["clave"]]))
            t["reglas"] = list(dict.fromkeys([*t["reglas"], regla]))
            t["respaldo"] = list(dict.fromkeys([*t["respaldo"], *f.get("respaldo", [])]))
    for nombre in ("cv", "carta"):   # se cuentan antes de juntar los que caen dentro de un párrafo
        if sum(d == nombre for d, _ in trozos) > TROZOS_MAX:
            modo[nombre] = "rehacer"
    lista = _sin_solapes(list(trozos.values()))
    if modo["cv"] == "rehacer":
        modo["carta"] = "rehacer" if carta else None
    lista = [t for t in lista if modo[t["documento"]] == "retoque"]
    for i, t in enumerate(lista, start=1):
        documento, traza = (cv, cv_traza) if t["documento"] == "cv" else (carta, carta_traza)
        vecinas = unidades(documento, t["documento"])
        dentro = [j for j, u in enumerate(vecinas) if u in t["texto"] or t["texto"] in u]
        if t["texto"] and dentro:
            t["anterior"] = vecinas[dentro[0] - 1] if dentro[0] else ""
            t["siguiente"] = vecinas[dentro[-1] + 1] if dentro[-1] + 1 < len(vecinas) else ""
        t["id"] = f"t{i}"
        t["alcance"] = "bloque" if len(unidades(t["texto"], t["documento"])) > 1 else "frase"
        t["citas"] = list(dict.fromkeys(
            c for x in traza if x["frase"] in t["texto"] or t["texto"] in x["frase"]
            for c in [x["fragmento"], *x.get("fragmentos", [])]))
        fuentes_de = fuentes if t["documento"] == "cv" else fuentes_carta
        extra = _respaldo(t["texto"], fuentes_de)
        if "E2" in t["claves"]:   # las cifras de ese puesto en el maestro
            cabecera = _plano(t["texto"].splitlines()[0].replace("**", ""))
            for puesto in puestos_del_cv(cv_maestro):
                partes = _plano(puesto.splitlines()[0]).split(" · ")[:2]
                if any(x.strip() in cabecera for x in partes):
                    extra += _lineas(puesto)
        t["respaldo"] = list(dict.fromkeys([*t["respaldo"], *extra]))
    return {"cv": modo["cv"], "carta": modo["carta"], "saludo": saludo and modo["carta"] != "rehacer",
            "trozos": lista}


def empalmar(documento: str, traza: list, cambios: list[tuple[str, str, list]]) -> tuple[str, list]:
    """Sustituye cada trozo (antes, después, traza nueva) y deja la traza de lo que hay en el texto."""
    for antes, despues, _ in cambios:
        documento = documento.replace(antes, despues, 1)
    nuevas = [t for _, _, traza_nueva in cambios for t in traza_nueva]
    frases_nuevas = {t["frase"] for t in nuevas}
    return documento, [*nuevas, *(t for t in traza
                                  if t["frase"] not in frases_nuevas and t["frase"] in documento)]
