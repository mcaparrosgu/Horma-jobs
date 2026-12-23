"""Un único fichero XML con todas las ofertas: Workable (fichero global) y Feina Activa."""
import io
import xml.etree.ElementTree as ET
from collections.abc import Iterator

from horma.ingesta.conectores.base import Conector, sin_espacio
from horma.tools import lugar

MAPEO = {"id": "id", "titulo": "titulo", "empresa": "empresa", "ubicacion": "ubicacion", "pais": "pais",
         "fecha": "fecha", "url": "url", "remoto": "remoto", "caduca": "caduca", "descripcion": "descripcion"}
ESPERA_FICHERO = 600  # segundos: el fichero global de Workable es grande


class FicheroXml(Conector):
    etiqueta = ""  # el elemento de una oferta

    def traducir(self, d: dict) -> dict:
        raise NotImplementedError

    def _elementos(self, cuerpo: bytes) -> Iterator[dict]:
        raiz = None
        for suceso, el in ET.iterparse(io.BytesIO(cuerpo), events=("start", "end")):
            if suceso == "start":
                raiz = el if raiz is None else raiz
            elif sin_espacio(el.tag) == self.etiqueta:
                yield {**el.attrib, **{sin_espacio(h.tag): (h.text or "").strip() for h in el}}
                raiz.clear()

    async def _leer(self) -> None:
        t = self.trabajo
        r = await self.pedir(t.fuente.url, espera=ESPERA_FICHERO)
        self.exigir_200(r)
        de_espana = []
        try:
            for d in self._elementos(r.body):
                o = self.traducir(d)
                # Lo de otro país no se monta ni se limpia: en el fichero global son casi todas.
                if o.get("pais") and not lugar.reconocer(o.get("ubicacion"), o["pais"]).espana:
                    self.parte.fuera += 1
                    continue
                # Solo lo que mira el mapa de datos de la fuente (RF-14.37), no la oferta entera.
                de_espana.append((o, {k: d.get(k) for k in ("jobtype", "remote")}))
        except ET.ParseError:
            raise self.parte.parar(f"{t.fuente.nombre}: el XML no es válido (esquema irreconocible)",
                                   no_apta=True) from None
        # El fichero empieza por las viejas: con un límite se leen antes las más recientes.
        de_espana.sort(key=lambda par: str(par[0].get("fecha") or ""), reverse=True)
        for consumidas, (o, campos) in enumerate(de_espana):
            if consumidas >= t.limite or self.sin_tiempo():
                return
            self.emitir(o, MAPEO, campos)
        self.parte.completa = True


class Workable(FicheroXml):
    name = "workable"
    etiqueta = "job"

    def traducir(self, d: dict) -> dict:
        return {"id": d.get("referencenumber") or d.get("url"), "titulo": d.get("title"),
                "empresa": d.get("company"),
                "ubicacion": ", ".join(x for x in (d.get("city"), d.get("state"), d.get("country")) if x),
                "pais": d.get("country"), "fecha": d.get("date"), "url": d.get("url"),
                "remoto": d.get("remote") == "true" or None, "descripcion": d.get("description")}


class Feina(FicheroXml):
    name = "feina"
    etiqueta = "ad"

    def traducir(self, d: dict) -> dict:
        texto = "\n".join(x for x in (d.get("content"), d.get("requirements")) if x)
        return {"id": d.get("id"), "titulo": d.get("title"), "empresa": d.get("company"),
                "ubicacion": d.get("city") or d.get("region"), "pais": "ES", "fecha": d.get("date"),
                "url": d.get("url"), "descripcion": texto}
