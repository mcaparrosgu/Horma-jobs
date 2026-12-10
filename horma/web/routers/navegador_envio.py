"""Rutas del contenedor `navegador-envio` (spec 011, RF-11.35d): solo con una clave de alcance `envio`."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from horma.web.auth import claves
from horma.web.services import pasos_navegador as servicio


def clave_de_envio(request: Request) -> None:
    claves.clave_valida(request, {"envio"})


router = APIRouter(prefix="/api/navegador-envio/pasos", dependencies=[Depends(clave_de_envio)])


class Resultado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    html: str | None = Field(default=None, max_length=500_000)
    captcha: bool = False
    captura: str | None = Field(default=None, max_length=6_000_000, description="PNG en base64.")
    fallo: str | None = Field(default=None, max_length=200)


def _hecho(ok: bool) -> Response:
    if not ok:
        raise HTTPException(status_code=409, detail="Ese paso ya no está pendiente.")
    return Response(status_code=204)


@router.post("")
def reclamar(request: Request):
    trabajo = servicio.reclamar(request.app.state.engine)
    return trabajo if trabajo else Response(status_code=204)


@router.get("/{envio_id}/{paso_id}")
def estado(envio_id: int, paso_id: str, request: Request):
    return {"estado": servicio.estado(request.app.state.engine, envio_id, paso_id)}


@router.post("/{envio_id}/{paso_id}/listo", status_code=204)
def listo(envio_id: int, paso_id: str, request: Request):
    return _hecho(servicio.cambiar(request.app.state.engine, envio_id, paso_id, "reclamado", "listo"))


@router.post("/{envio_id}/{paso_id}/resultado", status_code=204)
def resultado(envio_id: int, paso_id: str, datos: Resultado, request: Request):
    return _hecho(servicio.cambiar(request.app.state.engine, envio_id, paso_id, "reclamado|pulsa", "hecho",
                                   datos.model_dump(exclude_defaults=True)))
