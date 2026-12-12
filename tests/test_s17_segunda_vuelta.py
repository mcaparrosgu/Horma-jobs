"""D-331: los ocho desajustes entre prompts y código que pagaban una segunda vuelta de la carta (F24)."""
import json
import re

from horma.agents.redactor_carta.agent import RedactorCarta
from horma.agents.redactor_cv.agent import RedactorCv
from horma.tools.eliminatorios import consta
from horma.tools.rubrica_carta import LISTA_NEGRA, comprobar_carta, datos_propios
from horma.tools.verificar_trazabilidad import citas_del_cv_adaptado, verificar_trazabilidad

MAESTRO = "Camarera · Bar Sol · 2021-2024\nAtendía las mesas y la barra\nCerraba la caja\n"
CV = "## Experiencia\nCamarera · Bar Sol · 2021-2024\n- Atendí mesas y barra en cada turno\n"
CV_TRAZA = [{"frase": "Atendí mesas y barra en cada turno", "fragmento": "Atendía las mesas y la barra"}]


def _prompt(agente) -> str:
    return " ".join(agente.prompt().split())


# F1 · una cita del CV adaptado vale y se sustituye por la de esa línea
def test_f1_la_cita_del_cv_adaptado_se_sustituye_por_la_del_maestro():
    traza = [{"frase": "Atiendo mesas.", "fragmento": "mesas y barra en cada turno"}]
    nueva = citas_del_cv_adaptado(traza, CV_TRAZA, CV, [MAESTRO])
    assert nueva == [{"frase": "Atiendo mesas.", "fragmento": "Atendía las mesas y la barra",
                      "fragmentos": []}]
    assert verificar_trazabilidad("Atiendo mesas.", nueva, [MAESTRO], por_frase=True) == []


def test_f1_una_cita_inventada_o_de_una_linea_sin_traza_sigue_fallando():
    for cita, cv in (("Dirigí un hotel", CV), ("Hablo con proveedores", CV + "- Hablo con proveedores\n")):
        traza = [{"frase": "Atiendo mesas.", "fragmento": cita}]
        nueva = citas_del_cv_adaptado(traza, CV_TRAZA, cv, [MAESTRO])
        assert verificar_trazabilidad("Atiendo mesas.", nueva, [MAESTRO], por_frase=True)


# F2 · el cargo, la empresa, las fechas y los nombres propios de ella no cuentan como copia
def _carta(frase: str) -> str:
    return f"Hola, equipo:\n\n{frase}\n\nUn saludo"


def _copias(frase: str, cv: str) -> list[str]:
    lineas = tuple(x for x in cv.splitlines() if x and not x.startswith("#"))
    errores = comprobar_carta(_carta(frase), "", lineas_del_cv=lineas, datos_del_cv=datos_propios(cv))
    return [e for e in errores if e.startswith("Copia")]


def test_f2_el_cargo_la_empresa_y_las_fechas_no_son_copia():
    cv = ("## Resumen\nJefa de turno en Residencial Los Olmos desde 2022.\n## Experiencia\n"
          "Jefa de turno · Residencial Los Olmos · 2022-2026\n- Camarera en Bar Sol de 2021 a 2022\n")
    assert _copias("Soy jefa de turno en Residencial Los Olmos desde 2022.", cv) == []
    assert _copias("Estuve en Bar Sol de 2021 a 2022.", cv) == []


def test_f2_seis_palabras_de_lo_que_hizo_siguen_siendo_copia():
    cv = "## Experiencia\nCamarera · Bar Sol · 2021\n- Organicé los turnos de las auxiliares cada semana\n"
    assert _copias("Allí organicé los turnos de las auxiliares cada semana.", cv)


def test_f2_el_prompt_de_la_carta_da_la_cifra():
    p = _prompt(RedactorCarta)
    assert "6 o más palabras seguidas" in p


# F3 y F4
def test_f3_el_ejemplo_no_abre_con_me_interesa():
    ejemplo = json.loads(re.search(r"```json\n(.*?)\n```", RedactorCarta.prompt(), re.S).group(1))
    primera = ejemplo["carta"].split("\n\n")[1]
    assert not primera.startswith("Me interesa") and "Café Norte" in primera.split(".")[0]


def test_f4_el_prompt_prohibe_todo_lo_que_rechaza_el_codigo():
    p = _prompt(RedactorCarta)
    assert all(f in p for f in LISTA_NEGRA) and "{lista_negra}" not in p


def test_f4_la_lista_sigue_valiendo_sin_tildes():
    errores = comprobar_carta(_carta("Quedo a su disposicion."), "")
    assert any("lista negra" in e for e in errores)


# F5 y el registro del CV
def test_f5_el_prompt_del_cv_conserva_las_vinetas_de_los_dos_puestos_recientes():
    p = _prompt(RedactorCv)
    assert "dos puestos más recientes" in p and "`## Resumen`" in p and "misma persona verbal" in p


# F6 · el resumen sin encabezado se mira por frases
def test_f6_el_parrafo_previo_al_primer_encabezado_se_parte_en_frases():
    cv = ("En cada turno atendí las mesas. Al final del turno cerraba la caja.\n"
          "## Experiencia\nCamarera · Bar Sol · 2021-2024\n")
    traza = [{"frase": "En cada turno atendí las mesas.", "fragmento": "Atendía las mesas y la barra"},
             {"frase": "Al final del turno cerraba la caja.", "fragmento": "Cerraba la caja"},
             {"frase": "Camarera · Bar Sol · 2021-2024", "fragmento": "Camarera · Bar Sol · 2021-2024"}]
    assert verificar_trazabilidad(cv, traza, MAESTRO) == []


def test_f6_una_linea_previa_trazada_entera_sigue_valiendo():
    cv = "Atendía las mesas. Cerraba la caja.\n## Experiencia\n"
    traza = [{"frase": "Atendía las mesas. Cerraba la caja.", "fragmento": "Cerraba la caja"}]
    assert verificar_trazabilidad(cv, traza, MAESTRO) == []


# F7 · los niveles cuentan
def test_f7_ingles_b2_no_consta_con_b1_aunque_haya_otro_idioma_mas_alto():
    perfil = "Español nativo. Inglés B1. Valenciano C1."
    assert not consta("Inglés B2", perfil)
    assert consta("Inglés B1", perfil) and consta("Valenciano B2", perfil)
    assert consta("Inglés B2", "Inglés C1") and consta("Inglés B2", "Nivel B2 de inglés")
    assert not consta("Inglés B2", "Inglés fluido, valenciano C1")
    assert consta("Inglés B2", "ingles \n b2")
