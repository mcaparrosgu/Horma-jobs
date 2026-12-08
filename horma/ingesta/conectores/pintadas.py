"""SAE y Castilla-La Mancha (D-157, RF-14.24): listados que solo existen pintados y cuyas filas no enlazan.

Se pasa de página y se pulsa cada fila nueva; la URL de la ficha, con su id, sale al abrirla. Como la fila no
dice el id, se recuerda por su texto (`estado["filas"]`). Se lee la página pintada, nunca la API interna."""
import asyncio
import logging
import re
from datetime import UTC, datetime, timedelta

from parsel import Selector
from protego import Protego
from w3lib.url import add_or_replace_parameter

from horma.ingesta import navegador
from horma.ingesta.conectores.fichas import (
    GUARDAR_CADA,
    MAPEO,
    NO_REPETIR,
    PAGINAS,
    Entrada,
    Fichas,
    texto_de,
)
from horma.ingesta.middlewares import AGENTE, AGENTES_IA, bloqueo

log = logging.getLogger("horma.ingesta")
PASO_S = 240  # tope de cada gesto del navegador: una pestaña colgada no contesta nunca


class Colgada(Exception):
    pass


async def _paso(gesto):
    try:
        return await asyncio.wait_for(gesto, PASO_S)
    except TimeoutError as e:
        raise Colgada from e


