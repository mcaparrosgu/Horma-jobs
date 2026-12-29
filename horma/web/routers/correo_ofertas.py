"""La baja del correo con tus ofertas nuevas (spec 015, RF-15.33): sin sesión ni CSRF, la autoriza la
firma del enlace. El `POST` es el de un clic de los buzones; abrir la dirección solo lleva
a la página, que lo hace."""
import re

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from horma.web.services import correo_ofertas as servicio

router = APIRouter(prefix="/api/correo-ofertas")
NO_VALE = "Este enlace ya no vale."
FICHA = Query(max_length=400)


@router.get("/baja")
def abrir(t: str = FICHA) -> RedirectResponse:
    if not re.fullmatch(r"[\w=-]+", t):
        raise HTTPException(status_code=400, detail=NO_VALE)
    return RedirectResponse(f"/aviso#ofertas={t}", status_code=303)


@router.post("/baja")
def baja(request: Request, t: str = FICHA) -> dict:
    try:
        servicio.dar_de_baja(request.app.state.engine, t)
    except servicio.FichaNoValida:
        raise HTTPException(status_code=400, detail=NO_VALE) from None
    return {"mensaje": servicio.BAJA_HECHA}
