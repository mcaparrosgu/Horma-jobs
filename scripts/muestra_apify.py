"""Muestra de un conector de Apify, por código y sin modelo (RF-14.26; T41 y T42).

Lee la fuente con el conector de `horma/ingesta/conectores/apify.py` sin entregar nada al catálogo, guarda lo
leído en una carpeta de trabajo (fuera del repo) y saca el informe: de España, nuevas frente al catálogo,
repetidas, texto completo, campos, fallos, gasto y, por empresa, las de las fuentes a permiso (D-228).

    uv run python scripts/muestra_apify.py leer <muestra> [por_lugar [n_lugares [tope_usd]]]   # gasta Apify
    uv run python scripts/muestra_apify.py informe <muestra>            # no gasta; lee el catálogo

El catálogo se lee solo (`select`) en el contenedor de Postgres; hace falta Docker arriba. Las muestras:
`linkedin` e `indeed` (T41); `infojobs-a` (shahidirfan) e `infojobs-b` (easyapi) (T42)."""
import csv
import io
import json
import os
import re
import ssl
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from horma.ingesta import filtro, pasada  # noqa: E402
from horma.ingesta.conectores import apify  # noqa: E402
from horma.schemas.fuente import Fuente  # noqa: E402
from horma.tools import candidatura_url, huella_blanda, lugar  # noqa: E402

SALIDA = RAIZ.parent / "Extra Horma jobs" / "muestras-apify"
PROVINCIAS = ["Madrid", "Barcelona", "Valencia", "Sevilla", "Zaragoza", "Málaga", "Bilbao", "A Coruña",
              "Murcia", "Alicante"]
_INFOJOBS = ["madrid", "barcelona", "valencia", "sevilla", "zaragoza", "malaga", "vizcaya", "a-coruna",
             "murcia", "alicante"]
# Fuentes a permiso (D-228; hoja de ruta, punto 4): la empresa, tal como suele salir en un portal.
A_PERMISO = {
    "Adecco": r"adecco", "Imán": r"\biman\b|iman temporing|grupo iman", "Michael Page": r"michael page",
    "Eurofirms": r"eurofirms", "Grupo Crit": r"\bcrit\b", "Santander": r"santander", "BBVA": r"\bbbva\b",
    "Vithas": r"vithas", "Hospiten": r"hospiten", "Cofares": r"cofares", "Lidl": r"\blidl\b",
    "Roche": r"\broche\b", "Sanofi": r"sanofi", "Ananda": r"ananda", "Meliá": r"\bmelia\b",
    "Grifols": r"grifols", "Novartis": r"novartis"}
_ACTOR = "https://api.apify.com/v2/acts/{}/run-sync-get-dataset-items"
MUESTRAS = {
    "linkedin": {
        "actor": "valig~linkedin-jobs-scraper", "precio": 0.0004, "campo_lugar": "location",
        "lugares": [f"{p}, Spain" for p in PROVINCIAS], "entrada": {},
        "mapeo": {"id": "id", "titulo": "title", "empresa": "companyName", "ubicacion": "location",
                  "fecha": "postedDate", "url": "url", "descripcion": "description",
                  "contrato": "contractType", "url_candidatura": "applyUrl"}},
    "indeed": {
        "actor": "valig~indeed-jobs-scraper", "precio": 0.0001, "campo_lugar": "location",
        "lugares": PROVINCIAS, "entrada": {"country": "es"},
        "mapeo": {"id": "key", "titulo": "title", "empresa": "employer.name",
                  "ubicacion": "location.city", "pais": "location.countryCode", "fecha": "datePublished",
                  "url": "url", "descripcion": "description.text", "url_candidatura": "jobUrl"}},
    # T42: dos conectores de InfoJobs con las mismas búsquedas (D-147).
    "infojobs-a": {
        "actor": "shahidirfan~infojobs-scraper", "precio": 0.001, "campo_lugar": "location",
        "campo_tope": "results_wanted", "lugares": PROVINCIAS, "entrada": {"max_pages": 20},
        "mapeo": {"id": "id", "titulo": "title", "empresa": "company_name", "ubicacion": "city",
                  "fecha": "published_at", "url": "offer_url", "descripcion": "description_text",
                  "contrato": "contract_type"}},
    "infojobs-b": {
        "actor": "easyapi~infojobs-job-scraper", "precio": 0.00299, "inicio": 0.18,
        "campo_lugar": "searchUrls", "lugar_en_lista": True, "campo_tope": "maxItems",
        "lugares": [f"https://www.infojobs.net/ofertas-trabajo/{p}" for p in _INFOJOBS],
        "entrada": {}, "fija": {"proxyConfiguration": {"useApifyProxy": True}},
        "mapeo": {"id": "id", "titulo": "title", "empresa": "company", "ubicacion": "location",
                  "url": "url", "descripcion": "description", "contrato": "contract"}},
}


