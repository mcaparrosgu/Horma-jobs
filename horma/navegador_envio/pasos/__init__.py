"""Pasos fijos por portal (RF-11.17b y 11.40): sin modelo. Cada dirección va con los de su portal."""
from collections.abc import Callable

from horma.navegador_envio.pasos.comun import Conductor
from horma.navegador_envio.pasos.mentira import ConductorDeMentira
from horma.navegador_envio.pasos.teamtailor import ConductorDeTeamtailor
from horma.schemas.envio import PORTAL, portal_de_url


class ConductorPorPortal:
    def __init__(self, base_api: str):
        self.conductores = {"mentira": ConductorDeMentira(base_api),
                            "teamtailor": ConductorDeTeamtailor(base_api)}

    def de(self, url: str) -> Conductor:
        return self.conductores[portal_de_url(PORTAL + url.split("/_portal-prueba/", 1)[-1])]

    def leer(self, url: str) -> dict:
        return self.de(url).leer(url)

    def enviar(self, url: str, respuestas: list[dict], ficheros: dict[str, str],
               pedir_permiso: Callable[[], bool]) -> dict | None:
        return self.de(url).enviar(url, respuestas, ficheros, pedir_permiso)
