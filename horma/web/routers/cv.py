"""CV subidos (RF-2.1). Todo con sesión; escribir pide CSRF. Los endpoints del CV base se quitaron en la
simplificación (RF-10.3e): las tablas se conservan."""
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field

from horma.config import ajustes
from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.limites import limite_original_cv, limite_subida_cv
from horma.web.services import cv as servicio
from horma.web.services import paginas_pdf

router = APIRouter()


class Nombre(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)


class EscritoPorElla(BaseModel):
    escrito_por_ella: bool


def _nombre(valor: str) -> str:
    return valor.strip()


@router.post("/api/cv", status_code=201, dependencies=[Depends(exigir_csrf), Depends(limite_subida_cv)])
def subir(request: Request, response: Response, archivo: Annotated[UploadFile, File()],
          nombre: str | None = Form(default=None),
          clase: str | None = Form(default=None), escrito_por_ella: bool = Form(default=False),
          tu_nombre: str | None = Form(default=None), usuaria_id: int = Depends(usuaria_actual)):
    contenido = archivo.file.read(ajustes().max_cv_bytes + 1)
    try:
        hecho = servicio.subir(request.app.state.engine, usuaria_id, contenido=contenido,
                               nombre_original=archivo.filename or "cv", nombre=nombre, clase=clase,
                               escrito_por_ella=escrito_por_ella, tu_nombre=tu_nombre)
        if hecho.get("duda"):   # no se guarda nada: la pantalla pregunta y vuelve a subir (RF-10.14b)
            response.status_code = 200
        return hecho
    except servicio.ArchivoRechazado as e:
        raise HTTPException(status_code=e.estado, detail=e.motivo) from e
    except servicio.NombreRepetido as e:
        raise HTTPException(status_code=409, detail="Ya tienes un CV con ese nombre.") from e


@router.post("/api/cv/lote", status_code=201, dependencies=[Depends(exigir_csrf), Depends(limite_subida_cv)])
def subir_lote(request: Request, response: Response, archivos: Annotated[list[UploadFile], File()] = (),
               clases: Annotated[list[str], Form()] = (), cerrar: bool = Form(default=False),
               tu_nombre: str | None = Form(default=None), usuaria_id: int = Depends(usuaria_actual)):
    """Hasta 5 documentos a la vez (RF-10.18): guarda los válidos y dice qué pasó con cada uno. `clases`: la
    respuesta a la única pregunta por los dudosos; `cerrar`: ella la cierra sin responder."""
    maximo = ajustes().max_cv_bytes + 1
    try:
        hecho = servicio.subir_lote(
            request.app.state.engine, usuaria_id,
            archivos=[(a.filename or "cv", a.file.read(maximo)) for a in archivos],
            clases=list(clases), cerrar=cerrar, tu_nombre=tu_nombre)
    except servicio.LoteDemasiado as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except servicio.ArchivoRechazado as e:
        raise HTTPException(status_code=e.estado, detail=e.motivo) from e
    if not hecho["subidos"]:
        response.status_code = 200
    return hecho


class Clase(BaseModel):
    clase: str


