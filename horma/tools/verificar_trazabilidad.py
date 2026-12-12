"""Comprueba que un CV base no contiene nada que el CV maestro no tenga (RF-2.9, RT-08).

Código puro. Devuelve la lista de errores en español (vacía si todo va bien); el flujo se la pasa
al generador para que corrija en el intento siguiente. Qué se comprueba:

1. Cada frase del CV tiene su entrada en la traza (títulos de sección, como «## Experiencia», no).
2. Cada cita de cada entrada (hasta tres por línea, RF-13.2) está de verdad en el CV maestro.
3. Ninguna fecha del CV base falta en el maestro.
4. Cada frase no añade nada a su fragmento:
   - todas las cifras y fechas de la frase están en las citas (o son el equivalente de un nivel de idioma);
   - los nombres propios (palabras con mayúscula dentro de la frase) están en las citas;
   - en las líneas de cabecera (puesto · empresa · fechas, titulación · centro…), que son las que
     llevan cargos, empresas y titulaciones, TODAS las palabras están en el fragmento. Una línea de
     cabecera es la que lleva un separador («·», «|», «—», « - ») o tiene 4 palabras o menos.

La coherencia semántica fina (p. ej. «lideré» frente a «participé») la juzga el juez-candidatura (fase 3);
aquí solo lo que se puede decidir con reglas."""
import re
import unicodedata
from collections.abc import Mapping, Sequence

from horma.tools.comprobaciones import Fallo

_SEPARADOR = re.compile(r"[·|—–]| - ")
_TITULO = re.compile(r"^\s*#{1,6}\s")
_VINETA = re.compile(r"^\s*(?:[-*+•>]+|\d+[.)])\s+")
_PALABRA = re.compile(r"[^\W_]+(?:[.,][^\W_]+)*", re.UNICODE)
_FECHA = re.compile(r"\b(?:\d{1,2}/)?(?:19|20)\d{2}\b")
_CORTAS = 3  # las palabras de menos de 4 letras (de, en, la, un…) no cuentan en las cabeceras
_ENLACE = {"tengo"}   # «Tengo inglés B1» es una frase corta, no un cargo: el verbo no añade ningún dato


