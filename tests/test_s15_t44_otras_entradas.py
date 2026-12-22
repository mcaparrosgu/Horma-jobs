"""Spec 015 · T44: el filtro llega también a la edición del perfil, a «ideas para medir logros» y a «Volver a
leer»."""

from horma.web.queue import worker
from horma.web.services import ideas_logros
from horma.web.services.perfil import _actividad_nueva, _sin_sensibles


def test_al_editar_el_perfil_vale_el_filtro_de_la_subida():
    assert _sin_sensibles({"puesto": "Camarera", "descripcion": "Estuve de baja por ansiedad"}) == (
        {"puesto": "Camarera", "descripcion": None}, True)
    p = {"actividades": [], "periodos_cubiertos": []}
    assert _actividad_nueva(p, {"descripcion": "He estado de baja", "inicio": "2020"})
    assert p["actividades"] == [] and p["periodos_cubiertos"]


def test_ideas_no_manda_al_modelo_lo_delicado(monkeypatch):
    visto = []
    monkeypatch.setattr(ideas_logros.IdeasLogros, "run", lambda e, proveedor=None: visto.append(e))
    monkeypatch.setattr(ideas_logros.repo, "guardadas", lambda s, c: None)
    monkeypatch.setattr(ideas_logros, "sesion_de", lambda *_: __import__("contextlib").nullcontext())
    r = ideas_logros.ideas(None, 1, "Tengo TDAH", "Atención en sala")
    assert visto == [] and r["del_puesto"] == [] and r["generales"]


def test_releer_no_manda_al_modelo_lo_delicado_y_no_cambia_el_texto(monkeypatch):
    visto = {}

    class Flujo:
        def run(self, estado):
            visto.update(estado)
            return {**estado, "lectura_ia": [], "preguntas_persona": []}

    monkeypatch.setattr(worker.releer, "crear", lambda proveedor=None: Flujo())
    monkeypatch.setattr(worker, "con_avance", lambda flujo, d: flujo)
    estado = {"cv_contenido": "Camarera\nTengo TDAH\n", "carta_contenido": "Soy ecuatoriana\nUn saludo"}
    r = worker._Releer().ejecutar(dict(estado), type("D", (), {"proveedor": None})())
    assert "TDAH" not in visto["cv_contenido"] and "ecuatoriana" not in visto["carta_contenido"]
    assert (r["cv_contenido"], r["carta_contenido"]) == (estado["cv_contenido"], estado["carta_contenido"])
