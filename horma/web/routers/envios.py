"""Envío (spec 011): la regla y sus ajustes de cada usuaria (con sesión) y la medición de destinos (RF-11.1),
solo para administradoras o la clave de ingesta (consola)."""
from datetime import time
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from horma.schemas.filtros import Pais
from horma.tools.regla_envio import TOPE_MAXIMO
from horma.web.auth.sesion import exigir_admin, exigir_csrf, usuaria_actual
from horma.web.cifrado import SinClave
from horma.web.routers.ingesta import admin_o_ingesta
from horma.web.services import alertas as alertas_empleo
from horma.web.services import aplicar as pasos
from horma.web.services import envios as servicio
from horma.web.services import portales, respuestas, tanda

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"


@router.get("/envios", include_in_schema=False, dependencies=[Depends(exigir_admin)])
def pagina():
    return FileResponse(ESTATICOS / "envios.html")


@router.get("/api/admin/envios/medicion", dependencies=[Depends(admin_o_ingesta)])
def medicion(request: Request):
    """Tabla portal · ofertas · exige cuenta del catálogo real. Puede tardar: sigue redirecciones."""
    return servicio.medir_destinos(request.app.state.engine)


# --- La regla de cada usuaria (RF-11.2 a 11.5c). Sin envío todavía --------------------------------------
Reutilizar = Literal["misma", "parecida", "nunca"]
CSRF = [Depends(exigir_csrf)]
AVISOS = {
    servicio.FaltaCorreo: (409, "Añade antes tu correo en Perfil, en «Tu nombre y contacto»: ahí te llegarán "
                                "las copias y los avisos."),
    servicio.FaltaConsentimiento: (409, "Antes tienes que aceptar las condiciones del envío."),
    servicio.TextoAntiguo: (409, "El texto ha cambiado: recarga la página y vuelve a leerlo."),
    servicio.NoExiste: (404, "No existe."),
    servicio.NoSeResuelve: (422, "Eso no resuelve lo que falta: revisa la respuesta."),
    SinClave: (503, "Ahora mismo Horma no puede guardar ese dato."),
    tanda.NoExiste: (404, "Esa candidatura ya no se puede parar."),
}


def _llamar(funcion, *args, **kw):
    try:
        return funcion(*args, **kw)
    except tuple(AVISOS) as e:
        codigo, texto = AVISOS[type(e)]
        raise HTTPException(status_code=codigo, detail=texto) from None


class Activacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str
    encender: bool
    compatibilidad_minima: int = Field(ge=0, le=100)
    tope_diario: int = Field(ge=1, le=TOPE_MAXIMO)
    reutilizar: list[Reutilizar] = Field(default_factory=list)
    puestos: list[str] = Field(default_factory=list, max_length=100)


