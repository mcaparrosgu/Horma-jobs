"""Candidaturas (RF-3.1 a RF-3.10): API con sesión; escribir pide CSRF. La lógica vive en el servicio."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from horma.schemas.candidatura import MAX_CANAL_OTRO, Canal, MotivoCierre
from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.limites import limite_candidaturas
from horma.web.services import candidaturas as servicio
from horma.web.services import presupuesto

router = APIRouter()


class Nueva(BaseModel):
    oferta_id: int
    con_extracto: bool = False  # sigue sin leer la original (RF-13.36b)
    sin_carta: bool = False  # prepara solo el CV (T23)
    esperar: bool = False  # «Preparar mañana» o «Guardar oferta» si no queda margen (RF-17.20 y 17.21)
    repetir: bool = False  # confirma preparar otra aunque ya haya una cerrada para la oferta


class Edicion(BaseModel):
    cv_contenido: str | None = Field(default=None, min_length=1, max_length=20000)
    carta_contenido: str | None = Field(default=None, min_length=1, max_length=20000)


class Envio(BaseModel):
    fecha: date | None = None  # sin fecha, la de hoy
    canal: Canal | None = None
    canal_otro: str | None = Field(default=None, max_length=MAX_CANAL_OTRO)


class Cierre(BaseModel):
    motivo: MotivoCierre


def _llamar(funcion, request: Request, usuaria_id: int, *args):
    try:
        return funcion(request.app.state.engine, usuaria_id, *args)
    except servicio.ErrorCandidatura as e:
        raise HTTPException(status_code=e.estado, detail=e.motivo) from e


def _o_la_fecha(funcion, request: Request, usuaria_id: int, *args):
    """Sin margen al pedir una candidatura: 409 con el motivo y el día en que vuelve (RF-17.23)."""
    try:
        return _llamar(funcion, request, usuaria_id, *args)
    except presupuesto.CuentaCerrada:
        raise
    except presupuesto.SinPresupuesto as e:
        return JSONResponse(jsonable_encoder({"detail": str(e), "motivo": e.motivo, "vuelve": e.vuelve}),
                            status_code=409)


@router.post("/api/candidaturas", status_code=202,
             dependencies=[Depends(exigir_csrf), Depends(limite_candidaturas)])
def crear(datos: Nueva, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Crea la candidatura en borrador y encola su preparación; el CV base lo elige Horma (RF-3.1b)."""
    return _o_la_fecha(servicio.crear, request, usuaria_id, datos.oferta_id, datos.repetir,
                       datos.con_extracto, datos.sin_carta, datos.esperar)


@router.post("/api/candidaturas/guardadas/preparar",
             dependencies=[Depends(exigir_csrf), Depends(limite_candidaturas)])
def preparar_guardadas(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.preparar_guardadas, request, usuaria_id)


@router.post("/api/candidaturas/{candidatura_id}/preparar", status_code=202,
             dependencies=[Depends(exigir_csrf), Depends(limite_candidaturas)])
def preparar(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _o_la_fecha(servicio.preparar_guardada, request, usuaria_id, candidatura_id)


@router.get("/api/candidaturas")
def tablero(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.tablero, request, usuaria_id)


@router.get("/api/candidaturas/{candidatura_id}")
def detalle(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.detalle, request, usuaria_id, candidatura_id)


@router.patch("/api/candidaturas/{candidatura_id}", dependencies=[Depends(exigir_csrf)])
def editar(candidatura_id: int, datos: Edicion, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Solo en borrador y sin modelo: los avisos se recalculan con las herramientas de código."""
    if datos.cv_contenido is None and datos.carta_contenido is None:
        raise HTTPException(status_code=422, detail="Indica el CV o la carta nuevos.")
    return _llamar(servicio.editar, request, usuaria_id, candidatura_id, datos.cv_contenido,
                   datos.carta_contenido)


class Aprobacion(BaseModel):
    diseno: str | None = Field(default=None, max_length=40)   # el diseño del PDF (RF-13.26)


@router.delete("/api/candidaturas/{candidatura_id}", status_code=204, dependencies=[Depends(exigir_csrf)])
def borrar(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.borrar, request, usuaria_id, candidatura_id)
    return Response(status_code=204)


@router.post("/api/candidaturas/{candidatura_id}/aprobar", dependencies=[Depends(exigir_csrf)])
def aprobar(candidatura_id: int, request: Request, datos: Aprobacion | None = None,
            usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.aprobar, request, usuaria_id, candidatura_id, datos.diseno if datos else None)


@router.post("/api/candidaturas/{candidatura_id}/reintentar", status_code=202,
             dependencies=[Depends(exigir_csrf), Depends(limite_candidaturas)])
def reintentar(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.reintentar, request, usuaria_id, candidatura_id)


@router.post("/api/candidaturas/{candidatura_id}/releer", status_code=202,
             dependencies=[Depends(exigir_csrf), Depends(limite_candidaturas)])
def releer(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.releer, request, usuaria_id, candidatura_id)


@router.post("/api/candidaturas/{candidatura_id}/enviada", dependencies=[Depends(exigir_csrf)])
def enviada(candidatura_id: int, datos: Envio, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.marcar_enviada, request, usuaria_id, candidatura_id, datos.fecha, datos.canal,
                   datos.canal_otro)


@router.post("/api/candidaturas/{candidatura_id}/entrevista", dependencies=[Depends(exigir_csrf)])
def entrevista(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.pasar_a_entrevista, request, usuaria_id, candidatura_id)


@router.post("/api/candidaturas/{candidatura_id}/cerrar", dependencies=[Depends(exigir_csrf)])
def cerrar(candidatura_id: int, datos: Cierre, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(servicio.cerrar, request, usuaria_id, candidatura_id, datos.motivo)


def _descarga(cual: Literal["cv", "carta"], candidatura_id: int, request: Request, usuaria_id: int,
              diseno: str | None):
    """El nombre lleva el puesto y la empresa (RF-10.4e); si quiere otro, lo cambia ella a mano."""
    pdf = _llamar(servicio.documento_pdf, request, usuaria_id, candidatura_id, cual, diseno)
    nombre = _llamar(servicio.nombre_descarga, request, usuaria_id, candidatura_id, cual)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


@router.get("/api/candidaturas/{candidatura_id}/vista-previa/{cual}.pdf")
def vista_previa(candidatura_id: int, cual: Literal["cv", "carta"], request: Request,
                 diseno: str | None = None,
                 usuaria_id: int = Depends(usuaria_actual)):
    """Para verlo antes de aprobar (RF-13.26c): en línea, sin descargar ni guardar nada."""
    pdf = _llamar(servicio.vista_previa, request, usuaria_id, candidatura_id, cual, diseno)
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": "inline"})


@router.get("/api/candidaturas/{candidatura_id}/cv.pdf")
def cv_pdf(candidatura_id: int, request: Request, diseno: str | None = None,
           usuaria_id: int = Depends(usuaria_actual)):
    return _descarga("cv", candidatura_id, request, usuaria_id, diseno)


@router.get("/api/candidaturas/{candidatura_id}/carta.pdf")
def carta_pdf(candidatura_id: int, request: Request, diseno: str | None = None,
              usuaria_id: int = Depends(usuaria_actual)):
    return _descarga("carta", candidatura_id, request, usuaria_id, diseno)
