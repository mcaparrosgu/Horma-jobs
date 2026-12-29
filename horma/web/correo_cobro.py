"""Los correos del cobro (spec 019, F): qué dicen. Quién los manda y cuándo, en `services/cobro.py`. La parte
del pago sale de la misma página de las condiciones (RF-19.21), para que no digan cosas distintas."""
import html
import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from horma.config import Ajustes
from horma.web.services import presupuesto
from horma.web.services.presupuesto import euros

CONDICIONES = Path(__file__).parent / "static" / "condiciones.html"
ZONA = ZoneInfo("Europe/Madrid")
POR_COMPLETAR = "(por completar antes de abrir Horma)"
ASUNTOS = {"pase": "Tu compra en Horma: pase de {dias} días",
           "paquete": "Tu compra en Horma: {n} candidaturas"}
ASUNTO_ACUSE = {"pase": "Has desistido de tu compra en Horma: pase de {dias} días",
                "paquete": "Has desistido de tu compra en Horma: {n} candidaturas"}
# Anexo I, B, del texto refundido de la ley de consumidores (BOE-A-2007-20555), literal; solo se rellena a
# quién va dirigido.
FORMULARIO = (
    "B. Modelo de formulario de desistimiento\n"
    "(sólo debe cumplimentar y enviar el presente formulario si desea desistir del contrato)\n"
    "– A la atención de {atencion}:\n"
    "– Por la presente le comunico/comunicamos (*) que desisto de mi/desistimos de nuestro (*) contrato de "
    "venta del siguiente bien/prestación del siguiente servicio (*)\n"
    "– Pedido el/recibido el (*)\n"
    "– Nombre del consumidor y usuario o de los consumidores y usuarios\n"
    "– Domicilio del consumidor y usuario o de los consumidores y usuarios\n"
    "– Firma del consumidor y usuario o de los consumidores y usuarios (solo si el presente formulario se "
    "presenta en papel)\n"
    "– Fecha\n"
    "(*) Táchese lo que no proceda.")


def _responsable(a: Ajustes) -> dict[str, str]:
    datos = {"nombre": a.horma_responsable_nombre, "nif": a.horma_responsable_nif,
             "domicilio": a.horma_responsable_domicilio, "correo": a.horma_responsable_correo}
    return {k: v or POR_COMPLETAR for k, v in datos.items()}


def _direccion(a: Ajustes, ruta: str) -> str:
    return f"https://{a.horma_dominio}{ruta}"


def parte_del_pago(valores: dict, a: Ajustes) -> str:
    """El bloque del pago de las condiciones, en texto plano y con los valores puestos."""
    pagina = CONDICIONES.read_text(encoding="utf-8")
    bloque = re.search(r"<!--pago-->(.*?)<!--/pago-->", pagina, flags=re.DOTALL).group(1)
    for clave, valor in valores.items():
        bloque = bloque.replace("{" + clave + "}", str(valor))
    bloque = bloque.replace('<span data-responsable="correo"></span>', html.escape(_responsable(a)["correo"]))
    bloque = re.sub(r"\s+", " ", bloque).replace("<li>", "\n- ").replace("<h3>", "\n\n")
    bloque = re.sub(r"</(p|h3|ul)>", "\n", bloque)
    lineas = (linea.strip() for linea in html.unescape(re.sub(r"<[^>]+>", "", bloque)).split("\n"))
    return "\n".join(linea for linea in lineas if linea)


def acuse(compra, dias_pase: int, a: Ajustes) -> tuple[str, str]:
    """RF-19.16 (art. 106 bis): el acuse del desistimiento, con la fecha y la hora, lo desistido y lo
    devuelto.
    `compra` es su fila; `quitadas`, lo que se quitó de un paquete."""
    r, n = _responsable(a), compra.candidaturas
    asunto = ASUNTO_ACUSE[compra.producto].format(dias=dias_pase, n=n)
    desistido = f"Pase de {dias_pase} días: {n} candidaturas." if compra.producto == "pase" \
        else f"{n} candidaturas."
    cuando: datetime = compra.desistida_en.astimezone(ZONA)
    comprada: datetime = compra.pagada_en.astimezone(ZONA)
    consecuencia = "Todo lo que has hecho sigue aquí."
    if compra.producto == "pase":
        consecuencia = f"Tu pase acaba ahora; {consecuencia[0].lower()}{consecuencia[1:]}"
    elif compra.quitadas:
        consecuencia = (f"Se han quitado las {compra.quitadas} candidaturas que no habías usado; "
                        f"{consecuencia[0].lower()}{consecuencia[1:]}")
    lineas = [
        "Hola:", "", "Hemos recibido tu desistimiento. Este correo es el acuse de recibo.", "",
        "Qué has desistido", desistido,
        f"Precio: {euros(compra.importe_cent)}, IVA incluido. Comprado el {presupuesto.fecha(comprada)} de "
        f"{comprada.year}.",
        f"Fecha y hora del desistimiento: {presupuesto.fecha(cuando)} de {cuando.year} a las {cuando:%H:%M} "
        "(hora de Madrid).", "",
        "Lo que se devuelve",
        f"{euros(compra.devuelto_cent)}, al mismo medio de pago, en 14 días como máximo. Es el precio menos "
        "las candidaturas que ya habías usado.",
        consecuencia, "",
        f"Si tienes dudas, escribe a {r['correo']}.",
    ]
    return asunto, "\n".join(lineas) + "\n"


def confirmacion(compra, hasta: date | None, valores: dict, a: Ajustes) -> tuple[str, str]:
    """RF-19.10. `compra` es su fila; `hasta`, cuándo acaba el pase que ha comprado."""
    r, n = _responsable(a), compra.candidaturas
    asunto = ASUNTOS[compra.producto].format(dias=valores["pase_dias"], n=n)
    comprado = (f"Pase de {valores['pase_dias']} días: {n} candidaturas." if compra.producto == "pase"
                else f"{n} candidaturas que no caducan.")
    cuando: datetime = compra.pagada_en.astimezone(ZONA)
    precio = f"{compra.importe_cent // 100},{compra.importe_cent % 100:02d} €"
    lineas = [
        "Hola:", "", "Esta es la confirmación de tu compra en Horma.", "",
        "Quién vende",
        f"{r['nombre']} (NIF {r['nif']}), {r['domicilio']}. Correo: {r['correo']}.", "",
        "Qué has comprado", comprado,
        f"Precio: {precio}, IVA incluido. Un solo pago.",
        f"Fecha y hora: {presupuesto.fecha(cuando)} de {cuando.year} a las {cuando:%H:%M} (hora de Madrid).",
    ]
    if hasta:
        lineas.append(f"Tu pase vale hasta el {presupuesto.fecha(hasta)}.")
    lineas += [
        f"Factura: {compra.factura_url}" if compra.factura_url
        else "Factura: la tienes en «Tus compras», dentro de «Cuenta».", "",
        "Lo que marcaste antes de pagar", *(f"- «{t}»" for t in compra.casillas["textos"]), "",
        f"El pago y cómo desistir (condiciones de uso, versión {compra.condiciones_version})",
        parte_del_pago(valores, a), "",
        *([f"Tu cuenta: {_direccion(a, '/cuenta')}",
           f"Condiciones completas: {_direccion(a, '/condiciones')}", ""] if a.horma_dominio else []),
        FORMULARIO.format(atencion=f"{r['nombre']}, {r['domicilio']}, {r['correo']}"),
    ]
    return asunto, "\n".join(lineas) + "\n"