class Ajustes(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compatibilidad_minima: int | None = Field(default=None, ge=0, le=100)
    tope_diario: int | None = Field(default=None, ge=1, le=TOPE_MAXIMO)
    hora: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    dias: list[int] | None = Field(default=None, min_length=1, max_length=7)
    reutilizar: list[Reutilizar] | None = None
    pausado: bool | None = None


class Activo(BaseModel):
    activo: bool


class Puesto(BaseModel):
    puesto: str = Field(min_length=1, max_length=120)
    activo: bool = False


class PermisoPais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    puedo: bool
    patrocinio: bool


class Permiso(BaseModel):
    paises: dict[Pais, PermisoPais]
    version: str = ""


class Guardar(BaseModel):
    activo: bool
    version: str = ""


@router.get("/api/envio")
def estado(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.estado(request.app.state.engine, usuaria_id)


PUESTOS = Query(default=None)


@router.get("/api/envio/entran")
def entran(request: Request, minimo: int | None = None, puesto: list[str] | None = PUESTOS,
           usuaria_id: int = Depends(usuaria_actual)):
    return {"ofertas": servicio.que_entraria(request.app.state.engine, usuaria_id, minimo, puesto)}


@router.get("/api/alertas")
def alertas(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return alertas_empleo.estado(request.app.state.engine, usuaria_id)


@router.post("/api/envio/direccion", dependencies=CSRF)
def direccion(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return {"direccion": servicio.direccion(request.app.state.engine, usuaria_id)}


@router.post("/api/envio/activar", status_code=204, dependencies=CSRF)
def activar(datos: Activacion, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.activar, request.app.state.engine, usuaria_id, **datos.model_dump())
    return Response(status_code=204)


@router.put("/api/envio/interruptor", status_code=204, dependencies=CSRF)
def interruptor(datos: Activo, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.interruptor, request.app.state.engine, usuaria_id, datos.activo)
    return Response(status_code=204)


@router.put("/api/envio/ajustes", status_code=204, dependencies=CSRF)
def ajustar(datos: Ajustes, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    cambios = datos.model_dump(exclude_none=True)
    if "dias" in cambios:
        cambios["dias"] = sorted({d for d in cambios["dias"] if 1 <= d <= 7})
    if "hora" in cambios:
        cambios["hora"] = time.fromisoformat(cambios["hora"])
    _llamar(servicio.ajustar, request.app.state.engine, usuaria_id, cambios)
    return Response(status_code=204)


@router.post("/api/envio/parar", status_code=204, dependencies=CSRF)
def parar(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    servicio.parar_todo(request.app.state.engine, usuaria_id)
    return Response(status_code=204)


@router.post("/api/envio/filtros", status_code=204, dependencies=CSRF)
def filtros(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    servicio.aplicar_filtros(request.app.state.engine, usuaria_id)
    return Response(status_code=204)


@router.put("/api/envio/puestos", status_code=204, dependencies=CSRF)
def puesto(datos: Puesto, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.puesto, request.app.state.engine, usuaria_id, datos.puesto, datos.activo)
    return Response(status_code=204)


@router.delete("/api/envio/puestos", status_code=204, dependencies=CSRF)
def eliminar_puesto(puesto: str, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.eliminar_puesto, request.app.state.engine, usuaria_id, puesto)
    return Response(status_code=204)


@router.put("/api/envio/permiso", status_code=204, dependencies=CSRF)
def permiso(datos: Permiso, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    paises = {k: v.model_dump() for k, v in datos.paises.items()}
    _llamar(servicio.permiso_trabajo, request.app.state.engine, usuaria_id, paises, datos.version)
    return Response(status_code=204)


@router.put("/api/envio/guardar-datos", status_code=204, dependencies=CSRF)
def guardar_datos(datos: Guardar, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.guardar_datos, request.app.state.engine, usuaria_id, datos.activo, datos.version)
    return Response(status_code=204)


@router.post("/api/envio/candidaturas/{candidatura_id}", status_code=204, dependencies=CSRF)
def por_mi(candidatura_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.por_mi, request.app.state.engine, usuaria_id, candidatura_id)
    return Response(status_code=204)


class Resolver(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campo: str = Field(max_length=120)
    valor: str = Field(max_length=4000)
    guardar: bool = False


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accion: Literal["igual", "yo", "descartar"]


@router.post("/api/envio/respuestas/{correo_id}/contestada", status_code=204, dependencies=CSRF)
def respuesta_contestada(correo_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """D-443: «Ya he contestado»."""
    try:
        respuestas.contestada(request.app.state.engine, usuaria_id, correo_id)
    except respuestas.NoExiste:
        raise HTTPException(status_code=404, detail="No existe.") from None
    except respuestas.NoPideInformacion:
        raise HTTPException(status_code=409, detail="Ese correo ya no pide información.") from None


@router.post("/api/envio/respuestas/{correo_id}/deshacer", status_code=204, dependencies=CSRF)
def deshacer_respuesta(correo_id: int, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    """RF-11.19b: lo que movió un correo de la empresa vuelve a como estaba."""
    try:
        respuestas.deshacer(request.app.state.engine, usuaria_id, correo_id)
    except respuestas.NoExiste:
        raise HTTPException(status_code=404, detail="No existe.") from None
    except respuestas.NoSeDeshace:
        raise HTTPException(status_code=409, detail="Ya no se puede deshacer.") from None


@router.get("/api/envio/pendientes")
def pendientes(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return servicio.pendientes(request.app.state.engine, usuaria_id)


@router.post("/api/envio/pendientes/{envio_id}", status_code=204, dependencies=CSRF)
def resolver(envio_id: int, datos: Resolver, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.resolver, request.app.state.engine, usuaria_id, envio_id, datos.campo, datos.valor,
            datos.guardar)


@router.post("/api/envio/pendientes/{envio_id}/decidir", status_code=204, dependencies=CSRF)
def decidir(envio_id: int, datos: Decision, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    _llamar(servicio.decidir, request.app.state.engine, usuaria_id, envio_id, datos.accion)


@router.get("/api/envio/bloque")
def bloque(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return tanda.bloque(request.app.state.engine, usuaria_id)


class Parada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    porque: Literal["empresa", "oferta", "textos", "otro"]


@router.post("/api/envio/parar/{envio_id}", dependencies=CSRF)
def parar_uno(envio_id: int, datos: Parada, request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return _llamar(tanda.parar, request.app.state.engine, usuaria_id, envio_id, datos.porque)


# --- Admin › Envíos (RF-11.23b) ----------------------------------------------------------------------------
ADMIN = [Depends(exigir_admin)]
ADMIN_CSRF = [Depends(exigir_admin), Depends(exigir_csrf)]


class Apagado(BaseModel):
    apagado: bool


@router.get("/api/admin/envios/estado", dependencies=ADMIN)
def estado_de_envios(request: Request):
    return portales.estado(request.app.state.engine)


@router.put("/api/admin/envios/apagado", status_code=204, dependencies=ADMIN_CSRF)
def apagado_general(datos: Apagado, request: Request):
    portales.apagar(request.app.state.engine, datos.apagado)
    return Response(status_code=204)


@router.post("/api/admin/envios/portales/{portal}/reactivar", status_code=204, dependencies=ADMIN_CSRF)
def reactivar(portal: str, request: Request):
    if not portales.reactivar(request.app.state.engine, portal):
        raise HTTPException(status_code=404, detail="No existe.")
    return Response(status_code=204)


@router.get("/api/envio/registro")
def registro(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    return pasos.registro(request.app.state.engine, usuaria_id)


@router.get("/api/envio/registro/{envio_id}/{cual}")
def documento(envio_id: int, cual: Literal["cv", "carta", "captura"], request: Request,
              usuaria_id: int = Depends(usuaria_actual)):
    contenido = pasos.documento(request.app.state.engine, usuaria_id, envio_id, cual)
    if contenido is None:
        raise HTTPException(status_code=404, detail="No existe.")
    if cual == "captura":   # viene del portal: se enseña aislada, sin guiones ni acceso a la sesión
        tipo = "image/png" if contenido.startswith(b"\x89PNG") else "text/html"
        return Response(contenido, media_type=tipo)
    return Response(contenido, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{cual}.pdf"'})