@router.patch("/api/cv/{cv_id}/clase", dependencies=[Depends(exigir_csrf)])
def cambiar_clase(cv_id: int, datos: Clase, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«¿No es un CV? Cámbialo» (RF-10.14b)."""
    try:
        hecho = servicio.cambiar_clase(request.app.state.engine, usuaria_id, cv_id, datos.clase)
    except servicio.ArchivoRechazado as e:
        raise HTTPException(status_code=e.estado, detail=e.motivo) from e
    if hecho is None:
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return hecho


@router.get("/api/cv")
def listar(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.listar(request.app.state.engine, usuaria_id)


@router.patch("/api/cv/{cv_id}", dependencies=[Depends(exigir_csrf)])
def renombrar(cv_id: int, datos: Nombre, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    nombre = _nombre(datos.nombre)
    try:
        if not servicio.renombrar(request.app.state.engine, usuaria_id, cv_id, nombre):
            raise HTTPException(status_code=404, detail="No existe ese CV")
    except servicio.NombreRepetido as e:
        raise HTTPException(status_code=409, detail="Ya tienes un CV con ese nombre.") from e
    return {"id": cv_id, "nombre": nombre}


@router.put("/api/cv/{cv_id}/escrito-por-ella", dependencies=[Depends(exigir_csrf)])
def marcar_escrito_por_ella(cv_id: int, datos: EscritoPorElla, request: Request,
                            usuaria_id: int = Depends(usuaria_actual)):
    """«Lo escribí yo»: los documentos así marcados pesan más en la guía de estilo (RF-5.6b)."""
    motor = request.app.state.engine
    if not servicio.marcar_escrito_por_ella(motor, usuaria_id, cv_id, datos.escrito_por_ella):
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return {"id": cv_id, "escrito_por_ella": datos.escrito_por_ella}


@router.delete("/api/cv/{cv_id}", dependencies=[Depends(exigir_csrf)])
def eliminar(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    if not (hecho := servicio.eliminar(request.app.state.engine, usuaria_id, cv_id)):
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return hecho


@router.put("/api/cv/{cv_id}/original", dependencies=[Depends(exigir_csrf), Depends(limite_original_cv)])
def guardar_original(cv_id: int, request: Request, archivo: Annotated[UploadFile, File()],
                     varios: bool = Form(default=False), usuaria_id: int = Depends(usuaria_actual)):
    """«Guardar el original» (spec 015, RF-15.37): el navegador vuelve a mandar el archivo. `varios`: la
    pregunta que vio era la de varios documentos, y ese es el texto que se anota."""
    contenido = archivo.file.read(ajustes().max_cv_bytes + 1)
    try:
        if not servicio.guardar_original(request.app.state.engine, usuaria_id, cv_id, contenido, varios):
            raise HTTPException(status_code=404, detail="No existe ese CV")
    except servicio.ArchivoRechazado as e:
        raise HTTPException(status_code=e.estado, detail=e.motivo) from e
    return {"id": cv_id, "tiene_original": True}


@router.delete("/api/cv/{cv_id}/original", dependencies=[Depends(exigir_csrf)])
def borrar_original(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«Borrar el original» (spec 015, RF-15.40)."""
    if not servicio.borrar_original(request.app.state.engine, usuaria_id, cv_id):
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return {"id": cv_id, "tiene_original": False}


def _original(request: Request, usuaria_id: int, cv_id: int) -> tuple[dict, bytes]:
    """404 si no es suyo o no guardamos el archivo (RF-15.39)."""
    hallado = servicio.archivo(request.app.state.engine, usuaria_id, cv_id)
    if hallado is None:
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return hallado


def _en_claro(contenido: bytes, medio: str, disposicion: str) -> Response:
    """El original descifrado, sin que el navegador ni un intermediario lo guarden."""
    return Response(contenido, media_type=medio,
                    headers={"Content-Disposition": disposicion, "Cache-Control": "private, no-store"})


@router.get("/api/cv/{cv_id}/archivo")
def descargar(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Solo la dueña (RLS): para las demás, el CV no existe."""
    cv, contenido = _original(request, usuaria_id, cv_id)
    return _en_claro(contenido, servicio.MEDIA[cv["tipo"]],
                     f"attachment; filename*=utf-8''{quote(cv['nombre_original'])}")


@router.get("/api/cv/{cv_id}/texto")
def texto(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """El texto de un documento con el aviso de que es una lectura, no su diseño (RF-10.14c):
    «Ver» de un DOCX."""
    hallado = servicio.texto(request.app.state.engine, usuaria_id, cv_id)
    if hallado is None:
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return hallado


@router.get("/api/cv/{cv_id}/ver")
def ver(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """El CV en línea, para el visor de la página (RF-2.1c). Solo la dueña (RLS)."""
    cv, contenido = _original(request, usuaria_id, cv_id)
    medio = "application/pdf" if cv["tipo"] == "pdf" else "text/plain; charset=utf-8"
    return _en_claro(contenido, medio, "inline")


def _pdf(request: Request, usuaria_id: int, cv_id: int) -> bytes:
    """Un PDF de la usuaria; 404 si no es suyo, no lo guardamos o no es un PDF."""
    cv, contenido = _original(request, usuaria_id, cv_id)
    if cv["tipo"] != "pdf":
        raise HTTPException(status_code=404, detail="No existe ese CV")
    return contenido


@router.get("/api/cv/{cv_id}/paginas")
def paginas(cv_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return {"paginas": paginas_pdf.contar(_pdf(request, usuaria_id, cv_id))}


@router.get("/api/cv/{cv_id}/paginas/{numero}")
def pagina(cv_id: int, numero: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Una página como imagen, para el visor en el móvil (RF-2.1c). Solo la dueña (RLS)."""
    imagen = paginas_pdf.png(_pdf(request, usuaria_id, cv_id), numero)
    if imagen is None:
        raise HTTPException(status_code=404, detail="No existe esa página")
    return Response(imagen, media_type="image/png", headers={"Cache-Control": "private, no-store"})
