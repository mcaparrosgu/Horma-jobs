"""`/_portal-prueba/…`: las páginas del portal de mentira. Con otro modo que no sea prueba, no existen."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from horma.config import ajustes
from horma.web import portal_prueba


def solo_en_prueba() -> None:
    if ajustes().horma_envio_modo != "prueba":
        raise HTTPException(404)


router = APIRouter(prefix="/_portal-prueba", include_in_schema=False, dependencies=[Depends(solo_en_prueba)])


@router.get("/politica", response_class=HTMLResponse)
def politica():
    return "<!doctype html><meta charset='utf-8'><p>Política de privacidad de mentira.</p>"


@router.get("/{variante}", response_class=HTMLResponse)
def formulario(variante: str):
    if variante not in portal_prueba.VARIANTES:
        raise HTTPException(404)
    if variante == "fallo_antes":
        raise HTTPException(503)
    return portal_prueba.pagina(variante)


@router.post("/{variante}", response_class=HTMLResponse)
async def recibir(variante: str, request: Request):
    if variante not in portal_prueba.VARIANTES:
        raise HTTPException(404)
    if variante in ("fallo_antes", "fallo_despues"):
        raise HTTPException(503)
    datos = await request.form()
    textos = [k for k, v in datos.items() if isinstance(v, str)]
    return portal_prueba.gracias(textos, sorted(k for k, v in datos.items() if not isinstance(v, str)))
