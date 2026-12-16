"""F27 · H9 (RF-15.6, RT-06): si el modelo falla al puntuar un dictado, el registro no guarda su texto: ni el
mensaje del error ni la traza (el `input_value` de Pydantic lleva lo que ella dictó). Sin base: se simulan la
sesión, el presupuesto y el contacto."""
import logging
from contextlib import contextmanager

from horma.llm.gateway import SalidaInvalida
from horma.web.services import entrevista

DICTADO = "trabaje cinco años en la tienda de mi tia lucia fernandez en valencia"


class Rota:
    def generar(self, **kw):
        raise SalidaInvalida(f"1 validation error ... input_value='{DICTADO}', input_type=str")


def test_un_fallo_al_puntuar_no_deja_el_dictado_en_el_registro(monkeypatch, caplog):
    class Presupuesto:
        @staticmethod
        def margen(s, u, tipo):
            return type("Margen", (), {"motivo": None})()

    class Contacto:
        @staticmethod
        def para_el_modelo(s):
            return None

    class Resultado:
        scalar_one = staticmethod(lambda: False)

    monkeypatch.setattr(entrevista, "presupuesto", Presupuesto)
    monkeypatch.setattr(entrevista, "servicio_contacto", Contacto)
    monkeypatch.setattr(entrevista, "_anotar_gasto", lambda *a, **k: None)
    monkeypatch.setattr(entrevista, "text", lambda sql: sql)

    class S:
        def execute(self, *a, **k):
            return Resultado

    @contextmanager
    def sesion_s(engine, usuaria_id):
        yield S()

    monkeypatch.setattr(entrevista, "sesion_de", sesion_s)
    with caplog.at_level(logging.DEBUG):
        # sin signos: el texto tal cual
        assert entrevista.puntuar(None, 1, DICTADO, proveedor=Rota()) == DICTADO
    registro = "\n".join(r.getMessage() + (r.exc_text or "") + str(r.exc_info or "") for r in caplog.records)
    assert caplog.records, "debe quedar constancia del fallo"
    assert "tienda de mi tia" not in registro and "lucia fernandez" not in registro
    for r in caplog.records:
        assert not r.exc_info, "sin traza: el mensaje de la excepción lleva el texto"
