"""017 · bloque V, T14 (RF-17.30, 17.33, 17.34): la copia del CV solo por línea entera, E2 sin cifra en las
fuentes no va al redactor y el saludo lo pone el código."""
from horma.tools import panel
from horma.tools.rubrica_carta import comprobar_carta, datos_propios, poner_saludo

SALUDO = "Hola, equipo de selección de Casa Pepa:"


def _copias(frase: str, linea_del_cv: str = "", oferta: str = "") -> list[str]:
    carta = f"{SALUDO}\n{frase}\nUn saludo"
    errores = comprobar_carta(carta, oferta, lineas_del_cv=(linea_del_cv,),
                              datos_del_cv=datos_propios(linea_del_cv))
    return [e for e in errores if e.clave == "carta_copia"]


def test_parte_de_una_linea_del_cv_no_es_copia():
    assert not _copias("Trabajé en un local con 40 plazas.", "Atendí las mesas en un bar de 40 plazas")
    assert not _copias("Atendí las mesas en un bar los domingos.", "Atendí las mesas en un bar de 40 plazas")


def test_una_linea_entera_del_cv_si_es_copia():
    [copia] = _copias("En mi último puesto atendí las mesas en un bar de 40 plazas.",
                      "Atendí las mesas en un bar de 40 plazas.")
    assert copia.trozo == "En mi último puesto atendí las mesas en un bar de 40 plazas."


def test_una_linea_corta_nunca_es_copia():
    assert not _copias("Tengo Inglés B2 y manejo de TPV.", "Inglés B2")
    assert not _copias("Tengo Inglés B2 y manejo de TPV.", "Manejo de TPV")


def test_seis_palabras_de_la_oferta_siguen_siendo_copia():
    assert _copias("Me gusta atender al público con una sonrisa siempre.",
                   oferta="Buscamos a quien sepa atender al público con una sonrisa.")


def _pistas(cv: str, maestro: str) -> list[str]:
    preguntas = [{"id": "E2", "respuesta": "no", "motivo": "Sin alcance."}]
    return panel.pistas([], preguntas, [maestro], cv=cv, maestro=maestro)["cv"]


CV = ("## Experiencia\n**Camarera** · Bar Sol · 2021-2024\n- Atendí mesas.\n"
      "**Barra** · Bar Luna · 2019\n- Puse cafés.\n")


def test_e2_sin_cifra_en_las_fuentes_no_va_al_redactor():
    maestro = ("## Experiencia\nCamarera · Bar Sol · 2021-2024\nAtendí mesas.\n"
               "Barra · Bar Luna · 2019\nCafés.\n")
    assert _pistas(CV, maestro) == []


def test_e2_con_una_cifra_sin_usar_si_va():
    for dato in ("Atendí 12 mesas.", "Atendí doce mesas."):
        maestro = f"## Experiencia\nCamarera · Bar Sol · 2021-2024\n{dato}\nBarra · Bar Luna · 2019\nCafés.\n"
        assert len(_pistas(CV, maestro)) == 1


def test_e2_la_cifra_que_ya_usa_el_cv_o_de_un_puesto_antiguo_no_cuenta():
    maestro = ("## Experiencia\nCamarera · Bar Sol · 2021-2024\nAtendí doce mesas.\n"
               "Barra · Bar Luna · 2019\nCafés.\nReparto · Rayo · 2010\n300 paquetes al día.\n")
    cv = CV.replace("Atendí mesas.", "Atendí 12 mesas.")
    assert _pistas(cv, maestro) == []


def test_el_saludo_lo_pone_el_codigo():
    assert poner_saludo("Estimados señores:\nTe escribo.", SALUDO) == f"{SALUDO}\nTe escribo."
    parrafo = "Llevo tres años sirviendo mesas en un bar del centro de la ciudad con mucha gente."
    assert poner_saludo(parrafo, SALUDO) == f"{SALUDO}\n{parrafo}"
    assert poner_saludo(f"{SALUDO}\nTe escribo.", SALUDO) == f"{SALUDO}\nTe escribo."
