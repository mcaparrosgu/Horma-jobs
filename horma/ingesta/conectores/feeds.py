"""El feed que da un anunciante con su «sí» (D-203): `feed_xml`, un fichero con todo; `feed_fichas`, un RSS
que solo enlaza y la ficha de cada oferta. Solo se lee lo que dice el mapeo: los campos de contacto no."""
import re
import xml.etree.ElementTree as ET

from parsel import Selector

from horma.ingesta import filtro
from horma.ingesta.conectores.base import sin_espacio
from horma.ingesta.conectores.fichas import Entrada, Fichas, texto_de
from horma.ingesta.conectores.ficheros import FicheroXml


class FeedXml(FicheroXml):
    """`parametros.etiqueta` es el elemento de una oferta; el mapeo, campo de Horma → etiquetas o atributos
    (varias, separadas por comas, se juntan)."""
    name = "feed_xml"

    @property
    def etiqueta(self) -> str:
        return str(self.trabajo.parametros.get("etiqueta", "job"))

    @property
    def url_autorizada(self) -> str:
        return self.trabajo.fuente.url

    def traducir(self, d: dict) -> dict:
        o = {}
        for campo, etiquetas in self.trabajo.fuente.mapeo.items():
            junta = "\n" if campo == "descripcion" else ", "
            o[campo] = junta.join(v for e in etiquetas.split(",") if (v := d.get(e)))
        for campo in ("fecha", "caduca"):  # a ISO: los feeds traen RFC 822 o dd.mm.aaaa
            if o.get(campo):
                valor = o[campo].replace(".", "/") if len(o[campo]) == 10 else o[campo]
                leida = filtro.fecha(valor)
                o[campo] = leida.isoformat() if leida else o[campo]
        if o.get("fecha"):
            o["fecha"] = o["fecha"][:10]
        return o


class FeedFichas(Fichas):
    """Hacesfalta: su RSS no trae el texto de la oferta."""
    name = "feed_fichas"
    acceso_en_ventana = True

    def ficha(self, pagina: str) -> dict | None:
        """Con `JobPosting`, como el resto; sin él (la web lo dejó el 9-dic), los datos de la página."""
        if d := super().ficha(pagina):
            return d
        sel = Selector(pagina)
        cuerpo = sel.xpath("//div[@id='cuerpo-detalle']")
        titulo = texto_de(cuerpo.xpath("./h1"))
        if not titulo:
            return None
        texto = [t.strip() for t in cuerpo.xpath(
            ".//text()[not(ancestor::*[self::script or self::style or self::button or self::form"
            " or contains(@class, 'caja-resumen') or contains(@class, 'modal')])]").getall() if t.strip()]
        if any("ya se ha cubierto" in t for t in texto):
            return {"retirada": True}

        def resumen(etiqueta: str) -> str:
            return texto_de(sel.xpath(
                f"//div[span[normalize-space()='{etiqueta}']]/following-sibling::div[1]"))

        limite = re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", resumen("Fecha límite Inscripción"))
        return {"titulo": titulo, "empresa": texto_de(sel.xpath("//a[contains(@id, 'aOng')]")),
                "ubicacion": resumen("Provincia"), "pais": resumen("País"),
                "caduca": f"{limite[3]}-{limite[2]}-{limite[1]}" if limite else None,
                "descripcion": "".join(f"<p>{t}</p>" for t in texto)}

    async def listar(self):
        r = await self.pedir(self.trabajo.fuente.url)
        self.exigir_200(r)
        try:
            raiz = ET.fromstring(r.body)
        except ET.ParseError:
            raise self.parte.parar(f"{self.trabajo.fuente.nombre}: el XML no es válido (esquema "
                                   "irreconocible)", no_apta=True) from None
        entradas = []
        for item in raiz.iter("item"):
            d = {sin_espacio(h.tag): (h.text or "").strip() for h in item}
            if d.get("link", "").startswith("https://"):
                entradas.append(Entrada(d["link"], id=d.get("id", "")))
        return entradas, True
