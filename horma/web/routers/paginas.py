"""Páginas de la usuaria: perfil, CV base (escondida hasta S2), ofertas, candidaturas y landing.

Solo se sirven con sesión; sin ella, a la landing. Los datos los pide cada página a la API
(que aplica RLS), así que aquí no hay datos de nadie. Las direcciones antiguas redirigen (RF-10.1e)."""
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, RedirectResponse

from horma.web.auth.sesion import en_baja, usuaria_de_sesion
from horma.web.services import perfil as servicio_perfil

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"
PAGINAS = {"/politica-nueva": "politica-nueva.html", "/perfil": "perfil.html",
           "/ofertas": "ofertas.html", "/cuenta": "configuracion.html",
           "/candidaturas": "candidaturas.html",
           "/candidaturas/{candidatura_id}": "candidatura.html"}


def _pagina(archivo: str):
    def servir(request: Request):
        usuaria_id = usuaria_de_sesion(request)
        if not usuaria_id:
            return RedirectResponse("/", status_code=302)
        if en_baja(request, usuaria_id):   # RF-15.10
            return RedirectResponse("/recuperar", status_code=302)
        return FileResponse(ESTATICOS / archivo)
    return servir


def _recuperar(request: Request):
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id or not en_baja(request, usuaria_id):
        return RedirectResponse("/", status_code=302)
    return FileResponse(ESTATICOS / "recuperar.html")


def _publica(archivo: str):
    return lambda: FileResponse(ESTATICOS / archivo)


for _ruta, _archivo in {"/privacidad": "privacidad.html", "/proveedores": "proveedores.html",
                        "/aviso-legal": "aviso-legal.html"}.items():   # RF-15.21: sin sesión
    router.add_api_route(_ruta, _publica(_archivo), methods=["GET"], include_in_schema=False)

router.add_api_route("/recuperar", _recuperar, methods=["GET"], include_in_schema=False)


for _ruta, _archivo in PAGINAS.items():
    router.add_api_route(_ruta, _pagina(_archivo), methods=["GET"], include_in_schema=False)


VISTAS_PERFIL = ("por-hacer", "tu-perfil", "documentos", "como-escribes", "entrevista")


def _vista_de_perfil(vista: str, request: Request):
    """RF-20.7 y 20.15: cada vista de Perfil es una dirección de la misma página. Una desconocida, o sin
    perfil todavía (solo «Sube tu CV», sin menú), lleva a `/perfil`."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        return RedirectResponse("/", status_code=302)
    if en_baja(request, usuaria_id):
        return RedirectResponse("/recuperar", status_code=302)
    if vista not in VISTAS_PERFIL or not servicio_perfil.hay_perfil(request.app.state.engine, usuaria_id):
        return RedirectResponse("/perfil", status_code=302)
    return FileResponse(ESTATICOS / "perfil.html")


router.add_api_route("/perfil/{vista}", _vista_de_perfil, methods=["GET"], include_in_schema=False)


def _entrada(request: Request):
    """`/` (RF-10.1d): con sesión, a Ofertas (o a Perfil si aún no hay perfil); sin ella, la landing."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        return FileResponse(ESTATICOS / "index.html")
    if en_baja(request, usuaria_id):
        return RedirectResponse("/recuperar", status_code=302)
    hay_perfil = servicio_perfil.hay_perfil(request.app.state.engine, usuaria_id)
    return RedirectResponse("/ofertas" if hay_perfil else "/perfil", status_code=302)


router.add_api_route("/", _entrada, methods=["GET"], include_in_schema=False)


def _redireccion(destino: str):
    def ir() -> RedirectResponse:
        return RedirectResponse(destino, status_code=308)
    return ir


# Direcciones antiguas (RF-10.1e): marcadores y enlaces de antes siguen funcionando.
for _antigua, _destino in {"/entrar": "/", "/configuracion": "/cuenta", "/cv-base": "/perfil", "/recomendadas": "/ofertas", "/anadir-oferta": "/ofertas#anadir"}.items():  # noqa: E501
    router.add_api_route(_antigua, _redireccion(_destino), methods=["GET"], include_in_schema=False)
