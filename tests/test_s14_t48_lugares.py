"""Spec 014 · T48 (RF-14.31 a 14.33, D-163): «Buscar por lugar». Lo que escribe la usuaria se reconoce con
la tabla del INE, sin red ni modelo; lo ambiguo propone opciones y lo que no se reconoce avisa, nunca se
adivina. Con lugares, la recomendación y la lista de Ofertas dan solo las ofertas que casan con alguno."""
import pytest
from pydantic import ValidationError
from sqlalchemy import text

from horma.schemas.preferencias import LugarPreferido, Preferencias
from horma.tools import lugar
from horma.tools.buscar_ofertas import buscar_ofertas


def _uno(texto):
    [r] = lugar.entender_lugares(texto)
    return r


def _clave(sitio):
    return (sitio.tipo, sitio.codigo)


# --- Reconocer lo que escribe ella (RF-14.31 y 14.32) ------------------------------------------------
def test_un_nombre_repetido_ofrece_ciudad_provincia_y_comunidad():
    madrid, toledo, remoto = lugar.entender_lugares("Madrid, Toledo, remoto")
    assert madrid.estado == toledo.estado == "opciones" and remoto.estado == "reconocido"
    assert sorted(o.nombre for o in madrid.opciones) == [
        "Comunidad de Madrid (comunidad)", "Madrid (ciudad)", "Madrid (provincia)"]
    assert sorted(o.nombre for o in toledo.opciones) == ["Toledo (ciudad)", "Toledo (provincia)"]


def test_la_ciudad_se_puede_escribir_directamente():
    assert _clave(_uno("Madrid (ciudad)").lugar) == ("municipio", "28079")


def test_santiago_propone_opciones_y_no_adivina():
    r = _uno("Santiago")
    assert r.estado == "opciones" and r.lugar is None
    assert ("municipio", "15078") in [_clave(o) for o in r.opciones]
    assert "Santiago de Compostela (A Coruña)" in [o.nombre for o in r.opciones]
    assert len(r.opciones) > 1


def test_una_comarca_sin_lista_oficial_sale_no_reconocida():
    r = _uno("Tierra de Campos")
    assert r.estado == "no_reconocido" and r.lugar is None and r.opciones == ()


def test_un_municipio_repetido_pide_elegir_y_la_provincia_entre_parentesis_lo_resuelve():
    r = _uno("Sada")
    assert r.estado == "opciones"
    assert sorted(_clave(o) for o in r.opciones) == [("municipio", "15075"), ("municipio", "31212")]
    assert _clave(_uno("Sada (Navarra)").lugar) == ("municipio", "31212")
    assert _clave(_uno("Sada (Galicia)").lugar) == ("municipio", "15075")


def test_un_pais_que_tambien_es_municipio_pide_elegir():
    r = _uno("Canadá")
    assert r.estado == "opciones"
    assert {_clave(o) for o in r.opciones} == {("pais", "CA"), ("municipio", "03052")}


@pytest.mark.parametrize("texto, esperado", [
    ("España", ("pais", "ES")),
    ("Spain", ("pais", "ES")),
    ("Francia", ("pais", "FR")),
    ("Comunidad de Madrid", ("comunidad", "13")),
    ("Euskadi", ("comunidad", "16")),
    ("Valencia (provincia)", ("provincia", "46")),
    ("Alcobendas", ("municipio", "28006")),
    ("Madrid (municipio)", ("municipio", "28079")),  # la forma de antes sigue valiendo
    ("Madrid (provincia)", ("provincia", "28")),
    ("teletrabajo", ("remoto", None)),
])
def test_formas_que_se_reconocen(texto, esperado):
    r = _uno(texto)
    assert r.estado == "reconocido" and _clave(r.lugar) == esperado


def test_lo_vacio_y_lo_repetido_no_cuentan():
    assert lugar.entender_lugares(" , ;  ") == []
    assert len(lugar.entender_lugares("Madrid, madrid; MADRID")) == 1


def test_los_nombres_que_ve_ella_son_legibles():
    assert _uno("Alcobendas").lugar.nombre == "Alcobendas (Madrid)"
    assert _uno("Las Rozas de Madrid").lugar.nombre == "Las Rozas de Madrid (Madrid)"
    assert sorted(o.nombre for o in _uno("Cantabria").opciones) == [
        "Cantabria (comunidad)", "Cantabria (provincia)"]
    assert _uno("España").lugar.nombre == "España (país)"


@pytest.mark.parametrize("texto", ["Madrid, Toledo, remoto", "Santiago", "Sada", "Canadá",
                                   "Las Rozas de Madrid"])
def test_cada_nombre_propuesto_se_reconoce_al_escribirlo_tal_cual(texto):
    for r in lugar.entender_lugares(texto):
        for sitio in [r.lugar] if r.lugar else r.opciones:
            assert _clave(_uno(sitio.nombre).lugar) == _clave(sitio)


def test_los_paises_son_los_de_los_filtros():
    from horma.schemas.filtros import PAISES

    assert set(lugar.NOMBRE_PAIS) == set(PAISES) - {"REMOTO", "OTRO"}


# --- Lo que se guarda en sus preferencias ------------------------------------------------------------
def test_un_lugar_guardado_lleva_un_codigo_que_existe():
    LugarPreferido(texto="Madrid (provincia)", tipo="provincia", codigo="28")
    for malo in [dict(tipo="municipio", codigo="99999"), dict(tipo="provincia", codigo="60"),
                 dict(tipo="comunidad", codigo="20"), dict(tipo="pais", codigo="REMOTO"),
                 dict(tipo="remoto", codigo="ES"), dict(tipo="comarca", codigo="x")]:
        with pytest.raises(ValidationError):
            LugarPreferido(texto="x", **malo)


