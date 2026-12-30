"""Cobro (spec 019): la pantalla antes de pagar, la compra, la vuelta de Stripe y su aviso firmado. Con el
cobro apagado para quien pregunta, no existen (RF-19.1); el aviso no tiene sesión y entra siempre: lo pagado
se activa aunque después se apague."""
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

from horma.config import ajustes
from horma.web import legal
from horma.web.auth.sesion import en_baja, es_admin, exigir_csrf, usuaria_actual, usuaria_de_sesion
from horma.web.cobro_stripe import RUTA_AVISO, FirmaNoValida
from horma.web.limites import limite_compras
from horma.web.services import cobro as servicio
from horma.web.services import contacto

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"
Producto = Literal["pase", "paquete"]
FALTAN_CASILLAS = "Para empezar ya, marca las dos casillas."
NO_VALE = "Este enlace ya no vale."


def exigir_cobro(request: Request) -> None:
    if not ajustes().cobro_para(es_admin(request)):
        raise HTTPException(status_code=404, detail="Not Found")


def _pantalla(request: Request, archivo: str = "comprar.html"):
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        return RedirectResponse("/", status_code=302)
    if en_baja(request, usuaria_id):
        return RedirectResponse("/recuperar", status_code=302)
    return FileResponse(ESTATICOS / archivo)


# Antes que `/comprar/{producto}`: es la misma página, a la vuelta de Stripe.
@router.get("/comprar/hecho", include_in_schema=False, dependencies=[Depends(exigir_cobro)])
def vuelta(request: Request):
    return _pantalla(request)


@router.get("/comprar/{producto}", include_in_schema=False, dependencies=[Depends(exigir_cobro)])
def pagina(producto: Producto, request: Request):
    return _pantalla(request)


@router.get("/api/compras/{ref}", dependencies=[Depends(exigir_cobro)])
def estado(ref: UUID, request: Request, cancelada: bool = False,
           usuaria_id: int = Depends(usuaria_actual)):
    estado_app = request.app.state
    r = servicio.estado_de(estado_app.engine, estado_app.stripe, usuaria_id, str(ref), cancelada)
    if r is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return r


async def _cuerpo(request: Request) -> bytes:
    return await request.body()


@router.post(RUTA_AVISO)
def aviso(request: Request, cuerpo: bytes = Depends(_cuerpo), stripe_signature: str = Header("")):
    """Sin sesión ni CSRF: vale lo que venga firmado por Stripe."""
    stripe = request.app.state.stripe
    if stripe is None:
        raise HTTPException(status_code=404, detail="Not Found")
    try:
        evento = stripe.leer_aviso(cuerpo, stripe_signature)
    except FirmaNoValida:
        raise HTTPException(status_code=400, detail="Firma no válida") from None
    servicio.atender(request.app.state.engine, stripe, evento)
    return {"recibido": True}


@router.get("/api/comprar/{producto}", dependencies=[Depends(exigir_cobro)])
def antes_de_pagar(producto: Producto, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.antes_de_pagar(request.app.state.engine, usuaria_id, producto)


class NuevaCompra(BaseModel):
    """El importe no viene de la página: sale del servidor."""
    producto: Producto
    empezar_ya: bool = False
    sabe_lo_que_pierde: bool = False


@router.post("/api/compras", status_code=201,
             dependencies=[Depends(exigir_cobro), Depends(exigir_csrf), Depends(limite_compras)])
def comprar(datos: NuevaCompra, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    if not (datos.empezar_ya and datos.sabe_lo_que_pierde):
        raise HTTPException(status_code=422, detail=FALTAN_CASILLAS)
    engine, a = request.app.state.engine, ajustes()
    # La confirmación va a la dirección de su contacto: si está vacía, la de Google con la que ha entrado.
    contacto.prellenar_correo(engine, usuaria_id, request.session.get("correo"))
    base = f"https://{a.horma_dominio}" if a.horma_dominio else str(request.base_url).rstrip("/")
    version = legal.condiciones(a.cobro_para(es_admin(request)))["version"]
    try:
        url = servicio.crear_compra(engine, request.app.state.stripe, usuaria_id, datos.producto, version,
                                    f"{base}/comprar/hecho")
    except servicio.PagoNoDisponible as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return {"url": url}


# Lo ya pagado se puede ver y desistir con el cobro apagado: nada de esto pasa por `exigir_cobro`.
@router.get("/api/compras")
def tus_compras(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.tus_compras(request.app.state.engine, usuaria_id)


@router.get("/cuenta/desistir/{ref}", include_in_schema=False)
def pagina_desistir(ref: UUID, request: Request):
    return _pantalla(request, "desistir.html")


@router.get("/api/compras/{ref}/desistir")
def lo_que_se_devuelve(ref: UUID, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    try:
        r = servicio.lo_que_se_devuelve(request.app.state.engine, usuaria_id, str(ref))
    except servicio.NoSeDesiste as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    if r is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return r


@router.post("/api/compras/{ref}/desistir", dependencies=[Depends(exigir_csrf)])
def desistir(ref: UUID, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    estado_app = request.app.state
    try:
        r = servicio.desistir(estado_app.engine, estado_app.stripe, usuaria_id, str(ref))
    except servicio.NoSeDesiste as e:
        raise HTTPException(status_code=409, detail=str(e)) from None
    if r is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return r


# Sin sesión, CSRF ni `exigir_cobro`: la autoriza la firma, y la baja vale aunque el cobro se apague.
@router.post("/api/avisos/fin-pase/baja")
def baja_del_aviso(request: Request, t: str = Query(max_length=400)) -> dict:
    try:
        servicio.dar_de_baja(request.app.state.engine, t)
    except servicio.FichaNoValida:
        raise HTTPException(status_code=400, detail=NO_VALE) from None
    return {"mensaje": servicio.BAJA_HECHA}
