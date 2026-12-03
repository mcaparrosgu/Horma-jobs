"""Empleo público (D-141): Junta de Andalucía (API, CC BY 4.0), BOE (API de datos abiertos) y BOA
(dato abierto, CC BY 4.0)."""
import json
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta

from horma.ingesta.conectores.base import Conector
from horma.ingesta.conectores.fichas import Entrada, Fichas

MAPEO = {"id": "id", "titulo": "titulo", "empresa": "empresa", "ubicacion": "ubicacion", "pais": "pais",
         "fecha": "fecha", "url": "url", "caduca": "caduca", "descripcion": "descripcion"}
DETALLE_JUNTA = ("https://www.juntadeandalucia.es/organismos/transparencia/empleo-publico/"
                 "entidades-instrumentales/ofertas-empleo/detalle/{id}.html")
DIAS_BOE = 30  # los plazos de instancias son de unos 20 días hábiles
# Solo lo que abre plazas: fuera listas, nombramientos, traslados entre funcionarios y correcciones.
_CONVOCA = re.compile(r"(?i)convocatoria para proveer (una plaza|varias plazas)|"
                      r"se convocan? .*(proceso selectivo|procesos selectivos|pruebas selectivas|"
                      r"concurso de acceso a plazas)")
_FUERA = re.compile(r"(?i)corrigen? errores|se modifica|libre designación|relación (provisional|definitiva)")


class Andalucia(Conector):
    """Un solo fichero con todas las convocatorias; solo las que siguen «En curso»."""
    name = "andalucia"

    async def _leer(self) -> None:
        r = await self.pedir(self.trabajo.fuente.url, espera=120)
        self.exigir_200(r)
        datos = self.json_de(r)
        if not isinstance(datos, list):
            raise self.parte.parar("andalucía: esquema irreconocible", no_apta=True)
        consumidas = 0
        for d in datos:
            if d.get("announcement_status") != "En curso":
                continue
            if consumidas >= self.trabajo.limite or self.sin_tiempo():
                return
            sitios = d.get("job_location") or [{}]
            provincias = sitios[0].get("field_lugar_provincia") or [{}]
            lugares = (sitios[0].get("locality"), provincias[0].get("provinces"))
            cierre = d.get("deadline_application")
            texto = "".join(f"<p>{d[c]}</p>" for c in (
                "functions", "job_official_degree_requirements", "job_specific_degree_requirements",
                "job_other_requirements", "job_agreement") if d.get(c))
            self.emitir({"id": d.get("id"), "titulo": d.get("job_name"),
                         "empresa": d.get("organization") or "Junta de Andalucía",
                         "ubicacion": ", ".join(x for x in lugares if x), "pais": "ES",
                         "fecha": d.get("publish_date"), "url": DETALLE_JUNTA.format(id=d.get("id")),
                         "caduca": f"{cierre}T23:59:59" if cierre else "", "descripcion": texto}, MAPEO)
            consumidas += 1
        self.parte.completa = True


# BOA: sus títulos son frases enteras; fuera lo que corrige, anula o informa de una convocatoria ya abierta.
_CONVOCA_BOA = re.compile(r"(?i)se convocan? .*(proceso|procedimiento)s? selectivos?|"
                          r"convocatoria para (proveer|cubrir)|convocatoria abierta y permanente|"
                          r"bases y (la )?convocatoria")
_FUERA_BOA = re.compile(r"(?i)correcci[óo]n|rectificaci[óo]n|se modifica|modificaci[óo]n|anula|ampliaci[óo]n|"
                        r"se resuelve|se (publica|hace p[úu]blica) la relaci[óo]n|libre designaci[óo]n")
_BARRA_SUELTA = re.compile(r'\\(?![\\"/bfnrtu])')  # su JSON trae barras sueltas dentro del texto
MAXIMO_BOA = 100  # los que pide la URL (`DOCS=1-100`); en un año hay unos 360


class Boa(Conector):
    """Oposiciones y empleo público del BOA. Solo el título y el enlace: el texto lleva nombres."""
    name = "boa"

    async def _leer(self) -> None:
        hoy = datetime.now(UTC).date()
        url = self.trabajo.fuente.url.format(desde=f"{hoy - timedelta(days=DIAS_BOE):%Y%m%d}",
                                             hasta=f"{hoy:%Y%m%d}")
        r = await self.pedir(url, espera=120)
        self.exigir_200(r)
        try:
            texto = _BARRA_SUELTA.sub(r"\\\\", r.body.decode("cp1252", errors="replace"))
            datos = json.loads(texto, strict=False)
        except json.JSONDecodeError:
            raise self.parte.parar("boa: el JSON no es válido") from None
        for d in datos:
            titulo = d.get("Titulo", "")
            if not _CONVOCA_BOA.search(titulo) or _FUERA_BOA.search(titulo):
                continue
            enlace = re.search(r"https://[^`´\s]+", d.get("UrlPdf", ""))
            self.emitir({"id": d.get("DOCN"), "titulo": titulo, "empresa": d.get("Emisor") or "BOA",
                         "ubicacion": "Aragón", "pais": "ES", "fecha": d.get("FechaPublicacion"),
                         "url": enlace[0] if enlace else "", "descripcion": titulo}, MAPEO)
        self.parte.completa = len(datos) < MAXIMO_BOA


def _items(nodo, departamento=""):
    if isinstance(nodo, dict):
        departamento = nodo.get("nombre", departamento) if "codigo" in nodo else departamento
        if "identificador" in nodo:
            yield departamento, nodo
        for v in nodo.values():
            yield from _items(v, departamento)
    elif isinstance(nodo, list):
        for v in nodo:
            yield from _items(v, departamento)


class Boe(Fichas):
    """El sumario de cada día, sección II.B, y el XML de cada convocatoria."""
    name = "boe"

    async def listar(self):
        base = self.trabajo.fuente.url.rstrip("/")
        hoy = datetime.now(UTC).date()
        entradas: list[Entrada] = []
        for atras in range(DIAS_BOE):
            if self.sin_tiempo():
                return entradas, False
            dia = hoy - timedelta(days=atras)
            r = await self.pedir(f"{base}/{dia:%Y%m%d}")
            if r.status == 404:  # domingo o todavía sin publicar
                continue
            self.exigir_200(r)
            secciones = [s for diario in self.json_de(r)["data"]["sumario"]["diario"]
                         for s in diario["seccion"] if s.get("codigo") == "2B"]
            for departamento, item in _items(secciones):
                titulo = item.get("titulo", "")
                if _CONVOCA.search(titulo) and not _FUERA.search(titulo):
                    entradas.append(Entrada(item["url_xml"], id=item["identificador"], datos={
                        "titulo": titulo, "empresa": departamento, "enlace": item.get("url_html"),
                        "fecha": dia.isoformat()}))
        return entradas, True

    def ficha(self, pagina: str) -> dict | None:
        try:
            texto = ET.fromstring(pagina.encode()).find("texto")
        except ET.ParseError:
            return None
        if texto is None:
            return None
        return {"descripcion": ET.tostring(texto, encoding="unicode", method="html")}

    def completar(self, e: Entrada, datos: dict) -> dict:
        return {**e.datos, **datos, "id": e.clave, "url": e.datos["enlace"] or e.url, "pais": "ES"}