def _fuente(nombre: str, por_lugar: int, tope_pasada: float | None = None) -> Fuente:
    m = MUESTRAS[nombre]
    inicio = m.get("inicio", 0.001)
    parametros = {
        "campo_lugar": m["campo_lugar"], "campo_tope": m.get("campo_tope", "limit"),
        "tope_resultados": por_lugar,
        "tope_usd": round((por_lugar * m["precio"] + inicio) * 1.5 + 0.01, 3),
        "tope_pasada_usd": round(len(m["lugares"]) * (por_lugar * m["precio"] + inicio) * 1.3 + 0.05, 2),
        "precio_oferta_usd": m["precio"], "inicio_usd": inicio, **m["entrada"]}
    if tope_pasada is not None:
        parametros["tope_pasada_usd"] = tope_pasada
    if m.get("lugar_en_lista"):
        parametros["lugar_en_lista"] = True
    return Fuente(
        nombre=nombre, web=f"https://www.{nombre}.com", url=_ACTOR.format(m["actor"]), metodo="POST",
        conector="apify", via="apify", pausa_s=1, variable_clave="APIFY_TOKEN", mapeo=m["mapeo"],
        cabeceras={"Authorization": "Bearer ${APIFY_TOKEN}"}, origen="agregador", parametros=parametros)


def _token() -> str:
    """APIFY_TOKEN, del entorno o de `.env` (nunca se imprime)."""
    if token := os.environ.get("APIFY_TOKEN"):
        return token
    lineas = (RAIZ / ".env").read_text(encoding="utf-8").splitlines()
    linea = next(x for x in lineas if x.startswith("APIFY_TOKEN="))
    os.environ["APIFY_TOKEN"] = linea.split("=", 1)[1].strip()
    return os.environ["APIFY_TOKEN"]


def _gasto_del_mes(token: str) -> float:
    r = httpx.get("https://api.apify.com/v2/users/me/limits", headers={"Authorization": f"Bearer {token}"},
                  verify=ssl.create_default_context(), timeout=30)
    r.raise_for_status()
    return float(r.json()["data"]["current"]["monthlyUsageUsd"])


