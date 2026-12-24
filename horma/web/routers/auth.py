import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy import text

from horma.config import ajustes
from horma.web import legal
from horma.web.auth.entrada import puede_entrar
from horma.web.auth.sesion import es_admin, exigir_csrf_con_baja, usuaria_actual
from horma.web.db import sesion_sin_usuaria
from horma.web.limites import limite_login
from horma.web.services import candidaturas as servicio_candidaturas
from horma.web.services import contacto
from horma.web.services import cuenta as servicio_cuenta

ESTATICOS = Path(__file__).resolve().parent.parent / "static"
router = APIRouter()


@router.get("/auth/google/login", dependencies=[Depends(limite_login)])
async def login(request: Request):
    return await request.app.state.identidad.redirigir(request, ajustes().google_redirect_uri)


@router.get("/auth/google/callback", dependencies=[Depends(limite_login)])
async def callback(request: Request):
    try:
        sub = await request.app.state.identidad.sub_desde_callback(request)
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001 - estado inválido, código caducado, etc.
        raise HTTPException(status_code=400, detail="No se pudo iniciar sesión") from e
    correo = getattr(request.state, "correo_google", None)   # solo si Google lo dio y está verificado
    if not puede_entrar(sub, correo):  # entrada cerrada (RF-15.1): no se crea ninguna usuaria
        return FileResponse(ESTATICOS / "cerrada.html", status_code=403)
    with sesion_sin_usuaria(request.app.state.engine) as s:
        usuaria_id = s.execute(text("select obtener_o_crear_usuaria(:s)"), {"s": sub}).scalar_one()
    with sesion_sin_usuaria(request.app.state.engine) as s:   # RF-15.16: anota la entrada; dice si hay baja
        s.execute(text("select condiciones_de_cuenta_nueva(:u, :v)"),   # RF-19.22: antes de registrar_entrada
                  {"u": usuaria_id,
                   "v": legal.condiciones(ajustes().cobro_para(sub in ajustes().admins()))["version"]})
        en_baja = s.execute(text("select registrar_entrada(:u, :v)"),
                            {"u": usuaria_id, "v": legal.POLITICA["version"]}).scalar_one()
    contacto.prellenar_correo(request.app.state.engine, usuaria_id, correo)
    nombre = getattr(request.state, "nombre_google", None)
    contacto.prellenar_nombre(request.app.state.engine, usuaria_id, nombre)
    request.session.clear()  # sesión nueva: evita fijación de sesión
    request.session["usuaria_id"] = usuaria_id
    request.session["csrf"] = secrets.token_urlsafe(32)
    if en_baja:   # RF-15.10: ve cuándo se borra y puede recuperarla
        request.session["cuenta_cerrada"] = True
        return RedirectResponse("/recuperar", status_code=302)
    if correo:   # RF-21.21 (D-409): solo en su cookie, ni en la base ni en los registros
        request.session["correo"] = correo
    return RedirectResponse("/", status_code=302)


@router.get("/api/yo")
def yo(request: Request, usuaria_id: int = Depends(usuaria_actual)):
    politica, condiciones = servicio_cuenta.versiones_vistas(request.app.state.engine, usuaria_id)
    admin = es_admin(request)
    vigentes = legal.condiciones(ajustes().cobro_para(admin))
    return {"usuaria_id": usuaria_id, "csrf": request.session["csrf"], "admin": admin,
            "correo": request.session.get("correo"),
            # RF-15.22 y 19.22: lo nuevo se ve antes de seguir.
            "politica_pendiente": politica != legal.POLITICA["version"],
            "condiciones_pendientes": condiciones != vigentes["version"],
            "te_toca": servicio_candidaturas.te_toca(request.app.state.engine, usuaria_id)}   # RF-21.15


@router.post("/auth/logout", status_code=204, dependencies=[Depends(exigir_csrf_con_baja)])
def logout(request: Request) -> Response:
    request.session.clear()
    return Response(status_code=204)
