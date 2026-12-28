"""Flujo recomendar (RF-2.12, RF-2.14, RF-8.7): candidatas → puntuar_tanda (con la revisión de rasgos
personales y de las citas dentro de cada tanda) → (otra tanda) → componer. El `matcher` recibe la copia
ciega del perfil y no recibe las condiciones (spec 012, RF-12.30 y 12.31). Las ofertas con una cita que no
existe se piden otra vez, una sola; si vuelven a fallar, se retira la explicación y se conserva la nota
(RF-12.19). Cada motivo se comprueba en código: el que el perfil o la oferta no sostienen se quita, y si
quedan menos de dos se pide la oferta otra vez, en esa misma llamada (RF-12.38). Después el código
acota cada nota (RF-12.35). Sin acceso a la base de datos: el
worker carga las candidatas con
`buscar_ofertas` y guarda los resultados.

Estado de entrada: {"perfil": Perfil, "preferencias": Preferencias,
"candidatas": [{"oferta_id": int, "oferta": Oferta}, ...] (ya filtradas y en orden),
"ya_puntuadas"?: [oferta_id, ...] (con nota para esta versión del perfil: no se vuelven a puntuar)}.
Estado de salida: además, "recomendaciones" ([Match]), "tandas" y "quedan_sin_puntuar".

`leer_tareas(ids)` (opcional) se llama antes de cada tanda y devuelve las tareas de las ofertas que aún no
las tenían leídas (spec 012, RF-12.45): el flujo no sabe de dónde salen.

`al_tanda(nuevas, hechas, previstas)` (opcional) se llama al terminar cada tanda, con sus notas ya revisadas
(RT-09): el worker las guarda y avanza la barra (RF-8.7). Sigue sin tocar la base de datos.

Se puntúa en el orden recibido: la primera tanda de 10, para que las primeras notas lleguen pronto, y las
demás de 30 (spec 012, T35, D-378). Se pide otra tanda solo si la anterior dejó alguna nota dentro del rango
de la usuaria y quedan candidatas; la primera, que es pequeña, no para sola. Con tope de 150 ofertas por
pasada (10 + 4 × 30 + 20, seis tandas; coste, RT-14)."""
import logging
import math
import re
from collections.abc import Callable

from horma.agents.matcher.agent import Matcher
from horma.agents.matcher.schemas import MAX_OFERTAS, EntradaMatcher, OfertaCandidata
from horma.flows.plain import PlainFlow
from horma.llm.proveedor import Proveedor
from horma.schemas.match import SIN_COMPROBAR, Match, en_motivos, sin_frase_de_franja
from horma.schemas.perfil import Perfil
from horma.schemas.preferencias import Preferencias
from horma.tools.acotar_nota import nota_acotada
from horma.tools.comprobar_motivos import comprobar_motivos
from horma.tools.copia_ciega import copia_ciega
from horma.tools.eliminatorios import pide_espanol, plano
from horma.tools.evaluar_condiciones import evaluar_condiciones
from horma.tools.rasgos_personales import rasgos_personales
from horma.tools.verificar_citas import citas_que_no_existen

log = logging.getLogger("horma.recomendar")
_CATALAN = re.compile(r"\bcatal[aá]n(es|as|a)?\b", re.IGNORECASE)


def _a_valenciano(m: re.Match) -> str:
    """«catalán» → «valenciano», con su género, su número y su mayúscula."""
    forma = {None: "valenciano", "a": "valenciana", "as": "valencianas", "es": "valencianos"}[
        m.group(1).casefold() if m.group(1) else None]
    return forma.capitalize() if m.group(0)[0].isupper() else forma
PRIMERA = 10
TANDA = MAX_OFERTAS
MAX_PUNTUADAS = 150
MAX_TANDAS = 1 + math.ceil((MAX_PUNTUADAS - PRIMERA) / TANDA)


def _tandas_para(n: int) -> int:
    """Cuántas tandas hacen falta para n ofertas, con el tope de la pasada."""
    n = min(n, MAX_PUNTUADAS)
    return 0 if n <= 0 else 1 if n <= PRIMERA else 1 + math.ceil((n - PRIMERA) / TANDA)


