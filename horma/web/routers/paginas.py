"""Páginas de la usuaria: perfil, CV base (escondida hasta S2), ofertas, candidaturas y landing.

Solo se sirven con sesión; sin ella, a la landing. Los datos los pide cada página a la API
(que aplica RLS), así que aquí no hay datos de nadie. Las direcciones antiguas redirigen (RF-10.1e)."""
import re
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

from horma.config import ajustes
from horma.web.auth.sesion import en_baja, es_admin, usuaria_de_sesion
from horma.web.services import cobro, topes
from horma.web.services import perfil as servicio_perfil

router = APIRouter()
ESTATICOS = Path(__file__).resolve().parent.parent / "static"
PAGINAS = {"/politica-nueva": "politica-nueva.html", "/perfil": "perfil.html",
           "/ofertas": "ofertas.html", "/cuenta": "configuracion.html",
           "/envio-automatico": "envio-automatico.html",
           "/alertas-de-empleo": "alertas-empleo.html",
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
                        "/aviso-legal": "aviso-legal.html",
                        "/aviso": "aviso.html"}.items():   # RF-15.21 y RF-21.52: sin sesión
    router.add_api_route(_ruta, _publica(_archivo), methods=["GET"], include_in_schema=False)

router.add_api_route("/recuperar", _recuperar, methods=["GET"], include_in_schema=False)


def _condiciones(request: Request):
    """RF-19.20 y 19.21: sin sesión. El servidor quita el bloque que no toca, para que con el cobro apagado no
    salgan precios ni en el código de la página, y pone los valores de cada plan."""
    fuera = "sin-pago" if ajustes().cobro_para(es_admin(request)) else "pago"
    html = (ESTATICOS / "condiciones.html").read_text(encoding="utf-8")
    html = re.sub(rf"<!--{fuera}-->.*?<!--/{fuera}-->", "", html, flags=re.DOTALL)
    planes = topes.valores_publicos(request.app.state.engine)
    precios = cobro.valores_de_condiciones(request.app.state.engine, planes["pase_candidaturas"])
    for clave, valor in {**planes, **precios}.items():
        html = html.replace("{" + clave + "}", str(valor))
    return HTMLResponse(html)


router.add_api_route("/condiciones", _condiciones, methods=["GET"], include_in_schema=False)


for _ruta, _archivo in PAGINAS.items():
    router.add_api_route(_ruta, _pagina(_archivo), methods=["GET"], include_in_schema=False)


VISTAS_PERFIL = ("documentos", "como-escribes")


def _vista_de_perfil(vista: str, request: Request):
    """RF-21.17: cada pestaña de Perfil es una dirección de la misma página (la primera, `/perfil`). Una
    desconocida, o sin perfil todavía (solo «Sube tu CV», sin pestañas), lleva a `/perfil`."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        return RedirectResponse("/", status_code=302)
    if en_baja(request, usuaria_id):
        return RedirectResponse("/recuperar", status_code=302)
    if vista not in VISTAS_PERFIL or not servicio_perfil.hay_perfil(request.app.state.engine, usuaria_id):
        return RedirectResponse("/perfil", status_code=302)
    return FileResponse(ESTATICOS / "perfil.html")


def _entrevista(request: Request):
    """RF-21.16: la entrevista, en su página. Sin perfil todavía no hay entrevista: a «Sube tu CV»."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        return RedirectResponse("/", status_code=302)
    if en_baja(request, usuaria_id):
        return RedirectResponse("/recuperar", status_code=302)
    if not servicio_perfil.hay_perfil(request.app.state.engine, usuaria_id):
        return RedirectResponse("/perfil", status_code=302)
    return FileResponse(ESTATICOS / "entrevista.html")


router.add_api_route("/entrevista", _entrevista, methods=["GET"], include_in_schema=False)
router.add_api_route("/perfil/entrevista", lambda: RedirectResponse("/entrevista", status_code=308),
                     methods=["GET"], include_in_schema=False)
router.add_api_route("/perfil/por-hacer", lambda: RedirectResponse("/perfil", status_code=308),
                     methods=["GET"], include_in_schema=False)
router.add_api_route("/perfil/{vista}", _vista_de_perfil, methods=["GET"], include_in_schema=False)


def _entrada(request: Request):
    """`/` (RF-10.1d): con sesión, a Ofertas (o a Perfil si aún no hay perfil); sin ella, la landing."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
        for clave, valor in cobro.precios_publicos(request.app.state.engine).items():   # spec 019
            html = html.replace("{" + clave + "}", valor)
        return HTMLResponse(html)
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