def _limpiar(texto: str) -> str:
    t = unicodedata.normalize("NFKC", texto).replace("*", "").replace("`", "")
    t = re.sub(r"(?<!\w)_|_(?!\w)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _clave(texto: str) -> str:
    return _limpiar(texto).casefold().strip(" .,;:!?¡¿")


def _palabras(texto: str) -> list[str]:
    return _PALABRA.findall(_limpiar(texto))


def _campo(item, nombre: str) -> str:
    return str(item[nombre] if isinstance(item, Mapping) else getattr(item, nombre))


def _citas(item) -> list[str]:
    """Las citas de una entrada de la traza: `fragmento` y, si las hay, `fragmentos` (hasta tres en total)."""
    principal = _campo(item, "fragmento")
    extra = item.get("fragmentos") if isinstance(item, Mapping) else getattr(item, "fragmentos", None)
    return list(dict.fromkeys([principal, *(extra or [])]))


# S1 · Niveles de idioma: tabla cerrada. Un nivel de la línea vale si es el de la cita o su equivalente.
_NIVELES: dict[str, frozenset[str]] = {
    "básico": frozenset({"a1", "a2"}), "basico": frozenset({"a1", "a2"}),
    "medio": frozenset({"b1", "b2"}), "intermedio": frozenset({"b1", "b2"}),
    "avanzado": frozenset({"c1"}), "alto": frozenset({"c1"}),
    "bilingüe": frozenset({"c2", "nativo"}), "bilingue": frozenset({"c2", "nativo"}),
    "nativo": frozenset({"c2", "nativo"}),
}
_NIVEL_MCER = re.compile(r"[ABCabc][12]")  # un nivel con código cuenta como cifra aunque la línea sea corta
_INTERMEDIO_ALTO = re.compile(r"intermedio\s+alto", re.IGNORECASE)


def _equivalentes_de_nivel(texto: str) -> set[str]:
    """Palabras que valen por las de `texto` según la tabla: «medio» da B1 y B2; «B2» da «medio» e
    «intermedio».
    «Intermedio alto» es solo B2 (no «alto», que es C1)."""
    equivalentes = {"b2"} if _INTERMEDIO_ALTO.search(texto) else set()
    for p in {p.casefold() for p in _palabras(_INTERMEDIO_ALTO.sub(" ", texto))}:
        equivalentes |= _NIVELES.get(p, frozenset())
        equivalentes |= {palabra for palabra, codigos in _NIVELES.items() if p in codigos}
    return equivalentes


def frases(contenido: str) -> list[str]:
    """Líneas del CV que necesitan traza: todas menos títulos de sección y separadores."""
    salida = []
    for linea in contenido.splitlines():
        if not linea.strip() or _TITULO.match(linea):
            continue
        texto = _VINETA.sub("", linea).strip()
        if re.search(r"\w", texto):
            salida.append(texto)
    return salida


def _es_cabecera(frase: str) -> bool:
    return bool(_SEPARADOR.search(frase)) or len(_palabras(frase)) <= 4


def _raiz(palabra: str) -> str:
    """Quita la marca de género/número final, para que camarero/camarera cuenten como la misma palabra
    (el CV base escribe todos los puestos en el género de la candidata)."""
    p = palabra.casefold()
    for fin in ("os", "as", "o", "a", "e", "é", "í", "ó"):   # «manejo» y «manejé»: el mismo dato
        if p.endswith(fin) and len(p) > len(fin) + 3:
            return p[: -len(fin)]
    return p


def _terminos_a_comprobar(frase: str, cabeceras: bool = True) -> list[str]:
    """Palabras de la frase que deben estar en su fragmento (en minúsculas)."""
    palabras = _palabras(frase)
    if cabeceras and _es_cabecera(frase):
        return [p.casefold() for p in palabras
                if p.casefold() not in _ENLACE
                and (len(p) > _CORTAS or p[0].isdigit() or _NIVEL_MCER.fullmatch(p))]
    terminos = []
    for i, p in enumerate(palabras):
        es_cifra = any(c.isdigit() for c in p)
        es_propio = i > 0 and p[0].isupper() and len(p) > 1
        if es_cifra or es_propio:
            terminos.append(p.casefold())
    return terminos


_IDIOMAS = {"es": "español|castellano", "en": "inglés|english", "fr": "francés|french",
            "de": "alemán|german", "it": "italiano", "pt": "portugués", "ca": "catalán|valenciano|català",
            "eu": "euskera|vasco", "gl": "gallego", "ar": "árabe", "zh": "chino", "ru": "ruso",
            "ro": "rumano", "nl": "neerlandés|holandés", "pl": "polaco", "ja": "japonés"}


def verificar_idiomas(contenido: str, perfil) -> list[str]:
    """Todo idioma del perfil debe salir en el CV base: omitirlo deja a la candidata fuera de ofertas."""
    texto = _limpiar(contenido).casefold()
    errores = []
    for i in perfil.idiomas:
        nombres = _IDIOMAS.get(i.idioma)
        if nombres and not re.search(nombres, texto):
            errores.append(f"Falta el idioma «{i.idioma}» del perfil en el CV base")
    return errores


FORMULAS_ANTIGUAS: tuple[str, ...] = (   # ya no se piden al modelo, pero valen en cartas guardadas (T66)
    "Estimado equipo de selección,", "Estimados señores,", "Hola equipo,", "Buenos días,",
)
FORMULAS_CORTESIA: tuple[str, ...] = (
    "Hola, equipo:", "Estimado equipo de selección:", "Estimados señores:", "Buenos días:",
    *FORMULAS_ANTIGUAS,
    "Un saludo", "Saludos cordiales", "Cordialmente", "Atentamente", "Muchas gracias por su tiempo",
    "Gracias por su tiempo", "Gracias por tu tiempo",
)  # lista cerrada de saludos y despedidas de la carta (RF-3.6): no piden traza


_FIN_DE_FRASE = re.compile(r"(?<=[.!?])\s+")


_SALUDO = re.compile(r"^\s*(hola|estimad[oa]s?|buenos días|buenas|a la atención)\b.{0,150}[:,]\s*$",
                     re.IGNORECASE)
_DESPEDIDA = re.compile(r"^\s*(un (cordial )?saludo|saludos|atentamente|cordialmente|"
                        r"(muchas )?gracias por (su|tu) (tiempo|atención))\b[^.!?]{0,40}[.,]?\s*$",
                        re.IGNORECASE)
_FIRMA_MAX = 3  # la despedida y, como mucho, dos líneas de firma


def _sin_saludo_ni_despedida(carta: str) -> str:
    """El cuerpo de la carta: el saludo y la despedida no se comprueban nunca (RF-13.19b)."""
    lineas = [x for x in carta.splitlines() if x.strip()]
    if lineas and _SALUDO.match(lineas[0]):
        lineas = lineas[1:]
    for i in range(max(0, len(lineas) - _FIRMA_MAX), len(lineas)):
        if _DESPEDIDA.match(lineas[i]):
            lineas = lineas[:i]
            break
    return "\n".join(lineas)


def citas_del_cv_adaptado(traza: Sequence, cv_traza: Sequence, cv: str,
                          fuentes: Sequence[str]) -> list[dict]:
    """La carta puede citar el CV adaptado (D-331, F1): esa cita se cambia por las de su línea en la traza
    del CV, que llevan al maestro. Una cita que no está en ninguna fuente ni en una línea trazada se queda
    y `verificar_trazabilidad` la rechaza."""
    claves = [_clave(f) for f in fuentes]
    texto_cv = _clave(cv)
    lineas = [(_clave(_campo(t, "frase")), _citas(t)) for t in cv_traza]
    lineas = [(frase, citas) for frase, citas in lineas if frase and frase in texto_cv]

    def del_maestro(cita: str) -> list[str]:
        clave = _clave(cita)
        if not clave or any(clave in f for f in claves):
            return [cita]
        return next((citas for frase, citas in lineas if clave in frase), [cita])

    salida = []
    for t in traza:
        citas = list(dict.fromkeys(x for c in _citas(t) for x in del_maestro(c)))[:3]
        salida.append({"frase": _campo(t, "frase"), "fragmento": citas[0],
                       "fragmentos": citas if len(citas) > 1 else []})
    return salida


def _unidades(contenido: str, por_frase: bool, trazadas: Mapping = {}) -> list[str]:
    """Lo que necesita traza: las líneas (las del resumen, por frases) o, en la carta, cada frase."""
    if por_frase:
        cuerpo = _sin_saludo_ni_despedida(contenido)
        return [f for linea in frases(cuerpo) for f in _FIN_DE_FRASE.split(linea) if f.strip()]
    # En el CV, el resumen puede ir en una línea con varias frases: cada frase lleva su traza.
    # Lo anterior al primer encabezado también es resumen (D-331, F6), salvo que la línea ya tenga su traza.
    unidades, en_resumen = [], False
    previo = any(x.lstrip().startswith("##") for x in contenido.splitlines())   # solo si hay secciones
    for linea in contenido.splitlines():
        if _TITULO.match(linea):
            en_resumen = _clave(_TITULO.sub("", linea)) == "resumen"
            previo = previo and not linea.lstrip().startswith("##")
            continue
        for f in frases(linea):
            partir = en_resumen or (previo and not _SEPARADOR.search(f) and _clave(f) not in trazadas)
            unidades.extend([x for x in _FIN_DE_FRASE.split(f) if x.strip()] if partir else [f])
    return unidades


def verificar_trazabilidad(contenido: str, traza: Sequence, fuentes: str | Sequence[str],
                           formulas_cortesia: Sequence[str] = (), por_frase: bool = False) -> list[str]:
    """`fuentes`: un texto (el CV maestro, como en la fase 2) o una lista de textos (CV maestro, CV base
    editado y, solo para la carta, la oferta). Un fragmento vale si está en alguna; una fecha, si está
    en alguna. `formulas_cortesia`: líneas que quedan exentas de traza (saludo y despedida de la carta).
    `por_frase`: la traza es por frase y no por línea (la carta escribe párrafos de varias frases)."""
    unica = isinstance(fuentes, str)
    lista = [fuentes] if unica else list(fuentes)
    nombre = "el CV maestro" if unica else "ninguna de las fuentes"
    errores: list[str] = []
    claves_fuentes = [_clave(f) for f in lista]
    traza_por_frase = {_clave(_campo(t, "frase")): _citas(t) for t in traza}
    exentas = {_clave(f) for f in formulas_cortesia}

    unidades = _unidades(contenido, por_frase, traza_por_frase)

    # 3. fechas: ninguna puede faltar en las fuentes
    fechas_fuentes = {f for fuente in lista for f in _FECHA.findall(_limpiar(fuente))}
    for fecha in dict.fromkeys(_FECHA.findall(_limpiar(contenido))):
        if fecha not in fechas_fuentes:
            errores.append(Fallo(f"Fecha que no está en {nombre}: {fecha}", "trazabilidad_fecha",
                                 next((u for u in unidades if fecha in _limpiar(u)), None)))

    for frase in unidades:
        if _clave(frase) in exentas:
            continue
        citas = traza_por_frase.get(_clave(frase))
        # 1. toda frase tiene traza
        if not citas:
            errores.append(Fallo(f"Frase sin origen en la traza: «{frase}»", "trazabilidad_sin_traza",
                                 frase))
            continue
        # 2. cada cita está en alguna fuente
        ausente = next((c for c in citas if not any(_clave(c) in f for f in claves_fuentes)), None)
        if ausente is not None:
            errores.append(Fallo(f"El fragmento no está en {nombre}: «{ausente}» (frase «{frase}»)",
                                 "trazabilidad_fragmento", frase))
            continue
        # 4. la frase no añade datos a su fragmento. En la carta, una frase puede juntar datos de varias
        # líneas del CV: vale cualquier palabra que esté en alguna fuente (lo inventado sigue sin valer).
        union = " ".join(citas)
        en_fragmento = {p.casefold() for p in _palabras(union)} | _equivalentes_de_nivel(union)
        if por_frase:
            en_fragmento |= {p.casefold() for f in lista for p in _palabras(f)}
        raices = {_raiz(p) for p in en_fragmento}
        for termino in _terminos_a_comprobar(frase, cabeceras=not por_frase):
            if termino not in en_fragmento and _raiz(termino) not in raices:
                errores.append(Fallo(
                    f"«{termino}» no aparece en el fragmento de origen de la frase «{frase}»",
                    "trazabilidad_termino", frase))
    return errores
