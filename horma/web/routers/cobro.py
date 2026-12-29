"""Cobro (spec 019): las rutas de compra. Con el cobro apagado para quien pregunta, no existen (RF-19.1)."""
from fastapi import HTTPException, Request

from horma.config import ajustes
from horma.web.auth.sesion import es_admin


def exigir_cobro(request: Request) -> None:
    if not ajustes().cobro_para(es_admin(request)):
        raise HTTPException(status_code=404, detail="Not Found")
