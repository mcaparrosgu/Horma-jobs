"""Spec 012 · RF-12.35, reglas 7 y 8 (D-386): la nota baja cuando falta la experiencia central."""
from horma.schemas.match import Marca
from horma.schemas.oferta import Auditoria, Oferta
from horma.schemas.perfil_ciego import ExperienciaCiega, PerfilCiego
from horma.schemas.preferencias import Preferencias
from horma.schemas.taxonomia import Taxonomia
from horma.tools.acotar_nota import nota_acotada


def _nota(nota, marcas, relacion="mismo_puesto", titulo="Camarero/a", puesto="Camarero/a",
          requisitos=None, marcados=()):
    """`marcas`: «es» = exigido sí; «ea» a medias; «en» no; «vs» valorable sí; «xn» no aplica."""
    tipos = {"e": "exigido", "v": "valorable", "x": "no_aplica"}
    cubre = {"s": "si", "a": "a_medias", "n": "no"}
    lista = [Marca(requisito=i, tipo=tipos[m[0]], cubierto=cubre[m[1]]) for i, m in enumerate(marcas, 1)]
    oferta = Oferta(titulo=titulo, requisitos=requisitos or ["Requisito"] * len(lista), taxonomia=Taxonomia(
        sector="hosteleria_turismo", familia="hosteleria_restauracion", nivel="intermedio"),
                    auditoria=Auditoria(fantasma=False, fraude=False, salario_publicado=False))
    perfil = PerfilCiego(experiencias=[ExperienciaCiega(puesto=puesto)])
    resultado = {"nota_modelo": nota, "marcas": [m.model_dump() for m in lista], "relacion": relacion}
    return nota_acotada(resultado, oferta, perfil, Preferencias(puestos=list(marcados)))


def test_el_primer_exigido_a_medias_deja_la_nota_en_compatible_como_mucho():
    assert _nota(82, ["ea", "es"]) == 69
    assert _nota(70, ["ea"]) == 69
    assert _nota(82, ["vs", "ea"]) == 69  # el primero de los exigidos, no el primero de la lista
    assert _nota(40, ["ea"]) == 40  # es un tope: no sube


def test_un_exigido_a_medias_que_no_es_el_primero_no_baja():
    assert _nota(82, ["es", "es", "ea"]) == 82


def test_otro_puesto_con_tu_nombre_y_sin_nada_exigido_no_se_recomienda():
    assert _nota(30, [], "afin", "Camarera/o de Pisos") == 29
    assert _nota(35, ["xn"], "afin", "Camarero/a de piso") == 29  # y el suelo de la regla 2 no la sube


def test_la_regla_del_nombre_no_toca_el_mismo_puesto_ni_otros_titulos_ni_lo_que_exige_algo():
    assert _nota(40, [], "mismo_puesto", "Camarero/a de sala") == 80
    assert _nota(35, [], "afin", "Jefe/a de partida") == 35
    assert _nota(62, ["ea", "es"], "afin", "Ayudante de camarero/a y cocina") == 62


def test_un_titulo_que_es_justo_tu_puesto_no_se_capa():
    assert _nota(85, [], "afin", "Camarera", puesto="Camarera") == 85
    assert _nota(85, [], "afin", "Camarero/a", puesto="Camarera") == 85


def test_un_titulo_exigido_que_no_tiene_no_se_recomienda():
    titulo = ["Graduado en ESO", "Título profesional básico en limpieza"]
    assert _nota(50, ["es", "en"], requisitos=titulo) == 29
    assert _nota(80, ["es", "ea"], requisitos=titulo) == 80  # a medias no es «no lo tiene»
    assert _nota(80, ["es", "vn"], requisitos=titulo) == 85  # si solo suma, no topa


def test_sin_requisitos_un_puesto_afin_que_tiene_marcado_es_compatible():
    marcados = ["Jefe de partida de cocina", "Camarera/o"]
    assert _nota(35, [], "afin", "Jefe de partida de cocina", marcados=marcados) == 50
    assert _nota(72, [], "afin", "Jefe de partida de cocina", marcados=marcados) == 72  # un suelo no baja
    assert _nota(35, [], "afin", "Jefe de partida de cocina") == 35  # sin marcarlo
    assert _nota(35, [], "otro_oficio", "Peón de obra", marcados=marcados) == 35
    assert _nota(30, [], "afin", "Camarera/o de Pisos", marcados=marcados) == 29  # manda la regla del nombre
