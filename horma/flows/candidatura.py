"""Flujo candidatura (RF-3.1, RF-10.3): elegir_cv_base → redactar_cv → redactar_carta → comprobar → leer
→ juzgar → (vuelta única: retocar o rehacer, RF-17.30) → componer.
Sin acceso a la base de datos ni a disco: el worker carga las entradas y guarda el resultado.

Estado de entrada: {"usuaria_id": int, "perfil_version": int, "oferta": Oferta, "cv_maestro": str,
"otros_resumenes": [str] (opcional: los resúmenes de los demás CV, RF-10.14d),
"cvs_base": [{id, usuaria_id, nombre, sector, familia, contenido, estado, perfil_version, creado_en}, ...]
(opcional), "guia_estilo": GuiaEstilo | None (opcional, RF-5.6e), "longitud_cv": "mantener" | "sintetizar" |
None (opcional, RF-10.3b), "informacion_usuaria": str | None (opcional, RF-10.15b: lo que ella añadió al
corregir la explicación de esta oferta; es una fuente más, al final del CV maestro),
"contacto": str | None y "nombre_usuaria": str | None (solo para `entregar`: la línea de contacto y el nombre
que salen en el PDF, RF-13.25; ningún agente los recibe)}
Sin CV base (lo normal desde la simplificación, RF-10.3) el flujo parte del CV maestro. Si el worker pasa
CV base (respaldo, RF-10.3d), el código elige uno y descarta los rechazados y los de otras usuarias.
Estado de salida: además, lo de `EstadoCandidatura` (cv_base_id, cv_base_motivo, cv_contenido, cv_traza,
carta_contenido, carta_traza, huecos, avisos, problemas_juez, cobertura_ats,
vuelta_hecha, vuelta, cambios,
redacciones_cv, redacciones_carta, instrucciones_embebidas) y `preparacion` = `lista` o `pendiente_de_ti`.

De 3 a 5 llamadas al modelo: redactor del CV, redactor de la carta y un único juez; si algo falla,
una sola vuelta que retoca las frases que fallan (`retocador`) o, de reserva, rehace el documento. Tras la
vuelta se vuelve a comprobar con código y el juez relee solo lo tocado.
El flujo nunca cambia `estado`: la candidatura sigue en `borrador` (P4).

Fase 4: tras `componer` el flujo se para (pausa antes de `entregar`); al aprobar la usuaria se reanuda y
`entregar` deja los dos PDF con el texto aprobado."""
import re
import unicodedata
from dataclasses import dataclass

from horma.agents.juez_candidatura.agent import JuezCandidatura
from horma.agents.juez_candidatura.schemas import (
    PREGUNTAS_CARTA,
    PREGUNTAS_CV,
    TEXTO_PREGUNTA,
    EntradaJuezCandidatura,
)
from horma.agents.lector_ia.agent import LectorIa
from horma.agents.lector_ia.schemas import EntradaLectorIa
from horma.agents.redactor_carta.agent import RedactorCarta
from horma.agents.redactor_carta.schemas import EntradaRedactorCarta
from horma.agents.redactor_cv.agent import RedactorCv
from horma.agents.redactor_cv.schemas import EntradaRedactorCv
from horma.agents.retocador.agent import Retocador
from horma.agents.retocador.schemas import EntradaRetocador, TrozoARetocar
from horma.flows.base import Decision, Paso
from horma.flows.grafo import LangGraphFlow
from horma.flows.plain import PlainFlow
from horma.llm.proveedor import Proveedor
from horma.llm.vigilancia import senales_entrada
from horma.schemas.candidatura import (
    TEXTO_AVISO_OFERTA,
    TEXTO_SIN_CARTA,
    TEXTO_SIN_CARTA_PEDIDA,
    Aviso,
    EstadoCandidatura,
    Problema,
    aviso_de_error,
    hay_aviso_pendiente,
)
from horma.schemas.estilo import GuiaEstilo
from horma.schemas.oferta import Oferta
from horma.tools import panel
from horma.tools.avisos_vigentes import avisos_vigentes
from horma.tools.catalogo_entrevista import es_situacional
from horma.tools.comprobaciones import COMPROBACIONES, Fallo
from horma.tools.elegir_cv_base import elegir_cv_base
from horma.tools.generar_pdf import DISENO_POR_DEFECTO, generar_pdf
from horma.tools.lector_ia import criterios_comprobados
from horma.tools.medir_ats import medir_ats
from horma.tools.muletillas_ia import errores_muletillas
from horma.tools.rasgos_personales import rasgos_personales
from horma.tools.retoque import decidir_vuelta, empalmar, fallos_del_juicio
from horma.tools.rubrica_carta import comprobar_carta, datos_propios, poner_saludo
from horma.tools.rubrica_cv import comprobar_cv
from horma.tools.saludo import saludo_de_la_carta
from horma.tools.tratamiento import pide_carta, tratamiento_de_la_carta
from horma.tools.validar_cv import validar_cv
from horma.tools.verificar_trazabilidad import (
    FORMULAS_CORTESIA,
    citas_del_cv_adaptado,
    frases,
    verificar_trazabilidad,
)