def test_sin_duplicados_y_con_tope():
    madrid = {"texto": "Madrid (provincia)", "tipo": "provincia", "codigo": "28"}
    assert len(Preferencias(lugares=[madrid, madrid]).lugares) == 1
    muchos = [{"texto": f"m{i}", "tipo": "provincia", "codigo": f"{i:02d}"} for i in range(1, 22)]
    with pytest.raises(ValidationError):
        Preferencias(lugares=muchos)


# --- El filtro (RF-14.33), en Postgres ---------------------------------------------------------------
TABLA = """
CREATE TEMP TABLE ofertas (
    id int PRIMARY KEY, estado text, recomendable boolean, remoto boolean, modalidad text, sector text,
    familia text, nivel text, pais text, tipo_contrato text, idiomas_norm text[], salario_publicado boolean,
    salario_anual_eur_min numeric, salario_anual_eur_max numeric, creada_en timestamptz,
    usuaria_id int, cerrada_en timestamptz, vigente_hasta timestamptz, caduca_en timestamptz, repetida_de int,
    titulo_norm text, municipio_ine text, provincia_ine text, comunidad_ine text,
    alerta_portal text
) ON COMMIT DROP
"""
OFERTAS = {
    1: dict(pais="ES", municipio_ine="28079", provincia_ine="28", comunidad_ine="13"),   # Madrid capital
    2: dict(pais=None, provincia_ine="45", comunidad_ine="08"),                          # provincia de Toledo
    3: dict(pais="REMOTO", modalidad="remoto"),                                          # remota
    4: dict(pais="ES", municipio_ine="08019", provincia_ine="08", comunidad_ine="09"),   # Barcelona
    5: dict(pais="ES"),                                                                  # España, sin lugar
    6: dict(pais="CA", municipio_ine="03052", provincia_ine="03", comunidad_ine="10"),   # «Canada» mal leída
    7: dict(pais=None),                                                                  # sin país ni lugar
    8: dict(pais=None, municipio_ine="03014", provincia_ine="03", comunidad_ine="10"),   # Alicante
    9: dict(pais="FR"),                                                                  # Francia
}


@pytest.fixture
def conexion(motor_migrador):
    with motor_migrador.begin() as c:
        c.execute(text(TABLA))
        for id_, campos in OFERTAS.items():
            fila = {"id": id_, "estado": "procesada", "recomendable": True, "creada_en": "2026-11-01",
                    "municipio_ine": None, "provincia_ine": None, "comunidad_ine": None, "modalidad": None,
                    **campos}
            marcas = ", ".join(":" + k for k in fila)
            c.execute(text(f"INSERT INTO ofertas ({', '.join(fila)}) VALUES ({marcas})"), fila)
        yield c


def _ids(c, *textos):
    lugares = [{"texto": r.lugar.nombre, "tipo": r.lugar.tipo, "codigo": r.lugar.codigo}
               for t in textos for r in lugar.entender_lugares(t)]
    consulta = buscar_ofertas(Preferencias(lugares=lugares))
    return sorted(f[0] for f in c.execute(text(consulta.sql), consulta.parametros).fetchall())


@pytest.mark.bd
def test_madrid_toledo_y_remoto_casan_con_cualquiera_de_los_tres(conexion):
    assert _ids(conexion, "Madrid (provincia)", "Toledo (provincia)", "remoto") == [1, 2, 3]


@pytest.mark.bd
def test_sin_lugares_no_se_filtra_por_lugar(conexion):
    assert _ids(conexion) == sorted(OFERTAS)


@pytest.mark.bd
def test_una_oferta_sin_lugar_reconocido_casa_solo_por_su_pais(conexion):
    assert _ids(conexion, "España") == [1, 2, 4, 5, 8]
    assert _ids(conexion, "Francia") == [9]
    assert 5 not in _ids(conexion, "Madrid (provincia)") and 7 not in _ids(conexion, "España")


@pytest.mark.bd
def test_un_lugar_de_espana_no_casa_con_una_oferta_de_otro_pais(conexion):
    assert _ids(conexion, "Alicante (provincia)") == [8]


@pytest.mark.bd
def test_municipio_y_comunidad(conexion):
    assert _ids(conexion, "Madrid (municipio)") == [1]
    assert _ids(conexion, "Comunidad de Madrid", "Cataluña") == [1, 4]


# --- Comarcas con lista oficial abierta (D-186): hoy, las de Cataluña ------------------------------------
def test_una_comarca_con_lista_oficial_se_reconoce_y_dice_su_nombre():
    r = _uno("Barcelonès")
    assert r.estado == "reconocido" and r.lugar.tipo == "comarca" and r.lugar.nombre == "Barcelonès (comarca)"
    assert lugar.es_valido("comarca", r.lugar.codigo) and not lugar.es_valido("comarca", "x")
    assert len(lugar.municipios_de_comarca(r.lugar.codigo)) == 5 and "08019" in lugar.municipios_de_comarca(
        r.lugar.codigo)


def test_la_comarca_propone_opciones_si_se_escribe_a_medias():
    r = _uno("Baix")
    assert r.estado == "opciones" and "Baix Camp (comarca)" in [o.nombre for o in r.opciones]


@pytest.mark.bd
def test_una_comarca_casa_con_las_ofertas_de_sus_municipios(conexion):
    assert _ids(conexion, "Barcelonès") == [4]
    assert _ids(conexion, "Maresme") == []
    assert _ids(conexion, "Barcelonès, Madrid (municipio)") == [1, 4]
