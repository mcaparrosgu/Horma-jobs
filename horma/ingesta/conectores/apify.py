"""Conectores de Apify: LinkedIn, Indeed e InfoJobs solo entran así (RF-14.25; D-140, D-143, D-249).

Cada fuente fija su conector por nombre en `url` (`https://api.apify.com/v2/acts/<usuario>~<conector>/
run-sync-get-dataset-items`); cualquier otra dirección se rechaza. El token va en las cabeceras de la fuente
(`Authorization: Bearer ${APIFY_TOKEN}`, con `variable_clave`).

Una ejecución de Apify por lugar (provincia), pidiendo solo lo publicado en la ventana (`campo_fecha`,
`valor_fecha`; p. ej. «últimas 24 h») y con tope de resultados y de coste. Reservadas en `parametros`; el
resto va tal cual a la entrada del conector:

| clave                | qué es                                                            |
|----------------------|-------------------------------------------------------------------|
| `campo_lugar`        | campo de la entrada donde va cada lugar (lista en `config/apify/`) |
| `lugar_en_lista`     | el lugar va como lista de uno (`searchUrls` de InfoJobs)          |
| `campo_tope`         | campo de la entrada con el máximo de resultados                   |
| `tope_resultados`    | máximo por ejecución (Apify da 1.000 como mucho; por defecto, 1.000) |
| `tope_usd`           | máximo de coste por ejecución (`maxTotalChargeUsd`)               |
| `tope_pasada_usd`    | máximo estimado de la pasada entera; al alcanzarlo no se lanza otra |
| `precio_oferta_usd`  | lo que cobra el conector por resultado (para la estimación)       |
| `inicio_usd`         | lo que cuesta arrancarlo, por ejecución (por defecto, 0,001)      |
| `campo_fecha`, `valor_fecha` | ventana de lo publicado (solo lo nuevo)                    |

Una ejecución de pago no se repite sola (429, 503 o corte por tiempo). Si todos los lugares leídos salen
vacíos, error «posible bloqueo»; si solo algunos, la pasada vale y se anotan. Con los tres primeros vacíos,
para (T71).

Una ejecución que devuelve justo el máximo queda anotada (`parte.llenas`): puede haber más. La pasada nunca es
completa: lo ausente no cuenta como cerrado; las ofertas se cierran a los 30 días sin verse (D-249)."""
import json
import logging
import re
from pathlib import Path
from urllib.parse import urlsplit

from horma.ingesta.conectores.base import Conector
from horma.ingesta.middlewares import bloqueo, decir_no

log = logging.getLogger("horma.ingesta")
RUTA = Path(__file__).resolve().parents[3] / "config" / "apify"
HOST = "api.apify.com"
_CONECTOR = re.compile(r"^/v2/acts/[\w.-]+~[\w.-]+/run-sync-get-dataset-items$")
MAX_RESULTADOS = 1000  # lo máximo que dan estos conectores por ejecución (F15, 7.2)
INICIO_USD = 0.001  # lo que cobra Apify por arrancar un conector
ESPERA_S = 310  # Apify corta una ejecución síncrona a los 300 s
VACIOS_SEGUIDOS = 3  # con los tres primeros lugares vacíos, no se paga otro (T71)
_RESERVADAS = {"campo_lugar", "lugar_en_lista", "campo_tope", "tope_resultados", "tope_usd",
               "tope_pasada_usd", "inicio_usd",
               "precio_oferta_usd", "campo_fecha", "valor_fecha"}
_BLOQUEO = re.compile(r"captcha|blocked|bloquead|forbidden|access denied|verify you are human|rate.?limit"
                      r"|too many requests|sign.?in required|login required|\b403\b|\b429\b", re.I)


def lugares_de(nombre: str) -> list[str]:
    """Lugares de la fuente (`config/apify/<nombre>.json`, clave `lugares`); sin ellos, una ejecución."""
    ruta = RUTA / f"{nombre}.json"
    return json.loads(ruta.read_text(encoding="utf-8")).get("lugares", []) if ruta.exists() else []


def entrada_de(nombre: str) -> dict:
    """Entrada fija del conector que no cabe en `parametros` (objetos y listas: p. ej. `proxyConfiguration`),
    en `config/apify/<nombre>.json`, clave `entrada`."""
    ruta = RUTA / f"{nombre}.json"
    return json.loads(ruta.read_text(encoding="utf-8")).get("entrada", {}) if ruta.exists() else {}


def _error_de(item: dict) -> str | None:
    for clave in ("error", "errorMessage", "error_message"):
        if item.get(clave):
            return str(item[clave])
    return None


