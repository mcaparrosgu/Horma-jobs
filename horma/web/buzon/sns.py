"""La firma de los avisos de Amazon SNS: sin ella, cualquiera podría meter correos por la ruta pública."""
import base64
import re
import urllib.request
from collections.abc import Callable
from urllib.parse import urlsplit

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

_HOST = re.compile(r"^sns\.[a-z0-9-]+\.amazonaws\.com$")
_CAMPOS = {
    "Notification": ("Message", "MessageId", "Subject", "Timestamp", "TopicArn", "Type"),
    "SubscriptionConfirmation": ("Message", "MessageId", "SubscribeURL", "Timestamp", "Token", "TopicArn",
                                 "Type"),
}
_CAMPOS["UnsubscribeConfirmation"] = _CAMPOS["SubscriptionConfirmation"]


def de_amazon(url: str) -> bool:
    partes = urlsplit(url)
    return partes.scheme == "https" and bool(_HOST.match(partes.netloc))


def bajar(url: str) -> bytes:
    if not de_amazon(url):
        raise ValueError("Dirección ajena a Amazon SNS")
    with urllib.request.urlopen(url, timeout=10) as r:  # noqa: S310 - https y host comprobados
        return r.read(100_000)


def texto_firmado(aviso: dict) -> bytes:
    campos = _CAMPOS[aviso["Type"]]
    return "".join(f"{c}\n{aviso[c]}\n" for c in campos if c in aviso).encode()


def firma_valida(aviso: dict, obtener: Callable[[str], bytes] = bajar) -> bool:
    url = str(aviso.get("SigningCertURL", ""))
    if not (de_amazon(url) and url.endswith(".pem")) or aviso.get("Type") not in _CAMPOS:
        return False
    algoritmo = {"1": hashes.SHA1, "2": hashes.SHA256}.get(str(aviso.get("SignatureVersion")))
    if algoritmo is None:
        return False
    try:
        clave = x509.load_pem_x509_certificate(obtener(url)).public_key()
        clave.verify(base64.b64decode(aviso["Signature"]), texto_firmado(aviso), padding.PKCS1v15(),
                     algoritmo())
    except (InvalidSignature, ValueError, KeyError, OSError):
        return False
    return True
