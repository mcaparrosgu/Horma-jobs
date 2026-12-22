"""Perfil con versiones (RF-2.2 a 2.4): verlo con sus orígenes y pendientes, responder o corregir."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from horma.tools.ideas_logros import GENERALES
from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.cifrado import SinClave
from horma.web.services import ideas_logros as servicio_ideas
from horma.web.services import perfil as servicio
from horma.web.services.pdf import PdfIlegible

router = APIRouter()


class Respuesta(BaseModel):
    indice: int
    dato: dict | None = None
    campo: str | None = None   # solo en una propuesta: la sección donde ella la coloca (RF-10.15d)


class Correccion(BaseModel):
    campo: str
    indice: int | None = None
    dato: dict | None = None


@router.get("/api/perfil")
def ver(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.ver(request.app.state.engine, usuaria_id)


class Diseno(BaseModel):
    diseno: str = Field(min_length=1, max_length=40)


@router.get("/api/perfil/disenos")
def disenos(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Los diseños de PDF y el último que eligió (RF-13.26)."""
    return servicio.disenos(request.app.state.engine, usuaria_id)


@router.put("/api/perfil/diseno", dependencies=[Depends(exigir_csrf)])
def elegir_diseno(datos: Diseno, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    try:
        servicio.elegir_diseno(request.app.state.engine, usuaria_id, datos.diseno)
    except servicio.DisenoDesconocido as e:
        raise HTTPException(status_code=422, detail="Ese diseño no existe.") from e
    return servicio.disenos(request.app.state.engine, usuaria_id)


@router.get("/api/perfil/cv.pdf")
def cv_completo_pdf(request: Request, diseno: str | None = None, usuaria_id: int = Depends(usuaria_actual)):
    """PDF de «Tu CV completo» (RF-10.4): el CV maestro del perfil vigente, sin modelo. Solo su dueña."""
    try:
        pdf = servicio.cv_completo_pdf(request.app.state.engine, usuaria_id, diseno)
    except servicio.DisenoDesconocido as e:
        raise HTTPException(status_code=422, detail="Ese diseño no existe.") from e
    except servicio.SinPerfil as e:
        raise HTTPException(status_code=404, detail="Aún no tienes un perfil: sube un CV primero.") from e
    except PdfIlegible as e:
        raise HTTPException(status_code=409, detail=e.motivo) from e
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="cv-completo.pdf"'})


def _cambiar(request: Request, usuaria_id: int, accion):
    try:
        return accion(request.app.state.engine, usuaria_id)
    except servicio.SinPerfil as e:
        raise HTTPException(status_code=409, detail="Aún no tienes un perfil: sube un CV primero.") from e
    except servicio.DatoNoValido as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/api/perfil/respuestas", status_code=201, dependencies=[Depends(exigir_csrf)])
def responder(datos: Respuesta, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _cambiar(request, usuaria_id,
                    lambda e, u: servicio.responder(e, u, datos.indice, datos.dato, datos.campo))


@router.patch("/api/perfil/datos", status_code=201, dependencies=[Depends(exigir_csrf)])
def corregir(datos: Correccion, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _cambiar(request, usuaria_id,
                    lambda e, u: servicio.corregir(e, u, datos.campo, datos.indice, datos.dato))


class Visto(BaseModel):
    clave: str = Field(min_length=1, max_length=300)
    huella: str = Field(min_length=1, max_length=64)


class Longitud(BaseModel):
    longitud: Literal["mantener", "sintetizar"]


@router.get("/api/perfil/avisos")
def avisos(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Huecos y avisos por reglas del perfil vigente, sin los que ella dio por vistos (RF-9.1c, RF-9.2)."""
    return servicio.avisos(request.app.state.engine, usuaria_id)


@router.put("/api/perfil/avisos/visto", dependencies=[Depends(exigir_csrf)])
def dar_por_visto(datos: Visto, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    servicio.dar_por_visto(request.app.state.engine, usuaria_id, datos.clave, datos.huella)
    return {"ok": True}


@router.put("/api/perfil/longitud", dependencies=[Depends(exigir_csrf)])
def elegir_longitud(datos: Longitud, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    servicio.elegir_longitud(request.app.state.engine, usuaria_id, datos.longitud)
    return {"longitud": datos.longitud}


class PedidoIdeas(BaseModel):
    cargo: str = Field(min_length=1, max_length=200)
    descripcion: str = Field(default="", max_length=4000)


@router.get("/api/perfil/ideas-logros/generales")
def ideas_generales(usuaria_id: int = Depends(usuaria_actual)):
    """Las preguntas generales de «Ideas para medirlo»: de código, sin esperar y sin modelo (RF-13.4b)."""
    return {"generales": list(GENERALES)}


@router.post("/api/perfil/ideas-logros", dependencies=[Depends(exigir_csrf)])
def ideas_para_medirlo(datos: PedidoIdeas, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«Ideas para medirlo» de una experiencia (RF-13.4b): sin llamar al modelo si no ha cambiado."""
    try:
        return servicio_ideas.ideas(request.app.state.engine, usuaria_id, datos.cargo, datos.descripcion)
    except servicio_ideas.SinPresupuesto as e:
        raise HTTPException(status_code=429, detail=str(e)) from e


class NombreEntidad(BaseModel):
    nombre: str = Field(max_length=120)


def _con_entidad(accion):
    try:
        return accion()
    except servicio.SinPerfil as e:
        raise HTTPException(status_code=404, detail="Aún no tienes un perfil: sube un CV primero.") from e
    except servicio.DatoNoValido as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except SinClave as e:
        raise HTTPException(status_code=503, detail="No hemos podido guardar el nombre. En tu CV sigue "
                                                    "saliendo «una entidad social».") from e


@router.put("/api/perfil/{campo}/{indice}/entidad", dependencies=[Depends(exigir_csrf)])
def poner_entidad(campo: str, indice: int, datos: NombreEntidad, request: Request,
                  usuaria_id: int = Depends(usuaria_actual)):
    """RF-15.48: «Que salga el nombre»."""
    return _con_entidad(lambda: servicio.poner_entidad(
        request.app.state.engine, usuaria_id, campo, indice, datos.nombre))


@router.delete("/api/perfil/{campo}/{indice}/entidad", dependencies=[Depends(exigir_csrf)])
def quitar_entidad(campo: str, indice: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """RF-15.50: «Quitar el nombre»."""
    _con_entidad(lambda: servicio.quitar_entidad(request.app.state.engine, usuaria_id, campo, indice))
    return {}