PROPUESTA_HUECO = ("La oferta lo pide y no aparece en tu perfil: si lo tienes, añádelo tú a tu CV "
                   "maestro y vuelve a preparar la candidatura.")


def _clave_hueco(texto: str) -> str:
    """Minúsculas, sin tildes ni paréntesis, para comparar huecos."""
    sin = unicodedata.normalize("NFD", re.sub(r"\([^)]*\)", " ", texto))
    sin = "".join(c for c in sin if unicodedata.category(c) != "Mn").casefold()
    return re.sub(r"\s+", " ", sin).strip()


def combinar_huecos(del_redactor: list[dict], ausentes: list[str]) -> list[dict]:
    """Une los huecos del redactor y los de `medir_ats` sin duplicados (T64): se comparan por una clave
    normalizada y por inclusión; del redactor se quita el paréntesis interno."""
    salida: list[dict] = []
    claves: list[str] = []
    candidatos = [({**h, "requisito": re.sub(r"\s*\([^)]*\)", "", h["requisito"]).strip() or h["requisito"]})
                  for h in del_redactor]
    candidatos += [{"requisito": p, "propuesta": PROPUESTA_HUECO} for p in ausentes]
    for h in candidatos:
        k = _clave_hueco(h["requisito"])
        if not k or any(k in c or c in k for c in claves):
            continue
        claves.append(k)
        salida.append(h)
    return salida


TITULO_INFORMACION = "Información que añadiste para esta oferta (escrita por ti)"


TITULO_RESPUESTAS = "Lo que contaste en tu entrevista (escrito por ti)"
MARCA_SITUACIONAL = "(situacional: lo que haría, no lo que hizo)"


def _seccion_respuestas(respuestas: list[dict]) -> str:
    """«Pregunta: … / Respuesta: …» de cada respuesta con texto; las de «Prefiero no contarlo» no entran. Las
    situacionales llevan su marca: valen como forma de trabajar, no como algo hecho (RF-16.25)."""
    bloques = []
    for r in respuestas:
        texto = (r.get("respuesta") or "").strip()
        if not texto or r.get("prefiere_no"):
            continue
        marca = f" {MARCA_SITUACIONAL}" if es_situacional(r.get("catalogo")) else ""
        bloques.append(f"Pregunta: {r['pregunta']}{marca}\nRespuesta: {texto}")
    return "\n\n".join(bloques)


def maestro_con_informacion(cv_maestro: str, informacion: str | None,
                            respuestas: list[dict] | None = None) -> str:
    """El CV maestro con la información que ella añadió para esta oferta (RF-10.15b) y lo que contó en su
    entrevista (RF-16.25), cada cosa como una sección más, al final. Así redactores, juez y trazabilidad la
    tratan como cualquier otro dato de las fuentes: se puede usar tal como está escrita y nada más (cada
    frase tiene que estar en las fuentes)."""
    informacion = (informacion or "").strip()
    texto = cv_maestro
    if informacion:
        texto = f"{texto.rstrip()}\n\n## {TITULO_INFORMACION}\n{informacion}\n"
    seccion = _seccion_respuestas(respuestas or [])
    if seccion:
        texto = f"{texto.rstrip()}\n\n## {TITULO_RESPUESTAS}\n{seccion}\n"
    return texto


