"""El canal del portal de mentira (spec 011, RF-11.16): sin red ni navegador, con el mismo guardia que los
canales de verdad. El de navegador (bloque F) usará las mismas páginas por HTTP."""
from collections.abc import Callable

from horma.schemas.envio import Formulario, Respuesta
from horma.tools.leer_formulario import leer_formulario
from horma.web import portal_prueba
from horma.web.canales.base import FalloDeRed
from horma.web.canales.guardia import PORTAL, exigir_destino


class CanalDeMentira:
    def _variante(self, url: str) -> str:
        exigir_destino(url)
        return url.removeprefix(PORTAL)

    def leer_formulario(self, url: str) -> Formulario:
        variante = self._variante(url)
        if variante == "fallo_antes":
            raise FalloDeRed("el portal no responde")
        return leer_formulario(portal_prueba.pagina(variante), "mentira")

    def enviar(self, url: str, formulario: Formulario, respuestas: list[Respuesta],
               ficheros: dict[str, bytes], al_pulsar: Callable[[], None]) -> object:
        variante = self._variante(url)
        if variante == "fallo_antes":
            raise FalloDeRed("el portal no responde")
        al_pulsar()
        if variante == "fallo_despues":
            raise FalloDeRed("se cortó al enviar")
        return portal_prueba.gracias([r.campo for r in respuestas if r.valor], sorted(ficheros))

    def confirmar(self, recibo: object) -> bytes | None:
        return str(recibo).encode() if "Gracias" in str(recibo) else None
