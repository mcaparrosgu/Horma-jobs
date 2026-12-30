"""El canal del portal de prueba (spec 011, RF-11.16 y 11.38): sin red ni navegador, con el mismo guardia que
los canales de verdad. El de navegador (bloque F) usa las mismas páginas por HTTP."""
from collections.abc import Callable

from horma.schemas.envio import COPIAS, Formulario, Respuesta, portal_de_url
from horma.tools.leer_formulario import leer_formulario
from horma.web import portal_prueba
from horma.web.canales.base import FalloDeRed
from horma.web.canales.guardia import PORTAL, exigir_destino
from horma.web.portal_prueba import teamtailor


class CanalDeMentira:
    def _destino(self, url: str) -> tuple[str, str]:
        """(portal, variante) de una dirección admitida."""
        exigir_destino(url)
        portal = portal_de_url(url)
        return portal, url.removeprefix(PORTAL + COPIAS[portal])

    def leer_formulario(self, url: str) -> Formulario:
        portal, variante = self._destino(url)
        if variante == "fallo_antes":
            raise FalloDeRed("el portal no responde")
        pagina = teamtailor.pagina if portal == "teamtailor" else portal_prueba.pagina
        return leer_formulario(pagina(variante), portal)

    def enviar(self, url: str, formulario: Formulario, respuestas: list[Respuesta],
               ficheros: dict[str, bytes], al_pulsar: Callable[[], None]) -> object:
        portal, variante = self._destino(url)
        if variante == "fallo_antes":
            raise FalloDeRed("el portal no responde")
        al_pulsar()
        if variante == "fallo_despues":
            raise FalloDeRed("se cortó al enviar")
        campos = [r.campo for r in respuestas if r.valor]
        if portal == "teamtailor":
            return teamtailor.gracias(campos)
        return portal_prueba.gracias(campos, sorted(ficheros))

    def confirmar(self, recibo: object) -> bytes | None:
        return str(recibo).encode() if "Gracias" in str(recibo) else None
