"""Entrevista por texto (spec 016). Con sesión; lo que escribe cambia datos, así que lleva CSRF."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from horma.web.auth.sesion import exigir_csrf, usuaria_actual
from horma.web.services import entrevista as servicio
from horma.web.services import presupuesto

router = APIRouter()
MENSAJE_VACIA = "Escribe tu respuesta o elige «Prefiero no contarlo»."


class Hueco(BaseModel):
    clave: str = Field(min_length=1, max_length=200)
    huella: str = Field(min_length=1, max_length=200)


class RespuestaNueva(BaseModel):
    origen: Literal["entrevista", "contado", "formulario"] = "entrevista"
    clave: str | None = Field(default=None, max_length=200)   # `catalogo:N` o la del hueco
    catalogo: int | None = None
    pregunta: str = Field(min_length=1, max_length=600)
    respuesta: str = Field(default="", max_length=servicio.MAXIMO)
    prefiere_no: bool = False
    hueco: Hueco | None = None


class RespuestaEditada(BaseModel):
    respuesta: str = Field(min_length=1, max_length=servicio.MAXIMO)


@router.get("/api/entrevista")
def ver(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.estado(request.app.state.engine, usuaria_id)


class PedidoSugerencia(BaseModel):
    clave: str = Field(min_length=1, max_length=200)


@router.post("/api/entrevista/sugerencia", dependencies=[Depends(exigir_csrf)])
def sugerencia(datos: PedidoSugerencia, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«Ver respuesta sugerida» (RF-16.38): una orientación al momento, sin cola y sin guardar nada."""
    try:
        return servicio.sugerir(request.app.state.engine, usuaria_id, datos.clave)
    except servicio.PreguntaSinSugerencia:
        raise HTTPException(status_code=422, detail="Esta pregunta no tiene respuesta sugerida.") from None
    except presupuesto.CuentaCerrada as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
    except presupuesto.SinPresupuesto as e:
        raise HTTPException(status_code=429, detail=str(e)) from None


class Dictado(BaseModel):
    texto: str = Field(min_length=1, max_length=servicio.MAXIMO)


@router.post("/api/entrevista/puntuar", dependencies=[Depends(exigir_csrf)])
def puntuar(datos: Dictado, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """Los signos de lo que acaba de dictar (RF-16.24b). No guarda nada; si no puede, lo devuelve igual."""
    return {"texto": servicio.puntuar(request.app.state.engine, usuaria_id, datos.texto)}


class Ajustes(BaseModel):
    dificiles: bool


@router.put("/api/entrevista/ajustes", status_code=204, dependencies=[Depends(exigir_csrf)])
def ajustes(datos: Ajustes, request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    """«Incluir preguntas difíciles» (RF-16.7b, D-270): apagado de fábrica."""
    servicio.fijar_dificiles(request.app.state.engine, usuaria_id, datos.dificiles)
    return Response(status_code=204)


@router.post("/api/entrevista", status_code=202, dependencies=[Depends(exigir_csrf)])
def preparar(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«Empezar mi entrevista» o «Responder N preguntas más»: encola la preparación (RF-16.5, RF-16.10)."""
    try:
        return {"tarea_id": servicio.preparar(request.app.state.engine, usuaria_id)}
    except servicio.SinPerfil:
        raise HTTPException(status_code=409, detail="Aún no tienes un perfil: sube un CV primero.") from None
    except servicio.EntrevistaAbierta:
        raise HTTPException(status_code=409, detail="Tu entrevista sigue abierta: termínala antes.") from None
    except servicio.YaPreparando:
        raise HTTPException(status_code=409, detail="Ya estamos preparando tus preguntas.") from None
    except presupuesto.CuentaCerrada as e:
        raise HTTPException(status_code=403, detail=str(e)) from None
    except presupuesto.SinPresupuesto as e:
        raise HTTPException(status_code=429, detail=str(e)) from None


@router.post("/api/entrevista/terminar", dependencies=[Depends(exigir_csrf)])
def terminar(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """«He terminado»: cierra la entrevista; la inicial reanaliza el estilo si no está editado."""
    r = servicio.terminar(request.app.state.engine, usuaria_id)
    if r is None:
        raise HTTPException(status_code=404, detail="Aún no tienes ninguna entrevista.")
    return r


@router.post("/api/entrevista/respuestas", status_code=201, dependencies=[Depends(exigir_csrf)])
def guardar(datos: RespuestaNueva, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    if not datos.prefiere_no and not datos.respuesta.strip():
        raise HTTPException(status_code=422, detail=MENSAJE_VACIA)
    hueco = datos.hueco.model_dump() if datos.hueco else None
    return servicio.guardar(request.app.state.engine, usuaria_id, origen=datos.origen, clave=datos.clave,
                            catalogo=datos.catalogo, pregunta=datos.pregunta, respuesta=datos.respuesta,
                            prefiere_no=datos.prefiere_no, hueco=hueco)


@router.put("/api/entrevista/respuestas/{respuesta_id}", dependencies=[Depends(exigir_csrf)])
def editar(respuesta_id: int, datos: RespuestaEditada, request: Request,
           usuaria_id: int = Depends(usuaria_actual)):
    fila = servicio.editar(request.app.state.engine, usuaria_id, respuesta_id, datos.respuesta)
    if fila is None:
        raise HTTPException(status_code=404, detail="No existe esa respuesta.")
    return fila


@router.delete("/api/entrevista/respuestas/{respuesta_id}", status_code=204,
               dependencies=[Depends(exigir_csrf)])
def borrar(respuesta_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)) -> Response:
    if not servicio.borrar(request.app.state.engine, usuaria_id, respuesta_id):
        raise HTTPException(status_code=404, detail="No existe esa respuesta.")
    return Response(status_code=204)
