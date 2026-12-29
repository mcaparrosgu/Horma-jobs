"""Cuenta de la usuaria (spec 015): descargar sus datos. Con sesión."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel

from horma.config import ajustes
from horma.web import legal
from horma.web.auth.sesion import (
    en_baja,
    es_admin,
    exigir_csrf,
    exigir_csrf_con_baja,
    usuaria_actual,
    usuaria_con_baja,
)
from horma.web.services import cobro, correo_ofertas
from horma.web.services import cuenta as servicio

router = APIRouter()
PALABRA = "borrar"


class Baja(BaseModel):
    confirmacion: str = ""


@router.get("/api/cuenta/consentimientos")
def consentimientos(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.consentimientos(request.app.state.engine, usuaria_id)


class Consentimiento(BaseModel):
    tipo: str


@router.post("/api/cuenta/consentimientos", status_code=204, dependencies=[Depends(exigir_csrf)])
def dar(datos: Consentimiento, request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    """Solo los tipos que Horma conoce; la versión es la del texto que ella vio (RF-16.22)."""
    version = legal.CONSENTIMIENTOS.get(datos.tipo)
    if version is None:
        raise HTTPException(status_code=422, detail="Ese consentimiento no existe.")
    servicio.dar_consentimiento(request.app.state.engine, usuaria_id, datos.tipo, version)
    return Response(status_code=204)


@router.post("/api/cuenta/consentimientos/{consentimiento_id}/retirar", status_code=204,
             dependencies=[Depends(exigir_csrf)])
def retirar(consentimiento_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    if not servicio.retirar_consentimiento(request.app.state.engine, usuaria_id, consentimiento_id):
        raise HTTPException(status_code=404, detail="No existe ese consentimiento.")
    return Response(status_code=204)


class CorreoOfertas(BaseModel):
    frecuencia: Literal["nunca", "semanal", "diario"]


@router.get("/api/cuenta/correo-ofertas")
def ver_correo_ofertas(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return correo_ofertas.estado(request.app.state.engine, usuaria_id)


@router.put("/api/cuenta/correo-ofertas", status_code=204, dependencies=[Depends(exigir_csrf)])
def fijar_correo_ofertas(datos: CorreoOfertas, request: Request,
                         usuaria_id: int = Depends(usuaria_actual)) -> Response:
    try:
        correo_ofertas.fijar(request.app.state.engine, usuaria_id, datos.frecuencia)
    except correo_ofertas.SinCorreo:
        raise HTTPException(status_code=409,
                            detail="Para recibirlo, añade tu correo de contacto en «Tu perfil».") from None
    return Response(status_code=204)


@router.get("/api/legal")
def textos_legales(request: Request):
    """Sin sesión: la responsable (de los ajustes del servidor) y las versiones de la política y las
    condiciones (RF-15.21, RF-19.20)."""
    return legal.datos(ajustes().cobro_para(es_admin(request)))


@router.post("/api/cuenta/politica/vista", status_code=204, dependencies=[Depends(exigir_csrf)])
def politica_vista(request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    """Al seguir quedan vistas las dos: la política y las condiciones (RF-19.22)."""
    condiciones = legal.condiciones(ajustes().cobro_para(es_admin(request)))
    servicio.ver_textos(request.app.state.engine, usuaria_id, legal.POLITICA["version"],
                        condiciones["version"])
    return Response(status_code=204)


@router.get("/api/cuenta/baja")
def estado(request: Request, usuaria_id: int = Depends(usuaria_con_baja)):
    """Para la pantalla de recuperar: la fecha del borrado y el CSRF (con la baja no hay `/api/yo`)."""
    return {**servicio.estado_de_baja(request.app.state.engine, usuaria_id),
            "csrf": request.session.get("csrf", ""), "cerrada": en_baja(request, usuaria_id),
            "pierdes": cobro.al_borrar(request.app.state.engine, usuaria_id)}


@router.post("/api/cuenta/baja", status_code=204, dependencies=[Depends(exigir_csrf)])
def pedir(datos: Baja, request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    if datos.confirmacion.strip().casefold() != PALABRA:
        raise HTTPException(status_code=422, detail=f"Escribe «{PALABRA}» para confirmar.")
    servicio.pedir_baja(request.app.state.engine, usuaria_id)
    request.session.clear()   # RF-15.10: la sesión se cierra
    return Response(status_code=204)


@router.post("/api/cuenta/recuperar", status_code=204, dependencies=[Depends(exigir_csrf_con_baja)])
def recuperar(request: Request, usuaria_id: int = Depends(usuaria_con_baja)) -> Response:
    servicio.recuperar(request.app.state.engine, usuaria_id)
    request.session.pop("cuenta_cerrada", None)
    return Response(status_code=204)


@router.get("/api/cuenta/descarga")
def descarga(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    datos = servicio.descargar(request.app.state.engine, usuaria_id)
    nombre = f"mis-datos-horma-{datetime.now():%Y-%m-%d}.zip"
    return Response(datos, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"',
                             "Cache-Control": "no-store"})
