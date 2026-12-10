"""`GET /api/uso` (spec 017, RF-17.14 a 17.19): lo que la usuaria ve de su uso, sin importes."""
from fastapi import APIRouter, Depends, Request

from horma.web.auth.sesion import usuaria_actual
from horma.web.services import uso as servicio

router = APIRouter()


@router.get("/api/uso")
def uso(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.uso(request.app.state.engine, usuaria_id)
