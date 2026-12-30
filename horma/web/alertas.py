"""Alertas de gasto y de errores (RF-4.7b): se crean, se escriben en el log y se envían por correo, como
mucho una por tipo y día. Ni la alerta ni el correo llevan datos personales: solo tipo, valor y umbral."""
import logging
import smtplib
from collections.abc import Callable
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

from sqlalchemy import Engine, text

from horma.config import Ajustes
from horma.web.db import sesion_sistema

log = logging.getLogger("horma.alertas")
ZONA = ZoneInfo("Europe/Madrid")
Enviar = Callable[[str, str, Ajustes], None]


def correo_configurado(a: Ajustes) -> bool:
    return bool(a.smtp_host and a.alertas_correo)


def _formato(tipo: str, valor: float, umbral: float) -> tuple[str, str]:
    if tipo == "ingesta_caida":
        return "La ingesta trae mucho menos", f"{valor:.0f} ofertas (venía trayendo {umbral:.0f})"
    if tipo == "ingesta_pausa":
        return "Fuente de ingesta en pausa", f"{valor:.0f} pasadas fallidas seguidas"
    if tipo == "ingesta_lote_sin_borrar":
        return ("Un lote de Anthropic sin borrar",
                f"{valor:.0f} lote(s) llevan más de {umbral:.0f} h sin borrarse")
    if tipo == "pdf_ilegible":
        return "Un PDF no se lee bien", f"{valor:.0f} PDF con fallos graves de lectura"
    if tipo == "envio_pausa":
        return "Un portal de envío en pausa", f"{valor:.0f} fallo(s) al comprobarlo o al enviar"
    if tipo == "envio_tanda":
        return "La tanda de envíos no ha salido", f"{valor:.0f} tanda(s) con fallo"
    if tipo == "envio_buzon":
        return "El buzón de Horma lleva días callado", f"{valor:.0f} días sin correos"
    if tipo == "envio_limite":
        return "Demasiadas copias de correo", f"{valor:.0f} en una hora (tope {umbral:.0f})"
    if tipo == "envio_avisame":
        return "«Avísame» ha llegado a su tope", f"{valor:.0f} correos de confirmación hoy"
    if tipo == "envio_rebote":
        return "Un correo rebotado o marcado como no deseado", "mira la lista de supresión de SES"
    if tipo == "cobro_importe":   # `umbral`, lo que valía la compra; 0, si no hay ninguna
        esperado = f"la compra era de {umbral:.2f} €" if umbral else "sin ninguna compra"
        return "Un cobro no coincide con su compra", f"cobrado {valor:.2f} € ({esperado})".replace(".", ",")
    if tipo == "cobro_devolucion":   # `valor`, lo que falta devolver; `umbral`, las horas esperadas
        sin = f"{valor:.2f} € sin devolver tras {umbral:.0f} horas"
        return "Una devolución no ha salido", sin.replace(".", ",")
    if tipo == "cobro_pdf":
        return "Un PDF de compra no se ha podido preparar", f"{valor:.0f} confirmación(es) esperando su PDF"
    if tipo == "cobro_disputa":
        en = f"{valor:.2f} € en disputa: se atiende en el panel de Stripe"
        return "Una compra está en disputa", en.replace(".", ",")
    if tipo == "alerta_sin_ofertas":   # `valor`, el tamaño del correo en KB
        return "Una alerta de empleo sin ofertas", f"correo de {valor:.0f} KB"
    if tipo == "alerta_tope":
        return "Tope de ofertas de alertas", f"{valor:.0f} descartadas (tope {umbral:.0f} al día)"
    if tipo == "gasto_dia":
        return "Gasto del día", f"{valor:.4f} USD (umbral {umbral:.4f} USD)"
    if tipo == "tope_usuarias":
        return "Usuarios en su tope", _en_tope(int(valor), int(umbral))
    return "Tasa de errores", f"{valor * 100:.1f} % (umbral {umbral * 100:.1f} %)"


def _en_tope(dia: int, periodo: int) -> str:
    """RF-17.26. En la alerta, `valor` son las del tope del día y `umbral`, las del periodo."""
    n, cual = (dia, "día") if dia else (periodo, "periodo")
    frase = f"Hoy {n} usuario{'s han' if n != 1 else ' ha'} llegado a su tope del {cual}."
    return f"{frase} Al del periodo, {periodo}." if dia and periodo else frase


def _texto_correo(tipo: str, valor: float, umbral: float, a: Ajustes) -> tuple[str, str]:
    nombre, cifras = _formato(tipo, valor, umbral)
    enlace = f"https://{a.horma_dominio}/costes" if a.horma_dominio else "/costes en tu instalación de Horma"
    return f"Horma · alerta: {nombre}", f"{nombre}: {cifras}.\nDetalle: {enlace}\n"


def enviar_correo(asunto: str, cuerpo: str, a: Ajustes) -> None:
    """Correo por SMTP con STARTTLS. Texto fijo: sin datos de usuarias."""
    enviar_a(a.alertas_correo, asunto, cuerpo, a)


def enviar_a(destino: str, asunto: str, cuerpo: str, a: Ajustes,
             adjuntos: tuple[tuple[str, bytes], ...] = ()) -> None:
    """`adjuntos`: pares (nombre, PDF), para los correos del cobro (spec 019)."""
    msg = EmailMessage()
    msg["Subject"], msg["To"] = asunto, destino
    msg["From"] = a.smtp_usuario or a.alertas_correo
    msg.set_content(cuerpo)
    for nombre, pdf in adjuntos:
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=nombre)
    mandar(msg, a)


