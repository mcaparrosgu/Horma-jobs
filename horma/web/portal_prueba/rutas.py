"""`/_portal-prueba/…`: las páginas del portal de mentira. Con otro modo que no sea prueba, no existen."""
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response

from horma.config import ajustes
from horma.web import portal_prueba
from horma.web.portal_prueba import teamtailor


def solo_en_prueba() -> None:
    if ajustes().horma_envio_modo != "prueba":
        raise HTTPException(404)


router = APIRouter(prefix="/_portal-prueba", include_in_schema=False, dependencies=[Depends(solo_en_prueba)])


def _existe(variante: str, falla: tuple[str, ...]) -> None:
    if variante not in portal_prueba.VARIANTES:
        raise HTTPException(404)
    if variante in falla:
        raise HTTPException(503)


@router.get("/teamtailor/subida.js")
def guion_de_subida():
    return Response(teamtailor.SUBIDA_JS, media_type="text/javascript")


@router.post("/teamtailor/subir")
def subir(archivo: UploadFile):
    """Como en la copia del original: el archivo va aparte y vuelve una dirección. No se guarda nada."""
    return {"url": f"{router.prefix}/teamtailor/archivo/{quote(archivo.filename or 'archivo')}"}


@router.get("/teamtailor/{variante}", response_class=HTMLResponse)
def formulario_teamtailor(variante: str):
    _existe(variante, falla=("fallo_antes",))
    return teamtailor.pagina(variante)


@router.post("/teamtailor/{variante}", response_class=HTMLResponse)
async def recibir_teamtailor(variante: str, request: Request):
    _existe(variante, falla=("fallo_antes", "fallo_despues"))
    datos = await request.form()
    if not datos.get("candidate[resume_remote_url]") or not datos.get("candidate[consent_given]"):
        return teamtailor.incompleta()
    return teamtailor.gracias(list(datos.keys()))


@router.get("/politica", response_class=HTMLResponse)
def politica():
    return "<!doctype html><meta charset='utf-8'><p>Política de privacidad de mentira.</p>"


@router.get("/{variante}", response_class=HTMLResponse)
def formulario(variante: str):
    _existe(variante, falla=("fallo_antes",))
    return portal_prueba.pagina(variante)


@router.post("/{variante}", response_class=HTMLResponse)
async def recibir(variante: str, request: Request):
    _existe(variante, falla=("fallo_antes", "fallo_despues"))
    datos = await request.form()
    textos = [k for k, v in datos.items() if isinstance(v, str)]
    return portal_prueba.gracias(textos, sorted(k for k, v in datos.items() if not isinstance(v, str)))
