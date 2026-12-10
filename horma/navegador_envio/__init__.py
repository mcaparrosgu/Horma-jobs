"""El contenedor `navegador-envio` (spec 011, RF-11.35d): pide a la API, con su clave, el paso de navegador
pendiente, lo hace y devuelve el resultado. No guarda nada y no tiene la base de datos ni la clave del modelo.

Aquí no hay Playwright: quien maneja la página es el `conductor` (`pasos/`), y las pruebas ponen otro."""
import logging
import time
from collections.abc import Callable
from typing import Protocol

from horma.schemas.envio import PORTAL

RUTA = "/api/navegador-envio/pasos"
ESPERA_PERMISO_S = 30.0
log = logging.getLogger("horma.navegador_envio")


class Conductor(Protocol):
    def leer(self, url: str) -> dict:
        """{"html", "captcha"} de la página del formulario."""

    def enviar(self, url: str, respuestas: list[dict], ficheros: dict[str, str],
               pedir_permiso: Callable[[], bool]) -> dict | None:
        """Rellena y, solo con permiso, pulsa. {"captura"} o {"captcha"}; None si no se pulsó."""


class Agente:
    def __init__(self, api, conductor: Conductor, base_api: str, dormir=time.sleep):
        """`api`: un cliente HTTP con la clave puesta y la API como base."""
        self.api, self.conductor, self.dormir = api, conductor, dormir
        self.portal = base_api.rstrip("/") + "/_portal-prueba/"

    def _url(self, url: str) -> str:
        if not url.startswith(PORTAL):   # RT-20, también aquí: ningún portal real tiene pasos
            raise ValueError("destino no admitido")
        return self.portal + url.removeprefix(PORTAL)

    def _permiso(self, ruta: str) -> bool:
        """Avisa de que está listo para pulsar y espera a que el worker diga «pulsa»."""
        if self.api.post(f"{ruta}/listo").status_code != 204:
            return False
        limite = time.monotonic() + ESPERA_PERMISO_S
        while time.monotonic() < limite:
            estado = self.api.get(ruta).raise_for_status().json()["estado"]
            if estado != "listo":
                return estado == "pulsa"
            self.dormir(0.2)
        return False

    def paso(self) -> bool:
        """Hace un paso, si hay alguno."""
        r = self.api.post(RUTA)
        if r.status_code == 204:
            return False
        t = r.raise_for_status().json()
        ruta = f"{RUTA}/{t['envio']}/{t['id']}"
        try:
            url = self._url(t["url"])
            if t["tipo"] == "leer_formulario":
                resultado = self.conductor.leer(url)
            else:
                resultado = self.conductor.enviar(url, t["respuestas"], t["ficheros"],
                                                  lambda: self._permiso(ruta))
        except Exception as e:  # noqa: BLE001 - solo el tipo: un error puede arrastrar lo que se escribió
            log.warning("paso %s fallido (%s)", t["tipo"], type(e).__name__)
            resultado = {"fallo": type(e).__name__}
        if resultado is not None:
            self.api.post(f"{ruta}/resultado", json=resultado)
        return True
