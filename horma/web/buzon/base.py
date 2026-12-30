"""Lo común a los buzones: leer lo que llegó y componer la copia para ella (RF-11.18b). Horma no abre
enlaces ni adjuntos (RF-11.19c): el cuerpo pasa tal cual."""
import re
from dataclasses import dataclass
from email import message_from_bytes, policy
from email.header import decode_header, make_header
from email.message import Message
from email.utils import formataddr, getaddresses, parseaddr
from typing import Protocol

# Solo pasa lo que describe el mensaje: ni rutas, ni firmas, ni identificadores del original.
_CONSERVAR = ("subject", "date", "mime-version", "content-type", "content-transfer-encoding",
              "content-disposition")
_PARA = re.compile(r"\bfor\s+<?([^\s<>;]+@[^\s<>;]+)>?", re.IGNORECASE)


class Buzon(Protocol):
    def claves(self) -> list[str]: ...
    def leer(self, clave: str) -> bytes: ...
    def copiar(self, mensaje: bytes, destino: str) -> None: ...


@dataclass(frozen=True)
class Correo:
    remitente: str           # dirección de quien escribe
    nombre: str              # su nombre visible
    responder_a: str
    asunto: str
    cuerpo: str              # el texto, sin adjuntos
    destinatarios: tuple[str, ...]
    virus: bool
    autenticacion: str = ""  # el primer `Authentication-Results`: el que antepone SES (RF-11.36)


def _texto(valor) -> str:
    try:
        return str(make_header(decode_header(str(valor or "")))).strip()
    except (LookupError, ValueError):
        return str(valor or "").strip()


def _cuerpo(crudo: bytes) -> str:
    parte = message_from_bytes(crudo, policy=policy.default).get_body(preferencelist=("plain", "html"))
    if parte is None:
        return ""
    try:
        texto = parte.get_content()
    except (LookupError, ValueError):
        return ""
    if parte.get_content_subtype() == "html":
        texto = re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", texto)
    return texto.replace("\x00", "")[:20000]


def leer_correo(crudo: bytes) -> Correo:
    m = message_from_bytes(crudo, policy=policy.compat32)
    nombre, remitente = parseaddr(str(m.get("From", "")))
    _, responder = parseaddr(str(m.get("Reply-To", "")))
    para = [str(v) for c in ("To", "Cc", "Delivered-To") for v in m.get_all(c, [])]
    destinos = [d for _, d in getaddresses(para) if d]
    for recibido in m.get_all("Received", []):   # SES añade aquí el destinatario real (copia oculta)
        destinos += _PARA.findall(str(recibido))
    return Correo(
        remitente=remitente, nombre=_texto(nombre), responder_a=responder or remitente,
        asunto=_texto(m.get("Subject")), cuerpo=_cuerpo(crudo),
        destinatarios=tuple(dict.fromkeys(d.casefold() for d in destinos)),
        virus=str(m.get("X-SES-Virus-Verdict", "")).strip().upper() == "FAIL",
        autenticacion=" ".join(str(m.get("Authentication-Results", "")).split()))


def componer_copia(crudo: bytes, direccion_horma: str, destino: str) -> bytes:
    """El mismo mensaje, desde el dominio de Horma (DMARC no deja conservar el original) y con «Responder a»
    quien lo escribió."""
    original: Message = message_from_bytes(crudo, policy=policy.compat32)
    leido = leer_correo(crudo)
    for cabecera in {k.lower() for k in original.keys()} - set(_CONSERVAR):
        del original[cabecera]
    quien = f"{leido.nombre or leido.remitente} (vía Horma)"
    original["From"] = formataddr((quien, direccion_horma), "utf-8")
    original["To"] = destino
    if leido.responder_a:
        original["Reply-To"] = leido.responder_a
    original["Auto-Submitted"] = "auto-forwarded"   # que ningún contestador responda en bucle
    return original.as_bytes()
