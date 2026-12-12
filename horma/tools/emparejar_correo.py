"""¿A qué envío suyo contesta un correo? Por código: empresa, puesto y remitente (RF-11.19). Ante la duda,
ninguno: la copia le llega igual."""
import re
from dataclasses import dataclass

from horma.tools.normalizar import normalizar_pregunta
from horma.tools.regla_envio import empresa_norm


@dataclass(frozen=True)
class Enviado:
    envio_id: int
    empresa: str | None
    puesto: str | None


def _dice(texto: str, frase: str) -> bool:
    return bool(frase) and re.search(rf"\b{re.escape(frase)}\b", texto) is not None


def emparejar(envios: list[Enviado], *, remitente: str, nombre: str, asunto: str, cuerpo: str) -> int | None:
    """`envios`, del más reciente al más antiguo."""
    cabecera = normalizar_pregunta(f"{nombre} {asunto}")
    todo = f"{cabecera} {normalizar_pregunta(cuerpo)}"
    dominio = [normalizar_pregunta(p).replace(" ", "")
               for p in remitente.rpartition("@")[2].split(".")[:-1]]
    casan, nombran_puesto = [], []
    for e in envios:
        empresa = normalizar_pregunta(empresa_norm(e.empresa) if e.empresa else "")
        if not empresa:
            continue
        junto = empresa.replace(" ", "")
        puesto = _dice(todo, normalizar_pregunta(e.puesto or ""))
        de_ella = _dice(cabecera, empresa) or (len(junto) >= 4 and any(junto in d for d in dominio))
        if de_ella or (puesto and _dice(todo, empresa)):
            casan.append(e)
            if puesto:
                nombran_puesto.append(e)
    if len(casan) == 1:
        return casan[0].envio_id
    if nombran_puesto and len({normalizar_pregunta(e.puesto or "") for e in nombran_puesto}) == 1:
        return nombran_puesto[0].envio_id
    return None
