"""Dependencias de sesión: usuaria actual, protección CSRF y rol de administradora."""
import hmac

from fastapi import Depends, HTTPException, Request
from sqlalchemy import text

from horma.config import ajustes
from horma.web.db import sesion_de


def usuaria_de_sesion(request: Request) -> int | None:
    """La usuaria de la cookie, solo si sigue en la base. Si ya no existe, la sesión se borra."""
    usuaria_id = request.session.get("usuaria_id")
    if not usuaria_id:
        return None
    with sesion_de(request.app.state.engine, usuaria_id) as s:
        consulta = text("select 1 from usuarias where id = :u")
        existe = s.execute(consulta, {"u": usuaria_id}).scalar_one_or_none()
    if not existe:
        request.session.clear()
        return None
    return usuaria_id


def usuaria_con_baja(request: Request) -> int:
    """La usuaria de la sesión, aunque su cuenta esté cerrada: solo para ver su baja y recuperarla."""
    usuaria_id = usuaria_de_sesion(request)
    if not usuaria_id:
        raise HTTPException(status_code=401, detail="Sin sesión")
    return usuaria_id


def en_baja(request: Request, usuaria_id: int) -> bool:
    """F27 H5 (RF-15.10): la baja se lee de la base en cada petición, no de la cookie de quien la pidió,
    así que cierra también las otras sesiones. La marca de la cookie se pone al día para las pantallas."""
    with sesion_de(request.app.state.engine, usuaria_id) as s:
        cerrada = bool(s.execute(text("select cuenta_cerrada(:u)"), {"u": usuaria_id}).scalar_one())
    if cerrada:
        request.session["cuenta_cerrada"] = True
        request.session.pop("correo", None)   # D-409: con la baja pedida, fuera de la cookie
    else:
        request.session.pop("cuenta_cerrada", None)
    return cerrada


def usuaria_actual(request: Request) -> int:
    usuaria_id = usuaria_con_baja(request)
    if en_baja(request, usuaria_id):   # RF-15.10: con la baja pedida, solo puede recuperarla
        raise HTTPException(status_code=403, detail="Cuenta cerrada")
    return usuaria_id


def _csrf_valido(request: Request) -> None:
    esperado = request.session.get("csrf", "")
    recibido = request.headers.get("x-csrf-token", "")
    if not esperado or not hmac.compare_digest(esperado, recibido):
        raise HTTPException(status_code=403, detail="CSRF no válido")


def exigir_csrf(request: Request, _usuaria: int = Depends(usuaria_actual)) -> None:
    _csrf_valido(request)


def exigir_csrf_con_baja(request: Request, _usuaria: int = Depends(usuaria_con_baja)) -> None:
    _csrf_valido(request)


def es_admin(request: Request) -> bool:
    """Se comprueba en la base en cada petición (RF-15.25): la cookie no lleva el identificador de Google, y
    quitar a alguien de `HORMA_ADMINS` le cierra el panel en la siguiente petición."""
    usuaria_id = request.session.get("usuaria_id")
    if not usuaria_id or not ajustes().admins():
        return False
    with sesion_de(request.app.state.engine, usuaria_id) as s:
        sub = s.execute(text("select google_sub from usuarias where id = :u"),
                        {"u": usuaria_id}).scalar_one_or_none()
    return bool(sub) and sub in ajustes().admins()


def exigir_admin(request: Request, _usuaria: int = Depends(usuaria_actual)) -> None:
    """RF-1.10: el dashboard de ingesta es solo para las cuentas de HORMA_ADMINS."""
    if not es_admin(request):
        raise HTTPException(status_code=403, detail="Solo para administradoras")


def exigir_admin_con_csrf(request: Request, _a: None = Depends(exigir_admin),
                          _c: None = Depends(exigir_csrf)) -> None:
    """Cambios desde el dashboard: administradora y CSRF."""
