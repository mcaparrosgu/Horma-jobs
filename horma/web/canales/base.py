"""Lo que hace un canal (spec 011, RF-11.17). Añadir uno no toca el resto."""
from collections.abc import Callable
from typing import Protocol

from horma.schemas.envio import Formulario, Respuesta


class FalloDeRed(Exception):
    """El portal no responde. Antes de pulsar se reintenta; después, queda «sin confirmar»."""


class Captcha(Exception):
    """El portal pide un captcha al ir a enviar: no se toca (RF-11.14b)."""


class Canal(Protocol):
    def leer_formulario(self, url: str) -> Formulario: ...

    def enviar(self, url: str, formulario: Formulario, respuestas: list[Respuesta],
               ficheros: dict[str, bytes], al_pulsar: Callable[[], None]) -> object:
        """Rellena y envía. Llama a `al_pulsar` justo antes de pulsar «enviar»: hasta ahí, un fallo se puede
        repetir; desde ahí, no. Devuelve un recibo para `confirmar`."""

    def confirmar(self, recibo: object) -> bytes | None:
        """La captura de la confirmación, o None si el resultado es dudoso."""
