"""El canal de navegador (spec 011, RF-11.17b y 11.35d), visto desde el `worker`: deja cada paso en la fila
del envío y espera a que el contenedor `navegador-envio` lo haga. Aquí no hay Playwright ni red.

El permiso para pulsar lo da este lado: el navegador avisa de que está listo, `al_pulsar` pasa el envío a
`enviando` (o lo para) y solo entonces se le contesta «pulsa». Así, sin respuesta antes de pulsar es un fallo
que se puede repetir; después, un envío sin confirmar (RF-11.14)."""
import base64
import time
import uuid
from collections.abc import Callable

from sqlalchemy import Engine

from horma.schemas.envio import Formulario, Respuesta, portal_de_url
from horma.tools.leer_formulario import leer_formulario
from horma.web.canales.base import Captcha, FalloDeRed
from horma.web.canales.guardia import exigir_destino
from horma.web.db import sesion_de
from horma.web.repositories import envios as repo


class CanalNavegador:
    ESPERA_S = 90.0   # por cada respuesta del navegador
    CADA_S = 0.5

    def __init__(self, engine: Engine, usuaria_id: int, envio_id: int):
        self.engine, self.usuaria_id, self.envio_id = engine, usuaria_id, envio_id

    def _poner(self, paso: dict | None) -> None:
        with sesion_de(self.engine, self.usuaria_id) as s:
            repo.envio(s, self.envio_id)   # cierra el paso a quien lo esté tocando
            repo.fijar_paso(s, self.envio_id, paso)

    def _esperar(self, paso_id: str, *estados: str) -> dict:
        limite = time.monotonic() + self.ESPERA_S
        while time.monotonic() < limite:
            with sesion_de(self.engine, self.usuaria_id) as s:
                paso = repo.paso(s, self.envio_id)
            if paso is None or paso["id"] != paso_id:
                break
            if paso["estado"] in estados:
                return paso
            time.sleep(self.CADA_S)
        self._poner(None)   # anulado: si el navegador aparece tarde, ya no hace nada
        raise FalloDeRed("el navegador no contesta")

    def _pedir(self, tipo: str, url: str) -> dict:
        exigir_destino(url)
        paso = {"id": uuid.uuid4().hex, "tipo": tipo, "url": url, "estado": "pedido"}
        self._poner(paso)
        return paso

    def _resultado(self, paso: dict) -> dict:
        self._poner(None)
        resultado = paso["resultado"]
        if resultado.get("fallo"):
            raise FalloDeRed(resultado["fallo"])
        return resultado

    def leer_formulario(self, url: str) -> Formulario:
        paso = self._pedir("leer_formulario", url)
        resultado = self._resultado(self._esperar(paso["id"], "hecho"))
        formulario = leer_formulario(resultado.get("html") or "", portal_de_url(url))
        return formulario.model_copy(update={"captcha": formulario.captcha or bool(resultado.get("captcha"))})

    def enviar(self, url: str, formulario: Formulario, respuestas: list[Respuesta],
               ficheros: dict[str, bytes], al_pulsar: Callable[[], None]) -> object:
        """Respuestas y PDF los recompone la API desde la fila al entregar el paso: aquí no se copian."""
        paso = self._pedir("enviar", url)
        paso = self._esperar(paso["id"], "listo", "hecho")
        if paso["estado"] == "listo":
            try:
                al_pulsar()
            except Exception:
                self._poner(None)
                raise
            self._poner({**paso, "estado": "pulsa"})
            paso = self._esperar(paso["id"], "hecho")
        resultado = self._resultado(paso)
        if resultado.get("captcha"):
            raise Captcha
        return resultado.get("captura")

    def confirmar(self, recibo: object) -> bytes | None:
        return base64.b64decode(str(recibo)) if recibo else None
