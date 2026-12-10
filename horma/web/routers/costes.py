"""Pantalla de costes y errores, solo para administradoras (RF-4.7)."""
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from horma.web.auth.sesion import exigir_admin, exigir_admin_con_csrf
from horma.web.services import costes as servicio
from horma.web.services import pases

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"


@router.get("/costes", include_in_schema=False, dependencies=[Depends(exigir_admin)])
def pagina():
    return FileResponse(ESTATICOS / "costes.html")


@router.get("/api/costes", dependencies=[Depends(exigir_admin)])
def resumen(request: Request):
    return servicio.resumen(request.app.state.engine)


class CodigoNuevo(BaseModel):
    usos_max: int = Field(default=1, ge=1, le=10_000)   # para una entidad, varios (RF-17.24b)
    caduca_en: date | None = None


@router.get("/api/costes/codigos", dependencies=[Depends(exigir_admin)])
def codigos(request: Request):
    return {"codigos": pases.listar(request.app.state.engine)}


@router.post("/api/costes/codigos", status_code=201, dependencies=[Depends(exigir_admin_con_csrf)])
def crear_codigo(datos: CodigoNuevo, request: Request):
    return {"codigo": pases.crear(request.app.state.engine, datos.usos_max, datos.caduca_en)}


@router.post("/api/costes/codigos/{codigo}/desactivar", status_code=204,
             dependencies=[Depends(exigir_admin_con_csrf)])
def desactivar_codigo(codigo: str, request: Request):
    if not pases.desactivar(request.app.state.engine, codigo):
        raise HTTPException(status_code=404, detail="No existe ese código.")
    return Response(status_code=204)
