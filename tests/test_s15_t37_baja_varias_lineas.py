"""Spec 015 · T37: en un CV entero, el motivo de una baja no pasa al texto guardado, esté donde esté la
frase y aunque el PDF la parta en dos líneas. Datos inventados."""
import pytest
from sqlalchemy import text
from test_f2_t15_t19_api import _propietario, admin, app, archivos, entrar  # noqa: F401

from horma.tools.datos_delicados import PERIODO_CUBIERTO, cubrir_bajas, filtrar, limpiar

ANTES = "Ana Pérez\nCamarera en Bar Sol, 2018-2019"
DESPUES = "Cocinera en La Plaza, 2021-2023\nInglés B2"


def _limpio(texto: str) -> str:
    return filtrar(cubrir_bajas(texto))[0]


@pytest.mark.parametrize("partida", [
    "Estuve de baja por\nansiedad",
    "Estuve de baja\npor ansiedad",
    "Estuve de\nbaja por ansiedad",
    "Estuve de baja por un problema de\nespalda",
    "Estuve de baja por un\nproblema de espalda",
    "Baja por\ndepresión",
    "Baja por depresión y\nansiedad",
    "Dejé el puesto por una baja por\nansiedad",
    "He estado de baja debido a\nuna lesión",
    "Baja por\nCOVID",
    "Estuve de baja por    ansiedad",
])
@pytest.mark.parametrize("salto", ["\n", "\r\n"])
def test_el_motivo_partido_entre_dos_lineas(partida, salto):
    limpio = _limpio(f"{ANTES}\n{partida}\n{DESPUES}".replace("\n", salto))
    assert PERIODO_CUBIERTO in limpio
    for motivo in ("ansiedad", "espalda", "depresi", "lesi", "COVID", "problema"):
        assert motivo not in limpio
    assert "Camarera" in limpio and "Cocinera en La Plaza, 2021-2023" in limpio and "Inglés B2" in limpio
    # lo que usan las dos subidas (015, T32) da el mismo texto, y enseña las líneas tal como estaban
    entero = f"{ANTES}\n{partida}\n{DESPUES}".replace("\n", salto)
    guardado, tocadas = limpiar(entero)
    assert guardado == limpio
    assert tocadas and all(x in entero for x in tocadas)
    assert not {x.strip() for x in f"{ANTES}\n{DESPUES}".split("\n")} & set(tocadas)


@pytest.mark.parametrize("posicion", ["en medio", "al final", "al principio"])
def test_la_baja_en_cualquier_sitio_del_cv(posicion):
    baja = "Estuve de baja por ansiedad"
    partes = {"en medio": [ANTES, baja, DESPUES], "al final": [ANTES, DESPUES, baja],
              "al principio": [baja, ANTES, DESPUES]}[posicion]
    limpio = _limpio("\n".join(partes))
    assert limpio == "\n".join(PERIODO_CUBIERTO if p == baja else p for p in partes)


def test_varias_bajas_en_el_mismo_cv():
    texto = (f"Baja por depresión\n{ANTES}\nEstuve de baja por un problema de espalda\n{DESPUES}\n"
             "2024: baja por\nmaternidad, después volví")
    limpio = _limpio(texto)
    assert limpio.count(PERIODO_CUBIERTO) == 3
    for motivo in ("depresi", "espalda", "maternidad"):
        assert motivo not in limpio
    assert "después volví" in limpio


@pytest.mark.parametrize("texto", [
    "Gestión de bajas por\nimpago de clientes",
    "Seguimiento de la tasa de baja\nde los socios",
    "Estuve revisando las solicitudes de\nbaja de la mutua",
])
def test_no_toca_las_funciones_del_puesto(texto):
    assert cubrir_bajas(texto) == texto


CV = (f"{ANTES}\nEstuve de baja por\nansiedad\n{DESPUES}\n").encode()


@pytest.mark.bd
@pytest.mark.parametrize("ruta", ["/api/cv", "/api/cv/lote"])
def test_las_dos_subidas_guardan_el_texto_sin_el_motivo(app, ruta):  # noqa: F811
    c, h, _ = entrar(app)
    if ruta == "/api/cv":
        r = c.post(ruta, headers=h, files={"archivo": ("cv.md", CV)}, data={"clase": "fuente"})
    else:
        r = c.post(ruta, headers=h, files=[("archivos", ("cv.md", CV))], data={"clases": "fuente"})
    assert r.status_code == 201, r.text
    with admin() as s:
        guardado = s.execute(text("select texto from cv_archivos")).scalar_one()
    assert PERIODO_CUBIERTO in guardado and "ansiedad" not in guardado and "Cocinera" in guardado
