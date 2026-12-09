"""Alertas de Indeed, desde el texto plano: un párrafo por oferta que acaba en su enlace (RF-11.36b)."""
import re
from email.message import EmailMessage
from urllib.parse import parse_qs, urlsplit

from horma.tools.alertas.base import LARGO_EXTRACTO, OfertaAlerta, cuerpo, limpiar

_CLIC = re.compile(r"https://es\.indeed\.com/(?:rc|pagead)/clk")
_FECHA = re.compile(r"^(?:hace \d|(?:\w+ )?publicado\b)", re.I)
_SOLICITUD = re.compile(r"^solicitud\b", re.I)


def leer(mensaje: EmailMessage) -> list[OfertaAlerta]:
    ofertas = []
    for parrafo in re.split(r"\n\s*\n", cuerpo(mensaje, "plain")):
        lineas = [linea.strip() for linea in parrafo.splitlines() if linea.strip()]
        if len(lineas) < 3 or not _CLIC.match(lineas[-1]):
            continue
        titulo, segunda, *resto = lineas[:-1]
        empresa, separador, lugar = segunda.rpartition(" - ")
        salario, extracto = "", []
        for linea in resto:
            if not salario and "€" in linea and len(linea) <= 80:
                salario = linea
            elif not _SOLICITUD.match(linea) and not (len(linea) < 40 and _FECHA.match(linea)):
                extracto.append(linea)
        jk = parse_qs(urlsplit(lineas[-1]).query).get("jk", [""])[0]
        jk = jk if re.fullmatch(r"[0-9a-f]{16}", jk) else ""
        ofertas.append(OfertaAlerta(
            "indeed", limpiar(titulo), limpiar(empresa if separador else segunda),
            limpiar(lugar if separador else ""), limpiar(salario),
            limpiar(" ".join(extracto))[:LARGO_EXTRACTO], jk,
            f"https://es.indeed.com/viewjob?jk={jk}" if jk else "",
        ))
    return ofertas