class Pintadas(Fichas):
    FILA = VER = SIGUIENTE = FICHA = ""
    FICHAS_POR_PASADA: int | None = None  # tope propio: la pasada se corta y el programador la retoma
    ID: re.Pattern

    def filas(self, pagina: str) -> list[str]:
        """El texto que identifica cada fila del listado."""
        raise NotImplementedError

    def hay_siguiente(self, pagina: str) -> bool:
        raise NotImplementedError

    def url_pagina(self, n: int) -> str | None:
        """La URL que abre la página `n`; None si la web no la admite y hay que empezar por la primera."""
        return None

    def mirar(self, web, pagina: str, donde: str) -> str:
        """RT-17: ante un 403 o un captcha se para; no se insiste ni se cambia de identidad."""
        if motivo := (web.bloqueo or bloqueo(pagina)):
            raise self.parte.parar(f"{donde} → {motivo}", no_apta=motivo not in ("429", "503"))
        return pagina

    async def reglas(self) -> Protego:
        """El listado pasa por Scrapy (`robots.txt`, ritmo, 403); las fichas las abre el navegador, así que
        sus reglas se miran aquí."""
        url = self.trabajo.fuente.url
        self.exigir_200(await self.pedir(url))
        r = await self.pedir("/".join(url.split("/")[:3]) + "/robots.txt")
        return Protego.parse(r.body.decode("utf-8", errors="replace") if r.status == 200 else "")

    async def _leer(self) -> None:
        t = self.trabajo
        reglas = await self.reglas()
        estado = t.estado
        conocidas_filas = {k: list(v) for k, v in (estado.get("filas") or {}).items()}
        descartadas = dict(estado.get("descartadas") or {})
        desde = estado.get("pagina") or 1
        n = desde if self.url_pagina(desde) else 1
        ciclo = dict.fromkeys(estado.get("ciclo") or [] if n > 1 else [])
        veces: dict[str, int] = {}
        pedidas = 0
        entero = False

        def visto(ident):
            self.visto(ident)
            ciclo[ident] = None

        def guardar():
            if entero:  # fuera lo que ya no está en el listado
                filas = {k: v for k, v in conocidas_filas.items() if any(i in ciclo for i in v)}
                t.al_pagina({"filas": filas,
                             "descartadas": {k: v for k, v in descartadas.items() if k in ciclo}})
                return
            resto = {"pagina": n, "ciclo": list(ciclo)} if self.url_pagina(n) and n > 1 else {}
            t.al_pagina({"filas": conocidas_filas, "descartadas": descartadas, **resto})

        try:
            async with navegador.abrir(getattr(self, "excluidos", []), t.fuente.pausa_s) as web:
                url = self.url_pagina(n) if n > 1 else t.fuente.url
                pagina = self.mirar(web, await _paso(web.ir(url, self.FILA)), url)
                while n < PAGINAS:
                    filas = self.filas(pagina)
                    if not filas:
                        if n > 1:
                            n = 1  # el listado ha encogido: la próxima, desde el principio
                            self.parte.cortada = True
                            return
                        raise self.parte.parar(f"{url} → no se pintó ninguna oferta")
                    for i, fila in enumerate(filas):
                        j = veces.get(fila, 0)
                        veces[fila] = j + 1
                        ids = conocidas_filas.setdefault(fila, [])
                        if j < len(ids):
                            ident = ids[j]
                            visto(ident)
                            if ident in descartadas:
                                continue
                            if ident in t.conocidas:
                                t.al_leer(None)
                                continue
                        if pedidas >= min(t.limite, self.FICHAS_POR_PASADA or t.limite) or self.sin_tiempo():
                            self.parte.cortada = True
                            return
                        ficha = self.mirar(web, await _paso(web.pulsar(self.VER, i, self.FICHA)), "ficha")
                        pedidas += 1
                        destino = web.url
                        for agente in (AGENTE, *AGENTES_IA):
                            if not reglas.can_fetch(destino, agente):
                                raise self.parte.parar(f"robots.txt veta las fichas ({agente})", no_apta=True)
                        encontrado = self.ID.search(destino)
                        datos = self.ficha(ficha)
                        if encontrado and datos:
                            ident = encontrado[1]
                            visto(ident)
                            ids[j:j + 1] = [ident]
                            completa = self.completar(Entrada(destino, id=ident), datos)
                            if self.emitir(completa, MAPEO) in NO_REPETIR:
                                descartadas[ident] = ""
                        else:
                            log.warning("ficha no leída: %s", destino)
                        if pedidas % GUARDAR_CADA == 0:
                            guardar()
                        pagina = self.mirar(web, await _paso(web.volver(self.FILA)), url)
                        if self.filas(pagina) != filas:  # se movió el listado: no pulsar a ciegas
                            self.parte.cortada = True
                            return
                    if not self.hay_siguiente(pagina):
                        entero = True
                        break
                    if self.sin_tiempo():
                        self.parte.cortada = True
                        return
                    # Con URL propia, cada página se carga de cero: la pestaña de SAE se cuelga tras diez
                    # idas y vueltas.
                    if siguiente := self.url_pagina(n + 1):
                        url = siguiente
                        pagina = self.mirar(web, await _paso(web.ir(url, self.FILA)), url)
                    else:
                        pagina = self.mirar(web, await _paso(web.pulsar(self.SIGUIENTE, 0, self.FILA)), url)
                    if self.filas(pagina) == filas:  # ¿sin repintar aún? una espera más
                        pagina = self.mirar(web, await _paso(web.releer(self.FILA)), url)
                    if self.filas(pagina) == filas:
                        raise self.parte.parar(f"{url} → la página {n + 1} no avanza")
                    n += 1
                if entero:
                    for ident in ciclo:  # lo visto en las pasadas anteriores del mismo recorrido
                        self.visto(ident)
                    self.parte.completa = True
        except Colgada:
            if not pedidas:  # sin avanzar nada: error, para no repetir el cuelgue sin fin
                raise self.parte.parar(f"{url} → la pestaña se colgó sin leer ninguna ficha") from None
            log.warning("la pestaña se colgó; la pasada se corta y retoma después")
            self.parte.cortada = True
        finally:
            guardar()


def _lineas(selector, css: str) -> str:
    return " ".join(texto_de(e) for e in selector.css(css))


def _despues(texto: str, etiqueta: str) -> str:
    m = re.search(etiqueta + r"\D{0,10}(\d\d)/(\d\d)/(\d{4})", texto)
    return f"{m[3]}-{m[2]}-{m[1]}" if m else ""


