"""El correo con tus ofertas nuevas (spec 015, RF-15.29 a 15.35): apagado de fábrica y solo con su
consentimiento."""
from sqlalchemy import Engine

from horma.web import legal
from horma.web.db import sesion_de
from horma.web.repositories import contacto as repo_contacto
from horma.web.repositories import envios as repo_envios
from horma.web.repositories import perfiles
from horma.web.services.cuenta import anotar_consentimiento

TIPO = "correo_ofertas"


class SinCorreo(Exception):
    """Sin correo de contacto no hay a dónde enviarlo."""


def estado(engine: Engine, usuaria_id: int) -> dict:
    with sesion_de(engine, usuaria_id) as s:
        frecuencia, _ = perfiles.correo_ofertas(s)
        correo = repo_contacto.ver(s).correo
    return {"frecuencia": frecuencia, "correo": correo,
            "textos": {f: legal.texto_correo_ofertas(f) for f in legal.FRECUENCIAS_CORREO_OFERTAS}}


def fijar(engine: Engine, usuaria_id: int, frecuencia: str) -> None:
    """Encender o cambiar la frecuencia anota el consentimiento con el texto que ve; `nunca` lo retira."""
    with sesion_de(engine, usuaria_id) as s:
        antes, _ = perfiles.correo_ofertas(s)
        if frecuencia == "nunca":
            repo_envios.retirar(s, TIPO)
        else:
            if not repo_contacto.ver(s).correo:
                raise SinCorreo
            if frecuencia != antes:
                repo_envios.retirar(s, TIPO)
                anotar_consentimiento(s, usuaria_id, TIPO, legal.VERSION_CORREO_OFERTAS,
                                      legal.texto_correo_ofertas(frecuencia))
        perfiles.fijar_correo_ofertas(s, usuaria_id, frecuencia)