class Apify(Conector):
    name = "apify"
    reintentos_max = 0  # cada ejecución es de pago: no se repite sola (T71)

    def _destino(self) -> str:
        partes = urlsplit(self.trabajo.fuente.url)
        fijado = _CONECTOR.match(partes.path) and not partes.query
        if (partes.scheme, partes.netloc) != ("https", HOST) or not fijado:
            raise self.parte.parar("la fuente no apunta a un conector de Apify fijado por nombre")
        return self.trabajo.fuente.url

    def _tope(self, clave: str, defecto: float | None = None) -> float | None:
        valor = self.trabajo.parametros.get(clave, defecto)
        return float(valor) if valor not in (None, "") else None

    async def _leer(self) -> None:
        t = self.trabajo
        base = self._destino()
        p = t.parametros
        tope = int(min(self._tope("tope_resultados", MAX_RESULTADOS), MAX_RESULTADOS))
        tope_usd, tope_pasada = self._tope("tope_usd"), self._tope("tope_pasada_usd")
        precio, inicio = self._tope("precio_oferta_usd", 0.0), self._tope("inicio_usd", INICIO_USD)
        entrada = {**entrada_de(t.fuente.nombre), **{k: v for k, v in p.items() if k not in _RESERVADAS}}
        if "campo_fecha" in p and "valor_fecha" in p:
            entrada[p["campo_fecha"]] = p["valor_fecha"]
        lugares = lugares_de(t.fuente.nombre) if "campo_lugar" in p else []
        consumidas, gastado = 0, 0.0
        vacios: list[str] = []
        leidos = 0
        try:
            for lugar in lugares or [None]:
                if consumidas >= t.limite or self.sin_tiempo():
                    return
                if tope_pasada is not None and gastado >= tope_pasada:
                    log.warning("tope de la pasada alcanzado (%.3f USD estimados): no se lanza otra", gastado)
                    self.parte.cortada = True
                    return
                maximo = int(min(tope, t.limite - consumidas))
                cuerpo = dict(entrada)
                if lugar is not None:
                    cuerpo[p["campo_lugar"]] = [lugar] if p.get("lugar_en_lista") else lugar
                if "campo_tope" in p:
                    cuerpo[p["campo_tope"]] = maximo
                consulta = f"?maxItems={maximo}"
                if tope_usd is not None:
                    consulta += f"&maxTotalChargeUsd={tope_usd:g}"
                self.url_autorizada = base + consulta  # API de pago con la clave de Horma: sin su robots.txt
                r = await self.pedir(base + consulta, metodo="POST", cuerpo=json.dumps(cuerpo),
                                     cabeceras={**t.cabeceras, "Content-Type": "application/json"},
                                     espera=ESPERA_S)
                items = self._items(r, lugar)
                leidos += 1
                if not items:  # un captcha puede llegar así, sin error (T71)
                    vacios.append(lugar or "la búsqueda")
                    if leidos == len(vacios) == VACIOS_SEGUIDOS:
                        return
                gastado += inicio + len(items) * precio
                if len(items) >= maximo:
                    self.parte.llenas.append(lugar or "")
                for item in items:
                    if (motivo := self._error(item)):
                        log.warning("Apify: resultado con error en %s: %s",
                                    lugar or "la búsqueda", motivo[:120])
                        continue
                    self.emitir(item, t.fuente.mapeo)
                    consumidas += 1
        finally:  # al final: con `motivo` puesto, los demás lugares ya no se pedirían
            self._anotar_vacios(vacios, leidos)

    def _anotar_vacios(self, vacios: list[str], leidos: int) -> None:
        """Todos vacíos: posible bloqueo (un captcha llega así). Solo algunos: puede no haber nada nuevo."""
        if not vacios:
            return
        donde = ", ".join(vacios)
        if len(vacios) < leidos:
            self.parte.vacias = vacios
            log.warning("Apify: lista vacía en %s", donde)
        elif self.parte.motivo is None:
            self.parte.motivo = f"Apify: lista vacía en {donde}: posible bloqueo"
            log.warning("%s", self.parte.motivo)

    def _items(self, r, lugar) -> list[dict]:
        if r.status == 402:  # sin saldo o tope de coste de la cuenta: no es un bloqueo de la fuente
            raise self.parte.parar("Apify responde 402: sin saldo o tope de coste alcanzado")
        if r.status in (401, 408) or r.status >= 400:
            raise self.parte.parar(f"Apify responde {r.status}")
        try:
            datos = json.loads(r.body)
        except ValueError:
            motivo = bloqueo(r.body.decode("utf-8", errors="replace")) or "respuesta irreconocible"
            raise decir_no(self, f"Apify: {motivo}") from None
        if not isinstance(datos, list):
            raise self.parte.parar("Apify: la respuesta no es una lista de ofertas")
        return [x for x in datos if isinstance(x, dict)]

    def _error(self, item: dict) -> str | None:
        """Un resultado con error. Si dice que hay bloqueo o captcha, la fuente se para (D-137)."""
        if (motivo := _error_de(item)) is None:
            return None
        if _BLOQUEO.search(motivo):
            raise decir_no(self, f"Apify informa de un bloqueo: {motivo[:120]}")
        return motivo