class Sae(Pintadas):
    name = "sae"
    FICHAS_POR_PASADA = 12  # la pestaña se cuelga hacia las 20 fichas (10-14 min); con 12 va sobrada
    FILA = "app-card-offer"
    VER = "app-card-offer #moreInfo"
    SIGUIENTE = "nav.custom-pagination button[aria-label='Siguiente']"
    FICHA = "app-basic-info-and-job-description"
    ID = re.compile(r"ofertaId=([\w-]+)")
    SECCIONES = (("app-basic-info-and-job-description", ""), ("app-functions-tasks", "Funciones y tareas"),
                 ("app-working-conditions", "Condiciones laborales"), ("app-requirements", "Requisitos"))

    def filas(self, pagina):
        # Sin las vacantes: cambian sin que cambie la oferta.
        return [" | ".join(_lineas(c, css) for css in ("p.nombreOferta", "#localizacion p", "#badges span",
                                                        "#rowSalario p"))
                + " | " + _despues(texto_de(c), "Publicada el")
                for c in Selector(text=pagina).css("app-card-offer")]

    def hay_siguiente(self, pagina):
        boton = Selector(text=pagina).css(self.SIGUIENTE)
        return bool(boton) and "disabled" not in boton[0].attrib

    def url_pagina(self, n):
        url = add_or_replace_parameter(self.trabajo.fuente.url, "currentPage", str(n))
        return add_or_replace_parameter(add_or_replace_parameter(url, "pageSize", "10"), "ordenarPor", "1")

    def completar(self, e, datos):
        return super().completar(Entrada(e.url.split("&")[0], id=e.id), datos)

    def ficha(self, pagina):
        arbol = Selector(text=pagina)
        titulos = [t for h in arbol.css("h1") if (t := texto_de(h))]
        secciones = [(s, rotulo) for css, rotulo in self.SECCIONES for s in arbol.css(css)[:1]]
        if not titulos or not secciones:
            return None
        basicos = texto_de(secciones[0][0])
        sitio = arbol.css("div.textUbicaciones")[:1]
        return {"titulo": titulos[0],
                "ubicacion": " ".join(texto_de(sitio[0]).split(" , ")).replace(" ,", "") if sitio else "",
                "fecha": _despues(basicos, "Fecha de publicación"),
                "caduca": f"{c}T23:59:59" if (c := _despues(basicos, "Fecha fin de inscripción")) else "",
                "descripcion": "".join(f"<h3>{rotulo}</h3>{s.get()}" for s, rotulo in secciones)}


class CastillaLaMancha(Pintadas):
    name = "clm"
    FILA = "tbody tr.table-element-row"
    VER = "tbody tr.table-element-row button:has-text('Ver oferta')"
    SIGUIENTE = "mat-paginator button.mat-mdc-paginator-navigation-next"
    FICHA = "app-common-detalle-oferta"
    ID = re.compile(r"detalle;id=(\d+)")

    def filas(self, pagina):
        arbol = Selector(text=pagina)
        arbol.css("mat-icon").drop()
        return [" | ".join(texto_de(td) for td in tr.css("td[data-label]"))
                for tr in arbol.css("tr.table-element-row")]

    def hay_siguiente(self, pagina):
        boton = Selector(text=pagina).css(self.SIGUIENTE)
        return bool(boton) and boton[0].attrib.get("aria-disabled") != "true"

    def ficha(self, pagina):
        arbol = Selector(text=pagina)
        # La columna de la oferta; la otra lleva los datos de contacto de la oficina.
        cuerpo = arbol.css("app-common-detalle-oferta [fxflex='70']")[:1]
        titulo = texto_de(arbol.css("h1.title, h1")[:1])
        if not cuerpo or not titulo:
            return None
        cuerpo = cuerpo[0]
        publicada = texto_de(cuerpo.css(".publication-text")[:1])
        cuerpo.css("mat-icon, .material-symbols-outlined, .views-count, .publication-row").drop()
        sitio = cuerpo.xpath(".//span[normalize-space()='Ubicación']/following-sibling::span[1]")
        return {"titulo": titulo, "ubicacion": texto_de(sitio[:1]), "fecha": _hace(publicada),
                "descripcion": cuerpo.get().replace("</span>", "</span> ")}


def _hace(texto: str) -> str:
    """«hace 4 días» → fecha. Si dice otra cosa, sin fecha: no se inventa."""
    if texto in ("hoy", "ayer"):
        dias = int(texto == "ayer")
    elif m := re.fullmatch(r"hace (\d+) días?", texto):
        dias = int(m[1])
    else:
        return ""
    return f"{datetime.now(UTC) - timedelta(days=dias):%Y-%m-%d}"
