"""Mide los lectores de alertas con correos reales de fuera del repo (RF-11.36g). Solo escribe recuentos:
ningún dato de las ofertas ni del correo.

    uv run python scripts/medir_alertas.py <carpeta con .eml>
"""
import email
import re
import sys
from email import policy
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from horma.tools.alertas import LECTORES
from horma.tools.alertas.base import cuerpo, eventos_html

DOMINIOS = {"indeed": "indeed.com", "infojobs": "infojobs.net", "linkedin": "linkedin.com"}
CAMPOS = ("titulo", "empresa", "lugar", "salario", "extracto", "enlace")


def _portal(mensaje) -> str:
    remitente = str(mensaje["From"]).rsplit("@", 1)[-1].strip("> ").lower()
    return next((p for p, d in DOMINIOS.items() if remitente == d or remitente.endswith("." + d)), "")


def _anunciadas(mensaje, portal: str) -> int:
    """Recuento aparte del lector: las ofertas que el HTML del correo enseña."""
    eventos = eventos_html(cuerpo(mensaje, "html"))
    if portal == "infojobs":
        return sum(1 for tipo, _, texto in eventos if tipo == "t" and "|" in texto)
    claves = set()
    for tipo, destino, _ in eventos:
        url = urlsplit(destino)
        visto = re.search(r"/jobs/view/(?:[^/]*-)?(\d+)", url.path)
        if tipo == "a" and portal == "linkedin" and visto:
            claves.add(visto[1])
        elif tipo == "a" and portal == "indeed" and url.path.startswith(("/rc/clk", "/pagead/clk")):
            q = parse_qs(url.query)
            claves.add(q.get("jk", q.get("ad", [destino]))[0])
    return len(claves)


def medir(carpeta: Path) -> dict[str, dict[str, int]]:
    resumen: dict[str, dict[str, int]] = {}
    for fichero in sorted(Path(carpeta).glob("*.eml")):
        with open(fichero, "rb") as f:
            mensaje = email.message_from_binary_file(f, policy=policy.default)
        portal = _portal(mensaje)
        fila = resumen.setdefault(portal or "otro", dict.fromkeys(("correos", "anunciadas", "leidas",
                                                                   *CAMPOS), 0))
        fila["correos"] += 1
        if portal not in LECTORES:
            continue
        ofertas = set(LECTORES[portal](mensaje))
        fila["anunciadas"] += _anunciadas(mensaje, portal)
        fila["leidas"] += len(ofertas)
        for campo in CAMPOS:
            fila[campo] += sum(bool(getattr(o, campo)) for o in ofertas)
    return resumen


def main(argumentos: list[str]) -> None:
    for portal, fila in medir(Path(argumentos[0])).items():
        porcentaje = round(100 * fila["leidas"] / fila["anunciadas"]) if fila["anunciadas"] else 0
        print(portal, f"{porcentaje} %", " ".join(f"{k}={v}" for k, v in fila.items()))


if __name__ == "__main__":
    main(sys.argv[1:])