def crear(proveedor: Proveedor | None = None,
          al_tanda: Callable[[list[dict], int, int], None] | None = None,
          leer_tareas: Callable[[list[int]], dict[int, list[str]]] | None = None) -> PlainFlow:

    def candidatas(e: dict) -> dict:
        ya = set(e.get("ya_puntuadas") or [])
        vistas: set[int] = set()
        pendientes = []
        for c in e["candidatas"]:
            if c["oferta_id"] not in ya and c["oferta_id"] not in vistas:
                vistas.add(c["oferta_id"])
                pendientes.append(c)
        e.update(pendientes=pendientes, matches=[], tandas=0, lanzadas=0, en_rango=False,
                 previstas=_tandas_para(len(pendientes)))
        return e

    def puntuar_tanda(e: dict) -> dict:
        tamano = min(PRIMERA if e["tandas"] == 0 else TANDA, MAX_PUNTUADAS - e["lanzadas"])
        lote, e["pendientes"] = e["pendientes"][:tamano], e["pendientes"][tamano:]
        e["lanzadas"] += len(lote)
        if leer_tareas is not None:  # RF-12.45: solo las de esta tanda
            leidas = leer_tareas([c["oferta_id"] for c in lote])
            lote = [{**c, "oferta": {**c["oferta"], "tareas": leidas[c["oferta_id"]]}}
                    if c["oferta_id"] in leidas else c for c in lote]
        prefs = Preferencias.model_validate(e["preferencias"])
        perfil = copia_ciega(Perfil.model_validate(e["perfil"]), con_taxonomia=True)
        lote_modelo = [OfertaCandidata.model_validate(c) for c in lote]
        r = Matcher.run(EntradaMatcher(perfil=perfil, ofertas=lote_modelo), proveedor=proveedor)
        pedidas = {c["oferta_id"] for c in lote}
        hechas = {m["oferta_id"] for m in e["matches"]}
        nuevas = []
        for m in r.matches:
            if m.oferta_id in pedidas and m.oferta_id not in hechas:  # sin ids inventados ni repetidos
                oferta = next(c.oferta for c in lote_modelo if c.oferta_id == m.oferta_id)
                if not _marcada(m, oferta, perfil):
                    continue  # queda «sin puntuar»: nunca una nota a medias (RF-12.23 y 12.34)
                hechas.add(m.oferta_id)
                # Las condiciones no las decide el modelo: se calculan con código (RF-2.12).
                m.condiciones = evaluar_condiciones(oferta, prefs)
                nuevas.append(_revisada(m.model_dump(mode="json")))
        _comprobar_citas(nuevas, perfil, lote_modelo, prefs, e.setdefault("citas_fallidas", {}))
        _valenciano(nuevas, e["perfil"], lote_modelo)
        ofertas = {c.oferta_id: c.oferta for c in lote_modelo}
        for m in nuevas:
            # RF-12.35: el código acota; RF-12.18: sin frase de franja, aunque la escriba el modelo.
            m["nota_modelo"] = m["nota"]
            m["nota"] = nota_acotada(m, ofertas[m["oferta_id"]], perfil, prefs)
            if not m["retirada"]:
                m["explicacion"] = sin_frase_de_franja(m["explicacion"])
        e["matches"] += nuevas
        e["tandas"] += 1
        e["en_rango"] = any(prefs.rango_min <= m["nota"] <= prefs.rango_max for m in nuevas)
        if al_tanda is not None:
            al_tanda(nuevas, e["tandas"], max(e["previstas"], e["tandas"]))
        return e

    def _marcada(m, oferta, perfil) -> bool:
        """RF-12.34: una marca por cada requisito. Un rasgo personal no aplica, lo marque como lo marque el
        modelo; las condiciones las aparta el prompt. Tampoco el español si el CV no lo lista: un CV leído en
        español no tiene que decirlo (RF-12.42, S17)."""
        if sorted(x.requisito for x in m.marcas) != list(range(1, len(oferta.requisitos) + 1)):
            return False
        habla_espanol = any(i.idioma == "es" for i in perfil.idiomas)
        for x in m.marcas:
            requisito = oferta.requisitos[x.requisito - 1]
            if rasgos_personales(requisito) or (not habla_espanol and pide_espanol(requisito)):
                x.tipo = "no_aplica"
        return True

    def _valenciano(nuevas: list[dict], completo: dict, lote: list) -> None:
        """RF-12.42: si su CV dice «valenciano», los motivos y la cita del perfil también, salvo que la oferta
        pida catalán. El esquema solo tiene `ca` y el modelo ve el código, así que lo corrige el código."""
        dice = any(i.get("idioma") == "ca"
                   and "valenci" in (i.get("origen") or {}).get("fragmento", "").casefold()
                   for i in completo.get("idiomas") or [])
        if not dice:
            return
        ofertas = {c.oferta_id: c.oferta for c in lote}
        for m in nuevas:
            o = ofertas[m["oferta_id"]]
            if m["retirada"] or "catal" in plano(" ".join([o.titulo, *o.requisitos, *o.idiomas])):
                continue
            for campo in ("explicacion", "cita_perfil"):
                m[campo] = _CATALAN.sub(_a_valenciano, m[campo])

    def _revisada(m: dict) -> dict:
        """RT-09: una explicación que menciona un rasgo personal se retira y se marca. Se hace en cada tanda,
        antes de entregarla: lo que se guarda nunca lleva un rasgo personal (RF-8.7c)."""
        if rasgos_personales(" ".join([m["explicacion"], m["cita_perfil"], m["cita_oferta"]])):
            m.update(explicacion="", cita_perfil="", cita_oferta="", retirada=True)
        return m

    def _comprobar_citas(nuevas: list[dict], perfil, lote: list, prefs: Preferencias,
                         fallidas: dict) -> None:
        """RF-12.19 y 12.38: las citas existen en la copia y en la oferta, y cada motivo lo sostienen el
        perfil y la oferta. Se quita el motivo malo; si quedan menos de dos, o fallan las citas, se piden otra
        vez, una sola. `fallidas` guarda las de cada intento solo para la traza del eval: no van a la base."""
        ofertas = {c.oferta_id: c for c in lote}
        copia = perfil.model_dump(mode="json")

        def mal(m: dict) -> bool:
            oferta = ofertas[m["oferta_id"]].oferta.model_dump(mode="json")
            if m["retirada"]:
                return False
            falla = bool(citas_que_no_existen(m["cita_perfil"], m["cita_oferta"], copia, oferta))
            rechazados = []
            if not falla:
                buenos, rechazados = comprobar_motivos(en_motivos(sin_frase_de_franja(m["explicacion"])),
                                                       copia, oferta)
                if rechazados and len(buenos) >= 2:
                    m["explicacion"] = "\n".join(buenos)  # la nota no cambia (RF-12.38a)
                elif rechazados:
                    falla = True
            if falla:
                fallidas.setdefault(m["oferta_id"], []).append(
                    {"cita_perfil": m["cita_perfil"], "cita_oferta": m["cita_oferta"],
                     **({"motivos_rechazados": [{"motivo": t, "razon": r} for t, r in rechazados]}
                        if rechazados else {})})
            return falla

        malas = {m["oferta_id"]: m for m in nuevas if mal(m)}
        if not malas:
            return
        try:
            r = Matcher.run(EntradaMatcher(perfil=perfil, ofertas=[ofertas[i] for i in malas]),
                            proveedor=proveedor)
        except Exception as error:  # noqa: BLE001 - las notas ya calculadas no se pierden (RF-12.23)
            log.warning("No se pudieron volver a pedir las citas (%s)", type(error).__name__)
        else:
            for otra in r.matches:
                if otra.oferta_id not in malas or not _marcada(otra, ofertas[otra.oferta_id].oferta, perfil):
                    continue
                otra.condiciones = evaluar_condiciones(ofertas[otra.oferta_id].oferta, prefs)
                nueva = _revisada(otra.model_dump(mode="json"))
                if not mal(nueva):
                    malas.pop(otra.oferta_id).update(nueva)
        for m in malas.values():
            m.update(explicacion=SIN_COMPROBAR, cita_perfil="", cita_oferta="", retirada=True)

    def componer(e: dict) -> dict:
        e["recomendaciones"] = [Match.model_validate(m).model_dump(mode="json") for m in e["matches"]]
        e["quedan_sin_puntuar"] = len(e["pendientes"])
        return e

    def tras_candidatas(e: dict) -> str:
        return "puntuar_tanda" if e["pendientes"] else "componer"

    def tras_tanda(e: dict) -> str:
        sigue = e["en_rango"] or e["tandas"] == 1   # la primera, de 10, no decide por sí sola
        otra = e["pendientes"] and sigue and e["lanzadas"] < MAX_PUNTUADAS
        return "puntuar_tanda" if otra else "componer"

    pasos = {"candidatas": candidatas, "puntuar_tanda": puntuar_tanda, "componer": componer}
    aristas = {"candidatas": tras_candidatas, "puntuar_tanda": tras_tanda}
    return PlainFlow("recomendar", pasos=pasos, aristas=aristas, inicio="candidatas",
                     finales={"componer"})
