"""`GET /salud/cola` (spec 018, RF-18.6): lo mira el servicio de aviso externo. Sin sesión, como `/salud`."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from horma.web.services import salud as servicio

router = APIRouter()


@router.get("/salud/cola", include_in_schema=False)
def cola(request: Request):
    if servicio.cola_parada(request.app.state.engine):
        return JSONResponse({"estado": "parada"}, status_code=503)
    return {"estado": "ok"}
