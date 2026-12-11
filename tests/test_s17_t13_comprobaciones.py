"""017 · bloque V, T13 (RF-17.29): una sola tabla con las comprobaciones de la candidatura, su gravedad y su
remedio. Los textos de aviso no cambian."""
from typing import get_args

import pytest

from horma.agents.juez_candidatura.schemas import TEXTO_PREGUNTA
from horma.schemas.candidatura import TipoProblema
from horma.tools.comprobaciones import COMPROBACIONES, Fallo
from horma.tools.medir_ats import errores_ats
from horma.tools.muletillas_ia import errores_muletillas
from horma.tools.rubrica_carta import comprobar_carta
from horma.tools.rubrica_cv import comprobar_cv
from horma.tools.validar_cv import validar_cv
from horma.tools.verificar_trazabilidad import verificar_trazabilidad

# Filas que no emite una función de comprobación, sino el panel, el juez o el flujo.
SIN_FUNCION = {"rasgo_personal", "lector_criterio", "cv_palabra_oferta", "cv_requisito_sin_origen",
               *TEXTO_PREGUNTA, *(f"juez_{t}" for t in get_args(TipoProblema))}


def _emitidos() -> list[Fallo]:
    largo = " ".join(["palabra"] * 85)
    verbo = "- Atendí mesas.\n"
    puestos = "**Camarera** · Bar Sol · 2020-13 - 2019\n**Barra** · Bar Luna · 2021 - 2019\n"
    cv = (f"## Resumen\n{largo}\n\n## Experiencia\n{puestos}" + verbo * 6
          + "- " + "uno dos tres cuatro cinco seis siete " * 5 + "\n")
    oferta = "buscamos persona con ganas de aprender cada dia"
    fallos = [*comprobar_cv(cv + "- Con ganas de aprender cada dia.\n", oferta)[0],
              *validar_cv(cv), *validar_cv("x " * 1001), *errores_ats("| a |\n"),
              *errores_muletillas("cv", "Soy una profesional proactiva y apasionada."),
              *verificar_trazabilidad(
                  "Desde 2031.\nOtra.\nEn Madrid vive Pepa.\n",
                  [{"frase": "Otra.", "fragmento": "no está"}, {"frase": "En Madrid vive Pepa.",
                                                                "fragmento": "vive"}],
                  "vive")]
    cierre = "Mi horario es libre, de pasión y con ganas de aprender cada dia."
    carta = ("Hola:\n" + " ".join(["palabra"] * 195) + ".\nusted tu.\nusted tu.\nusted tu.\n" + cierre + "\n")
    fallos += comprobar_carta(carta, oferta, "Cocinera", "Casa Pepa", saludo_esperado="Hola, equipo:")
    fallos += comprobar_carta("Hola, equipo:\n" + "Hoy sí, claro está. " * 5 + "\nHoy sí, claro está." * 2
                             + "\nUn saludo", oferta)
    return fallos


def test_toda_comprobacion_emitida_tiene_fila_y_cada_fila_se_emite(limites_reales):
    fallos = _emitidos()
    assert all(isinstance(f, Fallo) for f in fallos), [f for f in fallos if not isinstance(f, Fallo)]
    assert {f.clave for f in fallos} == set(COMPROBACIONES) - SIN_FUNCION


def test_cada_fila_completa_y_ninguna_de_veracidad_se_queda_en_aviso():
    assert SIN_FUNCION <= set(COMPROBACIONES)
    for clave, c in COMPROBACIONES.items():
        assert c.clave == clave
        assert c.documento in ("cv", "carta", "ambos")
        assert c.origen in ("codigo", "panel", "juez")
        assert c.gravedad in ("veracidad", "forma", "aviso")
        assert c.alcance in ("frase", "bloque", "documento")
        assert c.remedio in ("codigo", "retoque", "rehacer", "aviso")
        assert not (c.gravedad == "veracidad" and c.remedio == "aviso")
        assert c.instruccion if c.remedio == "retoque" else True


def test_una_comprobacion_sin_fila_no_se_puede_emitir():
    with pytest.raises(KeyError):
        Fallo("algo", "inventada")


def test_los_textos_de_aviso_son_los_de_siempre_y_llevan_su_trozo():
    errores = verificar_trazabilidad("Sirvo mesas.", [], "nada")
    assert errores == ["Frase sin origen en la traza: «Sirvo mesas.»"]
    assert (errores[0].clave, errores[0].trozo) == ("trazabilidad_sin_traza", "Sirvo mesas.")
    carta = comprobar_carta("Hola:\nTe escribo.\nUn saludo", "", saludo_esperado="Hola, equipo:")
    assert carta[0] == "El saludo debe ser «Hola, equipo:», con el nombre tal cual está en la oferta."
    assert (carta[0].clave, carta[0].trozo) == ("carta_saludo", "Hola:")
    con_prefijo = carta[0].con_prefijo("Rúbrica de la carta: ", "carta")
    assert con_prefijo == f"Rúbrica de la carta: {carta[0]}"
    assert con_prefijo.datos() == {"clave": "carta_saludo", "documento": "carta", "trozo": "Hola:",
                                   "motivo": str(con_prefijo)}
