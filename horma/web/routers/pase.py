"""«Tengo un código» (spec 017, RF-17.24c). Los crea la administradora en `/api/costes/codigos`."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.limites import limite_codigos
from horma.web.services import pases as servicio
from horma.web.services import presupuesto

router = APIRouter()


class Canje(BaseModel):
    codigo: str = Field(min_length=1, max_length=40)


@router.post("/api/pase/codigo", dependencies=[Depends(exigir_csrf), Depends(limite_codigos)])
def canjear(datos: Canje, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    try:
        return {"mensaje": servicio.canjear(request.app.state.engine, usuaria_id, datos.codigo)}
    except servicio.CodigoNoValido as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    except presupuesto.CuentaCerrada as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
