"""«Avísame» (spec 021): sin sesión. Apagado, 404, salvo la baja, que vale siempre (RF-21.48); las que cambian
algo, solo desde la propia web."""
import re
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from horma.config import ajustes
from horma.web.legal import AVISAME
from horma.web.limites import limitar
from horma.web.services import avisame as servicio

SIN_SITIO = "Ahora mismo no podemos apuntarte. Prueba mañana."


def _encendido() -> None:
    if not ajustes().horma_avisame:
        raise HTTPException(status_code=404, detail="No encontrado")


def _mismo_origen(request: Request) -> None:
    """RF-21.56: el navegador manda `Origin` en todo POST; sin él o con otro, fuera."""
    origen = urlsplit(request.headers.get("origin", "")).netloc
    sitio = request.headers.get("sec-fetch-site", "same-origin")
    if not origen or origen != request.headers.get("host") or sitio not in ("same-origin", "none"):
        raise HTTPException(status_code=403, detail="Origen no permitido")


router = APIRouter(prefix="/api/avisame")
ENCENDIDO = [Depends(_encendido)]
PROPIO = [Depends(_mismo_origen)]
limite_peticiones = limitar("avisame_ip", lambda a: 5, "ip", ventana=3600,
                            mensaje="Has hecho demasiadas peticiones. Prueba dentro de un rato.")
Plan = Literal["pase", "paquete"]


class Clic(BaseModel):
    plan: Plan


class Peticion(BaseModel):
    correo: str = Field(max_length=254)
    plan: Plan
    consentimiento: Literal[True]

    @field_validator("correo")
    @classmethod
    def _correo(cls, v: str) -> str:
        v = v.strip()
        if not re.fullmatch(r"[^@\s<>,;\"]+@[^@\s<>,;\"]+\.[^@\s<>,;\"]+", v):
            raise ValueError("Ese correo no parece válido")
        return v


class Ficha(BaseModel):
    token: str = Field(max_length=2000)


@router.get("", dependencies=ENCENDIDO)
def texto() -> dict:
    """Lo que la portada enseña junto a la casilla: el mismo texto y versión que se guardan."""
    return AVISAME


@router.post("/clic", status_code=204, dependencies=[*ENCENDIDO, *PROPIO])
def clic(cuerpo: Clic, request: Request) -> Response:
    servicio.contar_clic(request.app.state.engine, cuerpo.plan)
    return Response(status_code=204)


@router.post("", dependencies=[*ENCENDIDO, *PROPIO, Depends(limite_peticiones)])
def pedir(cuerpo: Peticion, request: Request) -> dict:
    try:
        servicio.pedir(request.app.state.engine, cuerpo.correo, cuerpo.plan, request.app.state.limitador)
    except servicio.SinSitio:
        raise HTTPException(status_code=503, detail=SIN_SITIO) from None
    return {"mensaje": "Te hemos enviado un correo. Ábrelo y confirma para que te avisemos."}


def _con_ficha(accion, request: Request, ficha: str) -> None:
    try:
        accion(request.app.state.engine, ficha)
    except servicio.FichaNoValida:
        raise HTTPException(status_code=400, detail="Este enlace ya no vale.") from None


@router.post("/confirmar", dependencies=[*ENCENDIDO, *PROPIO])
def confirmar(cuerpo: Ficha, request: Request) -> dict:
    _con_ficha(servicio.confirmar, request, cuerpo.token)
    return {"mensaje": "Apuntado. Te escribiremos una vez, cuando se pueda comprar."}


@router.post("/baja", dependencies=PROPIO)
def baja(cuerpo: Ficha, request: Request) -> dict:
    _con_ficha(servicio.borrar, request, cuerpo.token)
    return {"mensaje": "Hecho. Hemos borrado tu correo y no te escribiremos."}
