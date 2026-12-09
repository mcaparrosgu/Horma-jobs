"""Alertas de InfoJobs, desde el HTML: título enlazado, empresa y «lugar | … | sueldo». Sus enlaces son un
redireccionador opaco: la oferta entra sin enlace ni identificador (RF-11.36c)."""
from email.message import EmailMessage

from horma.tools.alertas.base import OfertaAlerta, cuerpo, eventos_html, limpiar


def leer(mensaje: EmailMessage) -> list[OfertaAlerta]:
    eventos = eventos_html(cuerpo(mensaje, "html"))
    ofertas = []
    for i, (tipo, destino, titulo) in enumerate(eventos[:-3]):
        (t1, _, empresa), (t2, _, detalle), (t3, _, resto) = eventos[i + 1:i + 4]
        if not (tipo == "a" and "link.push.infojobs.net" in destino and titulo and t1 == t2 == "t"
                and "|" in detalle and t3 == "a" and not resto):
            continue
        partes = [p.strip() for p in detalle.split("|")]
        salario = next((p for p in partes[1:] if "€" in p), "")
        ofertas.append(OfertaAlerta(
            "infojobs", limpiar(titulo), limpiar(empresa), limpiar(partes[0]), limpiar(salario)))
    return ofertas
