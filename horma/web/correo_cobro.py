"""Los correos del cobro (spec 019, F): qué dicen. Quién los manda y cuándo, en `services/cobro.py`. La parte
del pago sale de la misma página de las condiciones (RF-19.21), para que no digan cosas distintas."""
import html
import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from horma.config import Ajustes
from horma.web import pdf_cobro
from horma.web.services import presupuesto
from horma.web.services.presupuesto import euros

CONDICIONES = Path(__file__).parent / "static" / "condiciones.html"
ZONA = ZoneInfo("Europe/Madrid")
NOMBRE_PDF = "tu-compra-en-horma.pdf"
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


def bloques_del_pago(valores: dict, a: Ajustes) -> list[pdf_cobro.Bloque]:
    """El bloque del pago de las condiciones, en bloques de texto plano y con los valores puestos."""
    pagina = CONDICIONES.read_text(encoding="utf-8")
    bloque = re.search(r"<!--pago-->(.*?)<!--/pago-->", pagina, flags=re.DOTALL).group(1)
    for clave, valor in valores.items():
        bloque = bloque.replace("{" + clave + "}", str(valor))
    bloque = bloque.replace('<span data-responsable="correo"></span>', html.escape(_responsable(a)["correo"]))
    salida = []
    for etiqueta, texto in re.findall(r"<(h3|p|li)>(.*?)</\1>", bloque, flags=re.DOTALL):
        limpio = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"\s+", " ", texto))).strip()
        salida.append(({"h3": "h", "p": "p", "li": "li"}[etiqueta], limpio))
    return salida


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


def fin_de_pase(hasta: datetime, web: str, ficha: str, a: Ajustes) -> tuple[str, str]:
    """RF-19.12: el aviso de que el pase acaba, con la baja. `ficha` va tras «#», así no llega a los
    registros. De la responsable, solo el correo (S41)."""
    fecha = presupuesto.fecha(hasta.astimezone(ZONA))
    lineas = [
        "Hola:", "",
        f"Tu pase acaba el {fecha}. No te cobramos nada más. Si quieres seguir, puedes comprar otro.", "",
        f"Comprar otro pase: {web}/comprar/pase",
        f"No quiero estos avisos: {web}/aviso#fin-pase={ficha}", "",
        f"Si tienes dudas, escribe a {_responsable(a)['correo']}.", "",
        "Horma",
    ]
    return f"Tu pase de Horma acaba el {fecha}", "\n".join(lineas) + "\n"


def _comprado(compra, valores: dict, hasta: date | None) -> str:
    if compra.producto == "pase":
        hasta_el = f" hasta el {presupuesto.fecha(hasta)}" if hasta else ""
        return f"Ya tienes tu pase: {compra.candidaturas} candidaturas{hasta_el}."
    return f"Ya tienes {compra.candidaturas} candidaturas más: no caducan."


def confirmacion(compra, hasta: date | None, valores: dict, a: Ajustes) -> tuple[str, str]:
    """RF-19.10 (D-450): el correo corto, sin datos de la responsable; lo legal va en el PDF adjunto."""
    asunto = ASUNTOS[compra.producto].format(dias=valores["pase_dias"], n=compra.candidaturas)
    renueva = " Es un solo pago y no se renueva." if compra.producto == "pase" else " Es un solo pago."
    lineas = [
        "Hola:", "", _comprado(compra, valores, hasta),
        f"Has pagado {euros(compra.importe_cent)}, IVA incluido.{renueva}", "",
        f"Ver factura: {compra.factura_url}" if compra.factura_url
        else "Tu factura está en «Tus compras», dentro de «Cuenta».",
    ]
    if a.horma_dominio:
        lineas.append(f"Ir a tu cuenta: {_direccion(a, '/cuenta')}")
    lineas += ["", "En el PDF adjunto tienes los datos de tu compra, las condiciones y la información sobre "
               "el desistimiento.", "", "Horma"]
    return asunto, "\n".join(lineas) + "\n"


def confirmacion_pdf(compra, hasta: date | None, valores: dict, a: Ajustes) -> bytes:
    """El PDF adjunto de RF-19.10: quién vende, lo comprado, las dos casillas, el pago y el desistimiento de
    las condiciones en su versión, los ejemplos y el modelo de formulario."""
    r, n = _responsable(a), compra.candidaturas
    cuando: datetime = compra.pagada_en.astimezone(ZONA)
    comprado = (f"Pase de {valores['pase_dias']} días: {n} candidaturas." if compra.producto == "pase"
                else f"{n} candidaturas que no caducan.")
    bloques: list[pdf_cobro.Bloque] = [
        ("h", "Quién vende"),
        ("p", f"{r['nombre']} (NIF {r['nif']}), {r['domicilio']}. Correo: {r['correo']}."),
        ("h", "Qué has comprado"),
        ("p", comprado),
        ("p", f"Precio: {euros(compra.importe_cent)}, IVA incluido. Un solo pago."),
        ("p", f"Fecha y hora: {presupuesto.fecha(cuando)} de {cuando.year} a las {cuando:%H:%M} "
              "(hora de Madrid)."),
    ]
    if hasta:
        bloques.append(("p", f"Tu pase vale hasta el {presupuesto.fecha(hasta)}."))
    bloques.append(("p", f"Factura: {compra.factura_url}" if compra.factura_url
                    else "Factura: la tienes en «Tus compras», dentro de «Cuenta»."))
    casillas = [("li", f"«{t}»") for t in compra.casillas["textos"]]
    bloques += [("h", "Lo que marcaste antes de pagar"), *casillas,
                ("h", f"El pago y cómo desistir (condiciones de uso, versión {compra.condiciones_version})"),
                *bloques_del_pago(valores, a)]
    if a.horma_dominio:
        bloques += [("p", f"Tu cuenta: {_direccion(a, '/cuenta')}"),
                    ("p", f"Condiciones completas: {_direccion(a, '/condiciones')}")]
    formulario = FORMULARIO.format(atencion=f"{r['nombre']}, {r['domicilio']}, {r['correo']}").split("\n")
    bloques += [("salto", ""), ("h", formulario[0]), *(("p", linea) for linea in formulario[1:])]
    return pdf_cobro.documento("Tu compra en Horma", bloques)
