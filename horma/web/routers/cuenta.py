"""Cuenta de la usuaria (spec 015): descargar sus datos. Con sesión."""
from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from horma.web.auth.sesion import usuaria_actual
from horma.web.services import cuenta as servicio

router = APIRouter()


@router.get("/api/cuenta/descarga")
def descarga(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    datos = servicio.descargar(request.app.state.engine, usuaria_id)
    nombre = f"mis-datos-horma-{datetime.now():%Y-%m-%d}.zip"
    return Response(datos, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"',
                             "Cache-Control": "no-store"})
