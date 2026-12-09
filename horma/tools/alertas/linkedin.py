"""Alertas de LinkedIn (RF-11.36b). Del texto plano, un bloque por oferta: título, empresa y lugar en
líneas seguidas antes de su enlace. El HTML dice cuáles son esas líneas («Empresa · Lugar (modalidad)»): lo
demás del bloque (saludo, avisos, antiguos alumnos) no se lee."""
import re
from email.message import EmailMessage

from horma.tools.alertas.base import OfertaAlerta, cuerpo, eventos_html, limpiar

_ID = re.compile(r"linkedin\.com/(?:comm/)?jobs/view/(?:[^\s/?]*-)?(\d+)")


def leer(mensaje: EmailMessage) -> list[OfertaAlerta]:
    textos = [texto for _, _, texto in eventos_html(cuerpo(mensaje, "html"))]
    ofertas = []
    for bloque in re.split(r"\n-{5,}\n", cuerpo(mensaje, "plain")):
        lineas = [" ".join(linea.split()) for linea in bloque.splitlines() if linea.strip()]
        fin = next((i for i, linea in enumerate(lineas) if _ID.search(linea)), None)
        if fin is None:
            continue
        numero = _ID.search(lineas[fin])[1]
        for i in range(1, fin - 1):
            patron = re.compile(re.escape(f"{lineas[i]} · {lineas[i + 1]}") + r"( \([^)]*\))?")
            hallado = next((m for t in textos if (m := patron.search(t))), None)
            if hallado:
                ofertas.append(OfertaAlerta(
                    "linkedin", limpiar(lineas[i - 1]), limpiar(lineas[i]),
                    limpiar(lineas[i + 1] + (hallado[1] or "")),
                    salario=next((limpiar(x) for x in lineas[i + 2:fin] if "€" in x), ""),
                    id_externo=numero, enlace=f"https://www.linkedin.com/jobs/view/{numero}/",
                ))
                break
    return ofertas