def texto_oferta(oferta: Oferta) -> str:
    """La oferta como texto, fuente válida solo para la carta (RF-3.6)."""
    partes = [oferta.titulo, oferta.empresa, oferta.ubicacion, oferta.contrato, *oferta.idiomas,
              *oferta.requisitos, *oferta.taxonomia.stack]
    return "\n".join(p for p in partes if p)


def aviso_de_oferta(oferta: Oferta) -> Aviso | None:
    """Aviso fijo si la oferta tiene señales de manipulación (RF-4.5b): por su texto o porque la
    auditoría de la fase 1 ya encontró instrucciones embebidas. Solo informa; no cambia nada más."""
    texto = "\n".join([texto_oferta(oferta), *oferta.instrucciones_embebidas])
    if oferta.instrucciones_embebidas or senales_entrada(texto):
        return Aviso(documento="oferta", mensaje=TEXTO_AVISO_OFERTA)
    return None


def _guia(e: dict) -> GuiaEstilo | None:
    """La guía de estilo de la usuaria, si la hay (RF-5.6e). Sin ella, todo se redacta como siempre."""
    return GuiaEstilo.model_validate(e["guia_estilo"]) if e.get("guia_estilo") else None


def _sumar(e: dict, nuevas: list[str]) -> None:
    e["instrucciones_embebidas"] = list(dict.fromkeys([*e.get("instrucciones_embebidas", []), *nuevas]))


def _como_problemas(errores: list[str]) -> list[Problema]:
    """Los errores de `comprobar` como problemas de la carta, para que el redactor los reciba (P12)."""
    return [Problema(documento="carta", tipo="sin_origen",
                     frase=aviso_de_error("carta", x).frase or "", motivo=x) for x in errores]


# Claves del estado que no son de `EstadoCandidatura`: entradas del worker, datos de trabajo entre pasos y
# lo que deja `entregar`; `estado` (de la candidatura) es entrada opcional que el flujo nunca modifica.
# LangGraphFlow las declara todas en su estado (RF-4.1).
CLAVES_INTERNAS = frozenset({
    "errores_cv", "errores_carta", "errores_formato", "fallos", "palabras_sugeridas",
    "ausentes_sin_origen",
    "huecos_redactor", "vuelta", "cambios",
    "cv_base_contenido", "cv_maestro", "cvs_base", "oferta", "usuaria_id",
    "perfil_version", "en_pausa", "cv_pdf", "carta_pdf", "estado", "guia_estilo", "longitud_cv",
    "otros_resumenes", "informacion_usuaria", "respuestas_entrevista", "contacto", "nombre_usuaria",
    "sugerencias_cv", "sin_carta", "sin_carta_pedida", "panel_cv", "panel_carta"})


CLAVES_ESTADO = frozenset(EstadoCandidatura.model_fields) | CLAVES_INTERNAS


@dataclass(frozen=True)
class Definicion:
    """Pasos, aristas, inicio, pausas y finales: los comparten PlainFlow y LangGraphFlow (RT-12)."""

    pasos: dict[str, Paso]
    aristas: dict[str, str | Decision]
    inicio: str
    pausas: frozenset[str]
    finales: frozenset[str]


