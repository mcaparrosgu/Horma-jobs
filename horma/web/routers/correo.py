"""El aviso web de Amazon SNS cuando llega un correo (spec 011, bloque G). Sin sesión: lo protegen la firma
de SNS y que el tema sea el nuestro."""
import json
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from horma.config import Ajustes, ajustes
from horma.web.buzon import crear, sns
from horma.web.services import avisame, correo_ofertas
from horma.web.services import correo as servicio

router = APIRouter()
RUTA = "/api/correo/entrante"


@lru_cache(maxsize=4)
def _certificado(url: str) -> bytes:
    return sns.bajar(url)


async def _cuerpo(request: Request) -> bytes:
    return await request.body()   # SNS lo manda como texto, no como JSON


@router.post(RUTA, status_code=204)
def entrante(request: Request, cuerpo: bytes = Depends(_cuerpo)) -> Response:
    a = ajustes()
    if a.horma_buzon != "ses" or not a.horma_sns_tema:
        raise HTTPException(status_code=404, detail="No hay buzón configurado")
    try:
        aviso = json.loads(cuerpo)
    except ValueError:
        aviso = None
    if not isinstance(aviso, dict):
        raise HTTPException(status_code=400, detail="Aviso ilegible")
    if aviso.get("TopicArn") != a.horma_sns_tema or not sns.firma_valida(aviso, _certificado):
        raise HTTPException(status_code=403, detail="Firma no válida")
    if aviso["Type"] == "SubscriptionConfirmation":
        sns.bajar(aviso["SubscribeURL"])
    elif aviso["Type"] == "Notification":
        _notificacion(request.app.state.engine, a, json.loads(aviso["Message"]))
    return Response(status_code=204)


def _notificacion(engine, a: Ajustes, mensaje: dict) -> None:
    tipo = mensaje.get("notificationType") or mensaje.get("eventType")
    if tipo in ("Bounce", "Complaint"):
        servicio.rebote(engine)
        detalle = mensaje.get("bounce") or mensaje.get("complaint") or {}
        afectados = detalle.get("bouncedRecipients") or detalle.get("complainedRecipients") or []
        direcciones = [d["emailAddress"] for d in afectados]
        avisame.borrar_rebotados(engine, direcciones)  # RF-21.55
        correo_ofertas.rebotados(engine, direcciones)  # RF-15.34
    if tipo != "Received":
        return
    accion = mensaje["receipt"]["action"]
    buzon = crear(a)
    if buzon is None or accion.get("bucketName") != a.horma_s3_correo:
        return
    clave = accion["objectKey"]
    servicio.procesar_correo(engine, buzon, clave, buzon.leer(clave),
                             destinatarios=tuple(mensaje["receipt"].get("recipients", [])), a=a)