def leer(nombre: str, por_lugar: int, n_lugares: int | None = None, tope_pasada: float | None = None) -> None:
    token = _token()
    antes = _gasto_del_mes(token)
    SALIDA.mkdir(parents=True, exist_ok=True)
    lugares = MUESTRAS[nombre]["lugares"][:n_lugares]
    apify.lugares_de = lambda _n: lugares  # noqa: ARG005 - la muestra fija sus lugares
    apify.entrada_de = lambda _n: MUESTRAS[nombre].get("fija", {})  # noqa: ARG005
    leidas: list[dict] = []

    def al_leer(o) -> None:
        if o is not None:
            leidas.append({"id": o.id_externo, "url": o.url, "texto": o.texto, "datos": o.datos})

    pasada.MINUTOS_DE_LECTURA = 90  # una muestra de 1.000 tarda más que la pasada diaria (20 min)
    inicio = time.monotonic()
    fuente = _fuente(nombre, por_lugar, tope_pasada)
    parte = pasada.leer(fuente, limite=len(lugares) * por_lugar, al_leer=al_leer)
    gasto = round(_gasto_del_mes(token) - antes, 4)
    meta = {"muestra": nombre, "fecha": datetime.now(UTC).isoformat(timespec="minutes"), "gasto_usd": gasto,
            "minutos": round((time.monotonic() - inicio) / 60, 1), "motivo": parte.motivo,
            "llenas": parte.llenas, "cortada": parte.cortada, "peticiones": parte.peticiones}
    (SALIDA / f"{nombre}.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in leidas), encoding="utf-8")
    (SALIDA / f"{nombre}-meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(leidas)} ofertas leídas · gasto real {gasto} USD · {meta['minutos']} min · "
          f"motivo: {parte.motivo}")


def _normal(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto or "")
    sin_tildes = "".join(c for c in t if unicodedata.category(c) != "Mn").casefold()
    return re.sub(r"[^a-z0-9]+", " ", sin_tildes).strip()


def _catalogo() -> list[dict]:
    """Ofertas abiertas del catálogo (solo la cabecera del texto), con una consulta de lectura en Postgres."""
    consulta = ("\\copy (select o.id, f.nombre, left(o.texto_crudo, 500), o.municipio_ine, o.url_candidatura "
                "from ofertas o left join fuentes f on f.id = o.fuente_id "
                "where o.usuaria_id is null and o.cerrada_en is null) to stdout with csv")
    r = subprocess.run(["docker", "exec", "horma-jobs-postgres-1", "sh", "-c",
                        f"psql -U $POSTGRES_USER -d $POSTGRES_DB -c '{consulta}'"],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return [{"id": i, "fuente": f, "texto": t, "municipio": m or None, "candidatura": u or None}
            for i, f, t, m, u in csv.reader(io.StringIO(r.stdout))]


class _Oferta:
    """Lo mínimo que `filtro.de_espana` mira de una oferta."""

    def __init__(self, datos: dict):
        self.datos = datos


def _empresa(texto: str) -> str:
    cabecera = texto.partition("\n\n")[0].split("\n")[1:]
    return next((ln[len("Empresa: "):] for ln in cabecera if ln.startswith("Empresa: ")), "")


def informe(nombre: str) -> None:
    lineas_json = (SALIDA / f"{nombre}.jsonl").read_text(encoding="utf-8").splitlines()
    ofertas = [json.loads(x) for x in lineas_json if x]
    meta = json.loads((SALIDA / f"{nombre}-meta.json").read_text(encoding="utf-8"))
    catalogo = _catalogo()
    huellas = {c for c in (huella_blanda.clave(o["texto"], o["municipio"]) for o in catalogo) if c}
    urls = {candidatura_url.clave(o["candidatura"]) for o in catalogo if o["candidatura"]} - {None}
    n: Counter = Counter()
    vistas: set = set()
    permiso: Counter = Counter()
    for o in ofertas:
        d = o["datos"]
        sitio = lugar.reconocer(d.get("ubicacion"), d.get("pais"))
        n["total"] += 1
        n["con_texto"] += bool(d.get("descripcion"))
        n["con_empresa"] += bool(_empresa(o["texto"]))
        n["con_fecha"] += bool(d.get("fecha"))
        n["con_lugar"] += bool(sitio.municipio or sitio.provincia)
        if not (sitio.espana or filtro.de_espana(_Oferta(d))):
            n["fuera"] += 1
            continue
        n["espana"] += 1
        clave = huella_blanda.clave(o["texto"], sitio.municipio)
        if clave and clave in vistas:
            n["repetida_en_la_muestra"] += 1
        elif candidatura_url.clave(d.get("url_candidatura")) in urls or (clave and clave in huellas):
            n["repetida_con_el_catalogo"] += 1
        elif clave:
            n["nueva"] += 1
        else:
            n["sin_poder_comparar"] += 1
        vistas.add(clave)
        for empresa, patron in A_PERMISO.items():
            if re.search(patron, _normal(_empresa(o["texto"]))):
                permiso[empresa] += 1
    por_nueva = f" ({meta['gasto_usd'] / n['nueva']:.5f} USD por oferta nueva)" if n["nueva"] else ""
    lineas = [
        f"# Muestra de {nombre} · {meta['fecha']}", "",
        f"- Leídas: {n['total']} ({n['espana']} de España, {n['fuera']} de fuera).",
        f"- De España, frente a las {len(catalogo)} abiertas del catálogo: **{n['nueva']} nuevas**, "
        f"{n['repetida_con_el_catalogo']} ya estaban, {n['repetida_en_la_muestra']} repetidas dentro de la "
        f"muestra y {n['sin_poder_comparar']} sin poder comparar (sin empresa o sin municipio).",
        f"- Texto completo: {n['con_texto']} · con empresa: {n['con_empresa']} · con fecha: {n['con_fecha']} "
        f"· con municipio o provincia: {n['con_lugar']}.",
        f"- Gasto real de Apify: {meta['gasto_usd']} USD en {meta['minutos']} min{por_nueva}.",
        f"- Ejecuciones llenas (puede haber más): {len(meta['llenas'])}. Motivo de parada: "
        f"{meta['motivo'] or 'ninguno'}. Peticiones: {meta['peticiones']}.", "",
        "Ofertas de empresas con fuente a permiso (D-228):",
        *([f"- {e}: {c}" for e, c in permiso.most_common()] or ["- ninguna"])]
    (SALIDA / f"{nombre}-informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n".join(lineas))


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("leer", "informe") or sys.argv[2] not in MUESTRAS:
        sys.exit(__doc__)
    if sys.argv[1] == "leer":
        extra = sys.argv[3:]
        leer(sys.argv[2], int(extra[0]) if extra else 100, int(extra[1]) if len(extra) > 1 else None,
             float(extra[2]) if len(extra) > 2 else None)
    else:
        informe(sys.argv[2])
