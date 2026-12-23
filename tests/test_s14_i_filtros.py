"""Spec 014, bloque I: «Jornada» y «Solo las que lo dicen» (T61; RF-14.41, 14.42) y panel (T62; 14.43)."""
import pytest
from sqlalchemy import text

from horma.schemas.preferencias import Preferencias
from horma.tools.buscar_ofertas import buscar_ofertas
from horma.tools.evaluar_condiciones import evaluar_condiciones, faltas
from horma.web.repositories import ingesta as repo_ingesta
from horma.web.repositories import ofertas as repo
from horma.web.services import envios


def _oferta(contrato: str | None):
    from test_f2_condiciones import oferta
    return oferta(contrato=contrato)


# --- T61: la consulta ---------------------------------------------------------------------------
def test_apagada_una_oferta_sin_jornada_pasa_y_encendida_no():
    apagada = buscar_ofertas(Preferencias(jornadas=["parcial"])).sql
    encendida = buscar_ofertas(Preferencias(jornadas=["parcial"], solo_jornada_dicha=True)).sql
    assert "jornada IS NULL OR jornada = ANY" in apagada
    assert "jornada = ANY" in encendida and "jornada IS NULL" not in encendida


def test_el_contrato_tiene_su_propia_casilla():
    sql = buscar_ofertas(Preferencias(contratos=["indefinido"], solo_contrato_dicho=True)).sql
    assert "tipo_contrato = ANY" in sql and "tipo_contrato IS NULL" not in sql


@pytest.mark.parametrize("campos, columna", [({"solo_contrato_dicho": True}, "tipo_contrato"),
                                             ({"solo_jornada_dicha": True}, "jornada")])
def test_la_casilla_sola_pide_que_el_dato_conste(campos, columna):
    assert f"{columna} IS NOT NULL" in buscar_ofertas(Preferencias(**campos)).sql


# --- T61: la línea de condiciones ----------------------------------------------------------------
@pytest.mark.parametrize("contrato, linea", [
    (None, "No dice la jornada"),
    ("Jornada completa", "Es de jornada completa"),
    ("Contrato indefinido", "No dice la jornada"),
])
def test_la_linea_dice_la_jornada(contrato, linea):
    assert linea in faltas(_oferta(contrato), Preferencias(jornadas=["parcial"]))


def test_media_jornada_cumple_y_no_esconde_una_indefinida_parcial():
    o = _oferta("Contrato indefinido a media jornada")
    prefs = Preferencias(contratos=["indefinido"], jornadas=["parcial"])
    assert evaluar_condiciones(o, prefs) == "alto"


def test_la_regla_del_envio_copia_los_filtros_nuevos():
    copia = envios._filtros(Preferencias(jornadas=["completa"], solo_jornada_dicha=True))
    assert (copia["jornadas"], copia["solo_jornada_dicha"], copia["solo_contrato_dicho"]) == (
        ["completa"], True, False)


@pytest.mark.bd
def test_el_catalogo_cuenta_las_ofertas_por_jornada(motor_migrador, bd_limpia):
    with motor_migrador.begin() as c:
        c.execute(text("insert into ofertas (texto_crudo, estado, jornada, fantasma, fraude) "
                       "values ('t', 'procesada', 'parcial', false, false)"))
        assert repo.contadores(c)[1]["jornadas"] == {"parcial": 1}


# --- T62: el panel --------------------------------------------------------------------------------
def _fuente_id(c, nombre="arbeitnow"):
    return c.execute(text("select id from fuentes where nombre=:n"), {"n": nombre}).scalar_one()


@pytest.mark.bd
def test_el_panel_dice_por_fuente_cuanto_viene_de_la_fuente(motor_migrador, bd_limpia):
    with motor_migrador.begin() as c:
        f = _fuente_id(c)

        def meter(cerrada=False, **valores):
            columnas = ", ".join(("texto_crudo", "estado", "fuente_id", *valores))
            marcas = ", ".join(("'t'", "'procesada'", ":f", *(f":{k}" for k in valores)))
            i = c.execute(text(f"insert into ofertas ({columnas}) values ({marcas}) returning id"),
                          {"f": f, **valores}).scalar_one()
            if cerrada:
                c.execute(text("update ofertas set cerrada_en=now() where id=:i"), {"i": i})
            return i

        uno = meter()
        repo.datos_de_fuente(c, uno, {"contrato": "indefinido", "jornada": "completa"})
        meter(tipo_contrato="temporal", modalidad="remoto")  # lo leyó el analizador
        meter()
        meter(cerrada=True, tipo_contrato="temporal")
        assert repo_ingesta.datos_por_fuente(c)[f] == {
            "total": 3,
            "contrato": {"con": 2, "de_fuente": 1},
            "jornada": {"con": 1, "de_fuente": 1},
            "modalidad": {"con": 1, "de_fuente": 0},
        }


@pytest.mark.bd
def test_un_dato_igual_al_del_texto_se_apunta_como_de_la_fuente_en_la_siguiente_pasada(motor_migrador,
                                                                                    bd_limpia):
    with motor_migrador.begin() as c:
        f = _fuente_id(c)
        i = c.execute(text("insert into ofertas (texto_crudo, estado, fuente_id, id_externo, huella, "
                           "tipo_contrato) values ('t', 'procesada', :f, 'a1', 'h', 'temporal') "
                           "returning id"), {"f": f}).scalar_one()
        # Aún no consta de la fuente: para el ingestor es un dato que le falta, y lo vuelve a entregar.
        assert repo_ingesta.conocidas(c, f)["datos"]["a1"]["contrato"] is None
        repo.datos_de_fuente(c, i, {"contrato": "temporal"})
        assert repo_ingesta.conocidas(c, f)["datos"]["a1"]["contrato"] == "temporal"
        repo.datos_de_fuente(c, i, {}, exactos=True)  # se reanaliza y la fuente ya no lo da
        assert repo_ingesta.datos_por_fuente(c)[f]["contrato"] == {"con": 0, "de_fuente": 0}
