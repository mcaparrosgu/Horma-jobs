"""Pantalla de costes y errores, solo para administradoras (RF-4.7)."""
from datetime import date
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from horma.web.auth.sesion import exigir_admin, exigir_admin_con_csrf, usuaria_actual
from horma.web.services import avisame, cobro, pases, topes
from horma.web.services import costes as servicio

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"


@router.get("/costes", include_in_schema=False, dependencies=[Depends(exigir_admin)])
def pagina():
    return FileResponse(ESTATICOS / "costes.html")


@router.get("/api/costes", dependencies=[Depends(exigir_admin)])
def resumen(request: Request):
    return servicio.resumen(request.app.state.engine)


@router.get("/api/costes/trazas", dependencies=[Depends(exigir_admin)])
def trazas(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """RF-17.56: las candidaturas propias del administrador que tienen traza."""
    return {"candidaturas": servicio.trazas(request.app.state.engine, usuaria_id)}


@router.get("/api/costes/trazas/{candidatura_id}", dependencies=[Depends(exigir_admin)])
def traza(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """RF-17.57: solo la de una candidatura suya; otra o una sin traza, 404."""
    datos = servicio.traza(request.app.state.engine, usuaria_id, candidatura_id)
    if datos is None:
        raise HTTPException(status_code=404, detail="No hay traza de esa candidatura.")
    return datos


@router.post("/api/costes/avisar-venta", status_code=202, dependencies=[Depends(exigir_admin_con_csrf)])
def avisar_venta(request: Request, tareas: BackgroundTasks):
    """«Avisar a quien lo pidió» (spec 021, RF-21.54). Responde ya y envía detrás: pueden ser cientos."""
    if not avisame.venta_abierta():
        raise HTTPException(status_code=409, detail="Todavía no se vende: el cobro no está en real.")
    n = avisame.cuantos_por_avisar(request.app.state.engine)
    tareas.add_task(avisame.avisar_venta, request.app.state.engine)
    return {"a_enviar": n}


class Plan(BaseModel):
    candidaturas_periodo: int | None = Field(default=None, ge=0, le=10_000)
    tope_periodo_usd: float | None = Field(default=None, ge=0, le=10_000)
    tope_dia_usd: float | None = Field(default=None, ge=0, le=10_000)
    tope_dia_paquete_usd: float | None = Field(default=None, ge=0, le=10_000)
    puntuar_dia_usd: float | None = Field(default=None, ge=0, le=10_000)


class Ajustes(BaseModel):
    pase_dias: int | None = Field(default=None, ge=1, le=3650)
    paquete_candidaturas: int | None = Field(default=None, ge=1, le=10_000)
    paquete_usd: float | None = Field(default=None, ge=0, le=10_000)
    gratuito_puntuar: int | None = Field(default=None, ge=0, le=1_000)


NO_PLAN = "No existe ese plan."


@router.put("/api/costes/planes/{clave}", status_code=204, dependencies=[Depends(exigir_admin_con_csrf)])
def guardar_plan(clave: str, datos: Plan, request: Request):
    if not topes.guardar_plan(request.app.state.engine, clave, datos.model_dump(exclude_none=True)):
        raise HTTPException(status_code=404, detail=NO_PLAN)
    return Response(status_code=204)


@router.post("/api/costes/planes/{clave}/fabrica", status_code=204,
             dependencies=[Depends(exigir_admin_con_csrf)])
def plan_de_fabrica(clave: str, request: Request):
    if not topes.plan_de_fabrica(request.app.state.engine, clave):
        raise HTTPException(status_code=404, detail=NO_PLAN)
    return Response(status_code=204)


@router.put("/api/costes/ajustes", status_code=204, dependencies=[Depends(exigir_admin_con_csrf)])
def guardar_ajustes(datos: Ajustes, request: Request):
    topes.guardar_ajustes(request.app.state.engine, datos.model_dump(exclude_none=True))
    return Response(status_code=204)


@router.post("/api/costes/ajustes/fabrica", status_code=204, dependencies=[Depends(exigir_admin_con_csrf)])
def ajustes_de_fabrica(request: Request):
    topes.ajustes_de_fabrica(request.app.state.engine)
    return Response(status_code=204)


class Precios(BaseModel):
    """En céntimos y con IVA. Stripe no cobra menos de 0,50 €."""
    precio_pase_cent: int | None = Field(default=None, ge=50, le=100_000)
    precio_paquete_cent: int | None = Field(default=None, ge=50, le=100_000)


@router.get("/api/costes/precios", dependencies=[Depends(exigir_admin)])
def precios(request: Request):
    return cobro.precios(request.app.state.engine)


@router.put("/api/costes/precios", status_code=204, dependencies=[Depends(exigir_admin_con_csrf)])
def guardar_precios(datos: Precios, request: Request):
    cobro.guardar_precios(request.app.state.engine, datos.model_dump(exclude_none=True))
    return Response(status_code=204)


@router.post("/api/costes/precios/fabrica", status_code=204, dependencies=[Depends(exigir_admin_con_csrf)])
def precios_de_fabrica(request: Request):
    cobro.precios_de_fabrica(request.app.state.engine)
    return Response(status_code=204)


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
