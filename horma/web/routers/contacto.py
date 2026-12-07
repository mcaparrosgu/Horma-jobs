"""Contacto de la usuaria (RF-13.24). Con sesión; escribir pide CSRF."""
from fastapi import APIRouter, Depends, Request

from horma.schemas.contacto import Contacto
from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.services import contacto as servicio

router = APIRouter()


@router.get("/api/perfil/contacto")
def ver(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.ver(request.app.state.engine, usuaria_id)


@router.put("/api/perfil/contacto", dependencies=[Depends(exigir_csrf)])
def guardar(datos: Contacto, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.guardar(request.app.state.engine, usuaria_id, datos)