def mandar(msg: EmailMessage, a: Ajustes) -> None:
    with smtplib.SMTP(a.smtp_host, a.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if a.smtp_usuario:
            smtp.login(a.smtp_usuario, a.smtp_password)
        smtp.send_message(msg)


def _gasto_del_dia(s, dia) -> float:
    return float(s.execute(text("select gasto_del_dia(:d)"), {"d": dia}).scalar_one())


def _errores_ultima_hora(s, ahora: datetime) -> tuple[int, float]:
    n, tasa = s.execute(text("select llamadas, tasa_errores from errores_de_la_hora(:a)"), {"a": ahora}).one()
    return n, float(tasa)


def _ya_hay(s, tipo: str, dia) -> bool:
    return s.execute(text(
        "select 1 from alertas where tipo = :t and (creada_en at time zone 'Europe/Madrid')::date = :d"),
        {"t": tipo, "d": dia}).first() is not None


def avisar_ingesta(s, tipo: str, fuente: str, valor: float, umbral: float) -> None:
    """Aviso de una fuente, como mucho uno por tipo, fuente y día (RF-14.11). El correo lo manda
    `comprobar`."""
    if s.execute(text("select 1 from alertas where tipo=:t and detalle=:d and "
                      "(creada_en at time zone 'Europe/Madrid')::date = (now() at time zone "
                      "'Europe/Madrid')::date"),
                 {"t": tipo, "d": fuente}).first():
        return
    log.warning("ALERTA %s (%s): %s", _formato(tipo, valor, umbral)[0], fuente, _formato(tipo, valor,
        umbral)[1])
    s.execute(text("insert into alertas (tipo, valor, umbral, detalle) values (:t, :v, :u, :d)"),
              {"t": tipo, "v": valor, "u": umbral, "d": fuente})


def avisar_pdf(engine: Engine, claves: list[str]) -> None:
    """Un PDF que se lee mal es un fallo de Horma, no de la usuaria (RF-13.20, S10): una alerta por conjunto
    de fallos y día. Lleva solo las claves de los fallos (texto, orden, contacto…), nunca texto de nadie."""
    with sesion_sistema(engine) as s:
        avisar_ingesta(s, "pdf_ilegible", ",".join(sorted(set(claves))), 1, 0)


def _enviar_pendientes_de_ingesta(s, a: Ajustes, enviar: Enviar) -> None:
    if not correo_configurado(a):
        return
    for f in s.execute(text("select id, tipo, valor, umbral, detalle from alertas "
                            "where (tipo like 'ingesta%' or tipo like 'envio%' or tipo like 'cobro%' "
                            "or tipo like 'alerta%' or tipo = 'pdf_ilegible') "
                            "and not correo_enviado and creada_en > now() - interval '1 day'")
                       ).mappings().all():
        asunto, cuerpo = _texto_correo(f["tipo"], float(f["valor"]), float(f["umbral"]), a)
        try:
            enviar(f"{asunto}: {f['detalle']}", cuerpo, a)
        except Exception as e:  # noqa: BLE001
            log.error("No se pudo enviar el correo de alerta (%s)", type(e).__name__)
            continue
        s.execute(text("update alertas set correo_enviado=true where id=:i"), {"i": f["id"]})


def comprobar(engine: Engine, a: Ajustes, ahora: datetime | None = None,
              enviar: Enviar = enviar_correo) -> list[dict]:
    """Crea las alertas que toquen y devuelve las nuevas (tipo, valor, umbral, correo_enviado)."""
    ahora = (ahora or datetime.now(ZONA)).astimezone(ZONA)
    dia = ahora.date()
    nuevas: list[dict] = []
    with sesion_sistema(engine) as s:
        candidatas: list[tuple[str, float, float]] = []
        _enviar_pendientes_de_ingesta(s, a, enviar)
        gasto = _gasto_del_dia(s, dia)
        if gasto > a.alerta_gasto_dia_usd:
            candidatas.append(("gasto_dia", gasto, a.alerta_gasto_dia_usd))
        n, tasa = _errores_ultima_hora(s, ahora)
        if n >= a.alerta_min_llamadas and tasa > a.alerta_tasa_errores:
            candidatas.append(("tasa_errores", tasa, a.alerta_tasa_errores))
        del_dia, del_periodo = s.execute(text("select * from usuarias_en_tope()")).one()
        if del_dia or del_periodo:
            candidatas.append(("tope_usuarias", del_dia, del_periodo))
        for tipo, valor, umbral in candidatas:
            if _ya_hay(s, tipo, dia):
                continue
            nombre, cifras = _formato(tipo, valor, umbral)
            log.warning("ALERTA %s: %s", nombre, cifras)
            enviado = False
            if correo_configurado(a):
                try:
                    enviar(*_texto_correo(tipo, valor, umbral, a), a)
                    enviado = True
                except Exception as e:  # noqa: BLE001 - un fallo de correo no debe parar el worker
                    log.error("No se pudo enviar el correo de alerta (%s)", type(e).__name__)
            s.execute(text(
                "insert into alertas (tipo, valor, umbral, creada_en, correo_enviado) "
                "values (:t, :v, :u, :c, :e)"),
                {"t": tipo, "v": valor, "u": umbral, "c": ahora, "e": enviado})
            nuevas.append({"tipo": tipo, "valor": valor, "umbral": umbral, "correo_enviado": enviado})
    return nuevas
