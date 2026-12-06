"""Cliente de la API de Horma: lo único que el ingestor sabe de la aplicación."""
import time
from collections.abc import Callable

import httpx

from horma.tools import normalizar


class ErrorApi(Exception):
    """La API de Horma respondió con un error."""


# La API limita las peticiones por minuto de cada clave: ante un 429 se espera y se repite, hasta cubrir de
# sobra la ventana de 60 s.
ESPERA_S = 5
REINTENTOS = 15


class ClienteApi:
    """Habla con la API de Horma con la clave de ingesta (Bearer)."""

    def __init__(self, base_url: str, clave: str, http: httpx.Client | None = None,
                 dormir: Callable[[float], None] = time.sleep):
        if not clave:
            raise ValueError("Falta HORMA_CLAVE_INGESTA (créala en el dashboard de ingesta).")
        self.base, self.dormir = base_url.rstrip("/"), dormir
        self.http = http or httpx.Client(timeout=30)
        self.cabeceras = {"Authorization": f"Bearer {clave}"}

    def _pedir(self, metodo: str, ruta: str, **kw) -> httpx.Response:
        for intento in range(REINTENTOS + 1):
            r = self.http.request(metodo, f"{self.base}{ruta}", headers=self.cabeceras, **kw)
            if r.status_code != 429 or intento == REINTENTOS:
                break
            self.dormir(ESPERA_S)
        if r.status_code >= 400:
            raise ErrorApi(f"{metodo} {ruta} → {r.status_code}: {r.text[:200]}")
        return r

    def empezar(self, fuente: str, limite: int) -> dict:
        return self._pedir("POST", "/api/ingesta/ejecuciones",
                           json={"fuente": fuente, "limite": limite}).json()

    def reclamar(self, navegador: bool = False) -> dict | None:
        r = self._pedir("POST", "/api/ingesta/reclamar", params={"navegador": True} if navegador else None)
        return None if r.status_code == 204 else r.json()

    @staticmethod
    def _cuerpo(oferta: normalizar.OfertaNormalizada, fuente: str, extra: dict | None) -> dict:
        return {"texto": oferta.texto, "fuente": fuente, "id_externo": oferta.id_externo, "url": oferta.url,
                "caduca_en": oferta.caduca.isoformat() if oferta.caduca else None, **(extra or {})}

    def publicar(self, oferta: normalizar.OfertaNormalizada, fuente: str, extra: dict | None = None) -> dict:
        return self._pedir("POST", "/ofertas", json=self._cuerpo(oferta, fuente, extra)).json()

    def publicar_lote(self, fuente: str,
                      items: list[tuple[normalizar.OfertaNormalizada, dict | None]]) -> list[dict]:
        """Hasta ~100 ofertas en una petición (D-248). Un resultado por oferta, en su orden; si una falla, su
        resultado trae `error` y las demás siguen."""
        cuerpo = {"ofertas": [self._cuerpo(o, fuente, extra) for o, extra in items]}
        return self._pedir("POST", "/ofertas/lote", json=cuerpo).json()["resultados"]

    def conocidas(self, fuente: str) -> dict:
        """Ofertas ya guardadas (id_externo → huella) y el estado incremental de la fuente (RT-18)."""
        return self._pedir("GET", f"/api/ingesta/fuentes/{fuente}/conocidas").json()

    def guardar_estado(self, fuente: str, estado: dict) -> None:
        self._pedir("PUT", f"/api/ingesta/fuentes/{fuente}/estado", json={"estado_incremental": estado})

    def parar(self, fuente: str, motivo: str) -> None:
        """La fuente deja de ser apta: se desactiva hasta que la revise la administradora (RT-17)."""
        self._pedir("POST", f"/api/ingesta/fuentes/{fuente}/parar", json={"motivo": motivo})

    def cerrar(self, ejecucion_id: int, **numeros) -> None:
        self._pedir("POST", f"/api/ingesta/ejecuciones/{ejecucion_id}/fin", json=numeros)

    def pedir_calificacion(self, url: str) -> dict:
        return self._pedir("POST", "/api/fuentes/calificaciones", json={"url": url}).json()

    def catalogo(self) -> dict:
        """Ofertas comunes, sin datos personales (`GET /api/catalogo`)."""
        return self._pedir("GET", "/api/catalogo").json()

    def medicion_destinos(self) -> dict:
        return self._pedir("GET", "/api/admin/envios/medicion", timeout=300).json()

    def calificacion(self, calificacion_id: int) -> dict:
        return self._pedir("GET", f"/api/fuentes/calificaciones/{calificacion_id}").json()