def definicion(proveedor: Proveedor | None = None) -> Definicion:

    def validar(e: dict) -> EstadoCandidatura:
        return EstadoCandidatura.model_validate(e)

    def elegir(e: dict) -> dict:
        validar(e)
        # Sin CV base el flujo parte del maestro (RF-10.3); con respaldo (RF-10.3d) elige uno por código.
        elegido, motivo = (elegir_cv_base(e["oferta"], e["cvs_base"], e["usuaria_id"])
                           if e.get("cvs_base") else ({"id": None, "contenido": None}, None))
        e.update(avisos=[], problemas_juez=[], errores_cv=[], errores_carta=[], errores_formato=[], fallos=[],
                 palabras_sugeridas=[], ausentes_sin_origen=[], huecos=[], huecos_redactor=[],
                 instrucciones_embebidas=[], sin_carta=False, sugerencias_cv=[],
                 vuelta_hecha=False,
                 vuelta={"cv": None, "carta": None, "saludo": False, "trozos": []},
                 cambios=[], lectura_ia=[], preguntas_persona=[], panel_cv=[], panel_carta=[],
                 redacciones_cv=0, redacciones_carta=0, cobertura_ats=None, preparacion="en_curso",
                 cv_base_id=elegido["id"], cv_base_motivo=motivo, cv_base_contenido=elegido["contenido"])
        return e

    def _maestro(e: dict) -> str:
        return maestro_con_informacion(e["cv_maestro"], e.get("informacion_usuaria"),
                                       e.get("respuestas_entrevista"))

    def redactar_cv(e: dict) -> dict:
        validar(e)
        e["redacciones_cv"] += 1
        r = RedactorCv.run(EntradaRedactorCv(
            cv_base=e["cv_base_contenido"], cv_maestro=_maestro(e), longitud=e.get("longitud_cv"),
            otros_resumenes=e.get("otros_resumenes") or [],
            oferta=Oferta.model_validate(e["oferta"]),
            errores_previos=[*e["errores_cv"], *e["errores_formato"], *e["panel_cv"]],
            problemas_previos=[Problema.model_validate(p) for p in e["problemas_juez"]
                               if p["documento"] == "cv"],
            palabras_sugeridas=e["palabras_sugeridas"], guia_estilo=_guia(e)), proveedor=proveedor)
        _sumar(e, r.instrucciones_embebidas)
        e.update(cv_contenido=r.contenido, cv_traza=[t.model_dump(mode="json") for t in r.traza],
                 huecos_redactor=[h.model_dump(mode="json") for h in r.huecos])
        return e

    def redactar_carta(e: dict) -> dict:
        validar(e)
        e["redacciones_carta"] += 1
        oferta = Oferta.model_validate(e["oferta"])
        e["sin_carta"] = bool(e.get("sin_carta_pedida")) or not pide_carta(texto_oferta(oferta))
        if e["sin_carta"]:   # RF-13.12: una llamada menos
            e.update(carta_contenido="", carta_traza=[])
            return e
        problemas = [Problema.model_validate(p) for p in e["problemas_juez"] if p["documento"] == "carta"]
        r = RedactorCarta.run(EntradaRedactorCarta(
            cv_maestro=_maestro(e), cv_adaptado=e["cv_contenido"], oferta=oferta,
            sector=oferta.taxonomia.sector,
            saludo=saludo_de_la_carta(oferta),
            tratamiento=tratamiento_de_la_carta(texto_oferta(oferta), oferta.taxonomia.sector,
                                                getattr(_guia(e), "registro", None)),
            errores_previos=[],
            problemas_previos=[*problemas, *_como_problemas([*e["errores_carta"], *e["panel_carta"]])],
            guia_estilo=_guia(e)), proveedor=proveedor)
        _sumar(e, r.instrucciones_embebidas)
        e.update(carta_contenido=r.contenido, carta_traza=[t.model_dump(mode="json") for t in r.traza])
        return e

    def _rasgos(documento: str, texto: str, prefijo: str) -> list[Fallo]:
        lineas = [x.strip() for x in texto.splitlines() if x.strip()]
        return [Fallo(f"{prefijo}{r}", "rasgo_personal",
                      next((x for x in lineas if r in rasgos_personales(x)), None), documento)
                for r in rasgos_personales(texto)]

    def comprobar(e: dict) -> dict:
        """Todo con código: trazabilidad, rasgos personales y muletillas de IA de los dos documentos, y
        longitud, secciones, fechas y ATS del CV."""
        validar(e)
        oferta = Oferta.model_validate(e["oferta"])
        fuentes_cv = [x for x in (_maestro(e), e["cv_base_contenido"], *(e.get("otros_resumenes") or []))
                      if x]
        errores_cv = [
            *verificar_trazabilidad(e["cv_contenido"], e["cv_traza"], fuentes_cv),
            *_rasgos("cv", e["cv_contenido"], "Rasgo personal en el CV: "),
            *errores_muletillas("cv", e["cv_contenido"])]
        sugerencias_cv: list[str] = []
        errores_rubrica_cv, sugerencias_cv = comprobar_cv(e["cv_contenido"], texto_oferta(oferta),
                                                          oferta.titulo or "", oferta.empresa or "")
        errores_cv += [x.con_prefijo("Rúbrica del CV: ") for x in errores_rubrica_cv]
        e["sugerencias_cv"] = sugerencias_cv
        if not e.get("sin_carta"):
            e["carta_traza"] = citas_del_cv_adaptado(e["carta_traza"], e["cv_traza"], e["cv_contenido"],
                                                     [*fuentes_cv, texto_oferta(oferta)])
        errores_carta = [] if e.get("sin_carta") else [
            *verificar_trazabilidad(e["carta_contenido"], e["carta_traza"],
                                    [*fuentes_cv, texto_oferta(oferta)],
                                    formulas_cortesia=[*FORMULAS_CORTESIA, saludo_de_la_carta(oferta)],
                                    por_frase=True),
            *_rasgos("carta", e["carta_contenido"], "Rasgo personal en la carta: "),
            *errores_muletillas("carta", e["carta_contenido"]),
            *[x.con_prefijo("Rúbrica de la carta: ") for x in comprobar_carta(
                e["carta_contenido"], texto_oferta(oferta), oferta.titulo or "", oferta.empresa or "",
                tuple(frases(e["cv_contenido"])), saludo_de_la_carta(oferta),
                datos_propios(e["cv_contenido"]))]]
        m = medir_ats(e["cv_contenido"], oferta, fuentes_cv)
        e["sugerencias_cv"] = [*sugerencias_cv, *m["sugerencias"]]
        formato = [*[x.con_prefijo("Estructura del CV: ")
                     for x in validar_cv(e["cv_contenido"], e["cv_maestro"])],
                   *[x.con_prefijo("Formato del CV para ATS: ") for x in m["errores_formato"]]]
        # El estado se guarda como datos planos: los textos de siempre y, aparte, cada fallo con su fila.
        e["fallos"] = [*(x.con_prefijo("", "cv").datos() for x in [*errores_cv, *formato]),
                       *(x.con_prefijo("", "carta").datos() for x in errores_carta)]
        e.update(errores_cv=[str(x) for x in errores_cv], errores_carta=[str(x) for x in errores_carta])
        e.update(cobertura_ats=m["cobertura"],
                 errores_formato=[str(x) for x in formato],
                 palabras_sugeridas=m["ausentes_con_origen"], ausentes_sin_origen=m["ausentes_sin_origen"])
        return e

    def leer(e: dict) -> dict:
        """El `lector-ia` (modelo pequeño) lee solo el CV adaptado y la oferta (RF-13.14, S7)."""
        validar(e)
        r = LectorIa.run(EntradaLectorIa.de(e["cv_contenido"], Oferta.model_validate(e["oferta"])),
                         proveedor=proveedor)
        _sumar(e, r.instrucciones_embebidas)
        e["lectura_ia"] = criterios_comprobados(r, e["cv_contenido"])
        return e

    def _fuentes(e: dict) -> list[str]:
        return [x for x in (_maestro(e), e["cv_base_contenido"]) if x]

    def _fuentes_de(e: dict) -> tuple[list[str], list[str]]:
        """Las fuentes del CV y las de la carta, las mismas con las que se comprueba."""
        cv = [x for x in (_maestro(e), e["cv_base_contenido"], *(e.get("otros_resumenes") or [])) if x]
        return cv, [*cv, texto_oferta(Oferta.model_validate(e["oferta"]))]

    def _tratamiento(e: dict) -> str:
        oferta = Oferta.model_validate(e["oferta"])
        return tratamiento_de_la_carta(texto_oferta(oferta), oferta.taxonomia.sector,
                                       getattr(_guia(e), "registro", None))

    def _cv_cambiado(e: dict) -> bool:
        return e["redacciones_cv"] > 1 or any(c["documento"] == "cv" for c in e["cambios"])

    def _decidir(e: dict) -> None:
        """Qué se hace en la vuelta única (RF-17.30): nada, retocar trozos o rehacer un documento."""
        fuentes, fuentes_carta = _fuentes_de(e)
        fallos = [*e["fallos"], *fallos_del_juicio(
            e["problemas_juez"], e["preguntas_persona"], e["lectura_ia"], _fuentes(e), e["cv_contenido"],
            e["cv_traza"], e["cv_maestro"], bool(e.get("sin_carta")))]
        plan = decidir_vuelta(
            fallos, cv=e["cv_contenido"], carta=e["carta_contenido"], cv_traza=e["cv_traza"],
            carta_traza=e["carta_traza"], fuentes=fuentes, fuentes_carta=fuentes_carta,
            tratamiento=_tratamiento(e), cv_maestro=e["cv_maestro"])
        e["vuelta"] = plan
        e["vuelta_hecha"] = bool(plan["cv"] or plan["carta"] or plan["saludo"])
        # Para el redactor, si algo se rehace (RF-13.16).
        pistas = panel.pistas(e["lectura_ia"], e["preguntas_persona"], _fuentes(e), cv=e["cv_contenido"],
                              maestro=e["cv_maestro"])
        e["panel_cv"], e["panel_carta"] = pistas["cv"], pistas["carta"]

    def _juzgar(e: dict, entrada: EntradaJuezCandidatura) -> tuple[list[dict], list[dict]]:
        r = JuezCandidatura.run(entrada, proveedor=proveedor)
        _sumar(e, r.instrucciones_embebidas)
        return ([p.model_dump(mode="json") for p in r.problemas],
                [p.model_dump(mode="json") for p in r.preguntas])

    def _entrada_juez(e: dict, **cambios) -> EntradaJuezCandidatura:
        datos = {"cv": e["cv_contenido"], "cv_traza": e["cv_traza"], "carta": e["carta_contenido"],
                 "carta_traza": e["carta_traza"], "cv_maestro": _maestro(e),
                 "cv_base": e["cv_base_contenido"] or "", "oferta": Oferta.model_validate(e["oferta"]),
                 "guia_estilo": _guia(e), **cambios}
        return EntradaJuezCandidatura(**datos)

    def _releer(e: dict) -> None:
        """Tras la vuelta, solo se vuelve a juzgar lo tocado (RF-13.17 y 17.36)."""
        rehechos = {d for d, n in (("cv", e["redacciones_cv"]), ("carta", e["redacciones_carta"])) if n > 1}
        cambios = [c for c in e["cambios"] if c["documento"] not in rehechos]
        repetidas = {p for c in cambios for p in c["claves"] if p in TEXTO_PREGUNTA}
        repetidas |= {p for d in rehechos for p in (PREGUNTAS_CV if d == "cv" else PREGUNTAS_CARTA)}
        recorte = {}
        if not rehechos:   # solo hubo retoque: el juez recibe los trozos y sus citas
            textos = {d: "\n".join(c["despues"] for c in cambios if c["documento"] == d)
                      for d in ("cv", "carta")}
            trazas = {d: [t for t in e[f"{d}_traza"] if t["frase"] in textos[d]] for d in ("cv", "carta")}
            citas = dict.fromkeys(c for d in trazas for t in trazas[d]
                                  for c in [t["fragmento"], *t.get("fragmentos", [])])
            recorte = {"relectura": True, "preguntas": sorted(repetidas), "cv": textos["cv"],
                       "carta": textos["carta"], "cv_traza": trazas["cv"], "carta_traza": trazas["carta"],
                       "cv_maestro": "\n".join(citas), "cv_base": ""}
        problemas, preguntas = _juzgar(e, _entrada_juez(e, **recorte))

        def toca(frase: str, textos: list[str]) -> bool:
            return bool(frase) and any(frase in t or t in frase for t in textos)

        nuevos = [p for p in problemas if p["documento"] in rehechos or toca(
            p["frase"], [c["despues"] for c in cambios if c["documento"] == p["documento"]])]
        antiguos = [p for p in e["problemas_juez"] if p["documento"] not in rehechos and not toca(
            p["frase"], [c["antes"] for c in cambios if c["documento"] == p["documento"]])]
        e["problemas_juez"] = [*nuevos, *antiguos]
        e["preguntas_persona"] = (
            [p for p in preguntas if p["id"] in repetidas]
            + [p for p in e["preguntas_persona"] if p["id"] not in {x["id"] for x in preguntas} & repetidas])

    def juzgar(e: dict) -> dict:
        """Un solo juicio y, tras la vuelta única, la relectura de lo tocado (RF-17.36). El primero decide
        qué se retoca o se rehace (RF-17.30)."""
        validar(e)
        if e["vuelta_hecha"]:
            _releer(e)
            e["vuelta"] = {"cv": None, "carta": None, "saludo": False, "trozos": []}
            return e
        e["problemas_juez"], e["preguntas_persona"] = _juzgar(e, _entrada_juez(e))
        _decidir(e)
        return e

    def retocar(e: dict) -> dict:
        """El saludo, con código; las frases que fallan, con el `retocador`; y empalmar (RF-17.31 y 17.32)."""
        validar(e)
        plan = e["vuelta"]
        if plan["saludo"] and not e.get("sin_carta"):
            e["carta_contenido"] = poner_saludo(
                e["carta_contenido"], saludo_de_la_carta(Oferta.model_validate(e["oferta"])))
        if not plan["trozos"]:
            comprobar(e)
            return e
        r = Retocador.run(EntradaRetocador(
            trozos=[TrozoARetocar(**{k: t[k] for k in TrozoARetocar.model_fields if k in t})
                    for t in plan["trozos"]],
            tratamiento=_tratamiento(e), guia_estilo=_guia(e)), proveedor=proveedor)
        _sumar(e, r.instrucciones_embebidas)
        salida = {t.id: t for t in r.trozos}
        cambios = [{"documento": t["documento"], "antes": t["texto"], "despues": n.texto,
                    "claves": t["claves"], "traza": [x.model_dump(mode="json") for x in n.traza]}
                   for t in plan["trozos"]
                   if (n := salida.get(t["id"])) and not n.sin_arreglo and n.texto != t["texto"]]
        antes = {k: e[k] for k in ("cv_contenido", "cv_traza", "carta_contenido", "carta_traza")}

        def aplicar(lista: list[dict]) -> None:
            e.update(antes)
            for d in ("cv", "carta"):
                e[f"{d}_contenido"], e[f"{d}_traza"] = empalmar(
                    antes[f"{d}_contenido"], antes[f"{d}_traza"],
                    [(c["antes"], c["despues"], c["traza"]) for c in lista if c["documento"] == d])
            comprobar(e)

        aplicar(cambios)
        # RF-17.32: si el retoque rompe una comprobación de veracidad que el original pasaba, no se empalma.
        valen = [c for c in cambios if not any(
            f["documento"] == c["documento"] and f["trozo"] and (f["trozo"] in c["despues"]
                                                                or c["despues"] in f["trozo"])
            and COMPROBACIONES[f["clave"]].gravedad == "veracidad" and f["clave"] not in c["claves"]
            for f in e["fallos"])]
        if len(valen) < len(cambios):
            aplicar(valen)
        e["cambios"] = valen
        return e

    def componer(e: dict) -> dict:
        """Avisos en llano sobre el texto final: errores de `comprobar` y problemas del juez vigentes."""
        validar(e)
        e["huecos"] = combinar_huecos(e["huecos_redactor"], e["ausentes_sin_origen"])
        e["sugerencias_cv"] = [*e["sugerencias_cv"], *(
            f"La oferta pide «{p}» y tu perfil lo respalda: escríbelo con esas palabras."
            for p in e["palabras_sugeridas"])]
        errores_del_cv = [*e["errores_formato"], *e["errores_cv"]]
        de_la_oferta = aviso_de_oferta(Oferta.model_validate(e["oferta"]))
        motivo = TEXTO_SIN_CARTA_PEDIDA if e.get("sin_carta_pedida") else TEXTO_SIN_CARTA
        sin_carta = Aviso(documento="oferta", mensaje=motivo) if e.get("sin_carta") else None
        avisos = [*([de_la_oferta] if de_la_oferta else []), *([sin_carta] if sin_carta else []),
                  *(aviso_de_error("cv", x, e["cv_contenido"]) for x in errores_del_cv),
                  *(aviso_de_error("carta", x, e["carta_contenido"]) for x in e["errores_carta"]),
                  *avisos_vigentes("cv", e["cv_contenido"], e["problemas_juez"]),
                  *avisos_vigentes("carta", e["carta_contenido"], e["problemas_juez"])]
        e["avisos"] = [a.model_dump(mode="json") for a in
                       {(a.documento, a.frase, a.mensaje): a for a in avisos}.values()]
        e["preparacion"] = "pendiente_de_ti" if hay_aviso_pendiente(e["avisos"]) else "lista"
        validar(e)
        return e

    def tras_comprobar(e: dict) -> str:
        # Tras la vuelta, el lector IA solo vuelve a leer el CV si cambió; el juez relee siempre.
        if e["vuelta_hecha"] and not _cv_cambiado(e):
            return "juzgar"
        return "leer"

    def tras_juzgar(e: dict) -> str:
        plan = e["vuelta"]
        if plan["trozos"] or plan["saludo"]:
            return "retocar"
        if plan["cv"] == "rehacer":
            return "redactar_cv"
        return "redactar_carta" if plan["carta"] == "rehacer" else "componer"

    def tras_retocar(e: dict) -> str:
        if e["vuelta"]["carta"] == "rehacer":
            return "redactar_carta"
        if _cv_cambiado(e):
            return "leer"
        return "juzgar" if e["cambios"] else "componer"

    # Destinos posibles de cada decisión (los usa LangGraphFlow para dibujar las aristas condicionales).
    tras_comprobar.destinos = ("leer", "juzgar")
    tras_juzgar.destinos = ("retocar", "redactar_cv", "redactar_carta", "componer")
    tras_retocar.destinos = ("redactar_carta", "leer", "juzgar", "componer")

    def entregar(e: dict) -> dict:
        """Código puro, sin modelo: los dos PDF con el texto que haya en el estado (el aprobado). No cambia
        `estado`: eso lo hace el servicio (RF-4.3c). `contacto` (la línea de contacto) y `nombre_usuaria` solo
        llegan aquí, nunca a un agente (RF-13.24, NFR-04)."""
        titulo = Oferta.model_validate(e["oferta"]).titulo or "oferta"
        contacto, nombre = e.get("contacto"), e.get("nombre_usuaria")
        diseno = e.get("diseno") or DISENO_POR_DEFECTO   # RF-13.26
        e["cv_pdf"] = generar_pdf(e["cv_contenido"], f"CV · {titulo}", contacto=contacto, nombre=nombre,
                                  diseno=diseno)
        hay_carta = bool(e["carta_contenido"].strip())
        e["carta_pdf"] = (generar_pdf(e["carta_contenido"], f"Carta de presentación · {titulo}", "carta",
                                      contacto=contacto, nombre=nombre, diseno=diseno)
                       if hay_carta else None)
        return e

    pasos = {"elegir_cv_base": elegir, "redactar_cv": redactar_cv, "redactar_carta": redactar_carta,
             "comprobar": comprobar, "leer": leer, "juzgar": juzgar, "retocar": retocar,
             "componer": componer,
             "entregar": entregar}
    aristas = {"elegir_cv_base": "redactar_cv", "redactar_cv": "redactar_carta",
               "redactar_carta": "comprobar", "comprobar": tras_comprobar, "leer": "juzgar",
               "juzgar": tras_juzgar, "retocar": tras_retocar,
               "componer": "entregar"}
    return Definicion(pasos, aristas, "elegir_cv_base", frozenset({"entregar"}), frozenset({"entregar"}))


def crear(proveedor: Proveedor | None = None) -> PlainFlow:
    d = definicion(proveedor)
    return PlainFlow("candidatura", pasos=d.pasos, aristas=d.aristas, inicio=d.inicio,
                     finales=set(d.finales), pausas=set(d.pausas))


def crear_grafo(proveedor: Proveedor | None = None, *, checkpointer=None) -> LangGraphFlow:
    """Misma definición que `crear`, ejecutada con LangGraph. `checkpointer` se inyecta desde fuera."""
    d = definicion(proveedor)
    return LangGraphFlow("candidatura", pasos=d.pasos, aristas=d.aristas, inicio=d.inicio,
                         finales=set(d.finales), pausas=set(d.pausas), claves=CLAVES_ESTADO,
                         checkpointer=checkpointer)
