"""Spec 012 · RF-12.35, 1 y 8 a 12 (D-386, D-402, D-407, D-413 y D-415): la nota baja cuando falta
la experiencia central o el permiso de conducir."""
from horma.schemas.match import Marca
from horma.schemas.oferta import Auditoria, Oferta
from horma.schemas.perfil_ciego import ExperienciaCiega, FormacionCiega, OtroCiego, PerfilCiego
from horma.schemas.preferencias import Preferencias
from horma.schemas.taxonomia import Taxonomia
from horma.tools.acotar_nota import nota_acotada


def _nota(nota, marcas, relacion="mismo_puesto", titulo="Camarero/a", puesto="Camarero/a",
          requisitos=None, marcados=(), carnes=("Carnet de conducir B",), titulos=()):
    """`marcas`: «es» = exigido sí; «ea» a medias; «en» no; «vs» valorable sí; «xn» no aplica."""
    tipos = {"e": "exigido", "v": "valorable", "x": "no_aplica"}
    cubre = {"s": "si", "a": "a_medias", "n": "no"}
    lista = [Marca(requisito=i, tipo=tipos[m[0]], cubierto=cubre[m[1]]) for i, m in enumerate(marcas, 1)]
    oferta = Oferta(titulo=titulo, requisitos=requisitos or ["Requisito"] * len(lista), taxonomia=Taxonomia(
        sector="hosteleria_turismo", familia="hosteleria_restauracion", nivel="intermedio"),
                    auditoria=Auditoria(fantasma=False, fraude=False, salario_publicado=False))
    perfil = PerfilCiego(experiencias=[ExperienciaCiega(puesto=puesto)],
                         formacion=[FormacionCiega(titulo=t) for t in titulos],
                         otros=[OtroCiego(valor=v) for v in carnes])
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
    assert _nota(35, [], "afin", "Ayudante de cocina") == 35
    assert _nota(62, ["ea", "es"], "afin", "Ayudante de camarero/a y cocina") == 62


def test_un_titulo_que_es_justo_tu_puesto_no_se_capa():
    assert _nota(85, [], "afin", "Camarera", puesto="Camarera") == 85
    assert _nota(85, [], "afin", "Camarero/a", puesto="Camarera") == 85


def test_un_titulo_exigido_que_no_tiene_no_se_recomienda():
    titulo = ["Graduado en ESO", "Título profesional básico en limpieza"]
    assert _nota(50, ["es", "en"], requisitos=titulo) == 29
    assert _nota(80, ["es", "ea"], requisitos=titulo) == 29  # D-413: a medias tampoco es tenerlo
    assert _nota(80, ["es", "vn"], requisitos=titulo) == 85  # si solo suma, no topa


def test_sin_requisitos_un_puesto_afin_que_tiene_marcado_es_compatible():
    marcados = ["Jefe de partida de cocina", "Camarera/o"]
    assert _nota(35, [], "afin", "Jefe de partida de cocina", marcados=marcados) == 50
    assert _nota(72, [], "afin", "Jefe de partida de cocina", marcados=marcados) == 72  # un suelo no baja
    assert _nota(35, [], "afin", "Jefe de partida de cocina") == 29  # ni marcado ni tenido (D-413)
    assert _nota(35, [], "otro_oficio", "Peón de obra", marcados=marcados) == 35
    assert _nota(30, [], "afin", "Camarera/o de Pisos", marcados=marcados) == 29  # manda la regla del nombre


def test_un_permiso_de_conducir_exigido_que_no_tiene_entero_no_se_recomienda():
    for permiso in ("Permisos de conduir: a, a1, b", "Carnet de conducir C",
                    "Imprescindible permiso de conducir B"):
        assert _nota(65, ["ea"], requisitos=[permiso]) == 29
        assert _nota(65, ["en"], requisitos=[permiso]) == 29
    assert _nota(65, ["es"], requisitos=["Carnet de conducir B"]) == 90  # entero: no topa
    assert _nota(65, ["es", "va"], requisitos=["Experiencia", "Carnet de conducir"]) == 90  # solo suma
    assert _nota(65, ["ea"], requisitos=["Carné de carretillero"]) == 65  # no es de conducir


def test_sin_saber_sus_carnes_el_permiso_no_hunde_la_nota_y_no_pasa_de_69():
    # D-413: el modelo marca «no» lo que no consta; se acota como si lo tuviera, sin pasar de «Compatible».
    for carnes in ((), ("Vehículo propio",), ("Carnet de manipulador de alimentos",)):
        for marca in ("ea", "en"):
            assert _nota(30, [marca], requisitos=["Carnet de conducir B"], carnes=carnes) == 69
        dos = ["Experiencia", "Carnet de conducir B"]
        assert _nota(40, ["en", "en"], requisitos=dos, carnes=carnes) == 40
    for dice in ("Carné de conducir B", "Permiso de conducción C", "Carnet B y vehículo propio"):
        assert _nota(65, ["ea"], requisitos=["Carnet de conducir C"], carnes=(dice,)) == 29


def test_en_un_puesto_afin_tener_solo_los_estudios_que_piden_no_sube_a_90():
    for estudios in ("Certificado de Escolaridad o equivalente", "Graduado en ESO", "Título de FP",
                     "Primera etapa de educación secundaria con título de graduado escolar"):
        assert _nota(50, ["es"], "afin", requisitos=[estudios]) == 50  # decide el modelo
        assert _nota(40, ["es"], "afin", requisitos=[estudios]) == 40
    marcado = {"titulo": "Recepcionista de hotel", "marcados": ["Recepcionista de hotel"],
               "requisitos": ["Graduado en ESO"]}
    assert _nota(40, ["es"], "afin", **marcado) == 50  # marcado en «Qué buscas»: «Compatible»
    assert _nota(72, ["es"], "afin", **marcado) == 72


def test_con_experiencia_exigida_y_cubierta_o_en_el_mismo_puesto_el_suelo_sigue():
    assert _nota(50, ["es"], "afin", requisitos=["Experiencia en sala"]) == 90
    assert _nota(50, ["es", "es"], "afin", requisitos=["Graduado en ESO", "Experiencia en sala"]) == 90
    assert _nota(50, ["es"], "afin", requisitos=["Formación y experiencia como camarero/a"]) == 90
    assert _nota(50, ["es"], "mismo_puesto", requisitos=["Graduado en ESO"]) == 90


def test_si_otra_parte_del_titulo_es_un_puesto_que_busca_el_nombre_no_capa():
    buscados = ("Camarera/o", "Recepcionista de hotel", "Jefe de sala")
    for titulo in ("Camarero/a de pisos y recepción", "Camarero de pisos / Recepcionista de hotel",
                   "Camarero/a de pisos y jefe/a de sala"):
        assert _nota(35, [], "afin", titulo, marcados=buscados) == 50


def test_otra_parte_que_no_busca_no_quita_el_tope():
    assert _nota(35, [], "afin", "Camarero/a de pisos", marcados=("Camarera/o",)) == 29
    assert _nota(35, [], "afin", "Camarero/a de pisos y lavandería", marcados=("Camarera/o",)) == 29
    assert _nota(35, [], "afin", "Camarero/a de pisos y recepción", marcados=("Camarera/o",)) == 29


def test_un_puesto_afin_con_tu_nombre_y_sin_nada_de_lo_exigido_no_se_recomienda():
    assert _nota(35, ["ea", "en"], "afin", "Camarera/o de Pisos") == 29
    assert _nota(35, ["es", "en"], "afin", "Camarera/o de Pisos") == 35  # cumple algo


def test_titulo_mixto_con_un_puesto_que_busca_y_sin_exigidos_no_baja_de_30():
    for titulo in ("Cocinero/a | Limpiador/a", "Cocinero y limpiador", "Limpiador/a / Cocinero/a"):
        assert _nota(5, [], "otro_oficio", titulo, marcados=("Limpiador",)) >= 30
    assert _nota(5, [], "otro_oficio", "Cocinero/a | Limpiador/a", marcados=("Gerocultor",)) == 5
    assert _nota(5, ["en"], "otro_oficio", "Cocinero/a | Limpiador/a", marcados=("Limpiador",)) == 5


def test_un_titulo_exigido_a_medias_no_se_recomienda():
    for titulo in ("Titulación de TCAE", "Título de FP", "Grado en Enfermería"):
        assert _nota(75, ["es", "ea"], requisitos=["Experiencia", titulo]) == 29


def test_un_cargo_de_mando_que_ni_ha_tenido_ni_busca_no_se_recomienda():
    for titulo in ("Gestor de casos / Coordinador", "Jefa de enfermería", "Coordinadora de planta",
                   "Responsable de tienda", "Encargado de almacén"):
        assert _nota(80, [], "afin", titulo, marcados=("Gerocultor",)) == 29
    assert _nota(80, ["es"], "mismo_puesto", "Jefe/a de sala", puesto="Jefe de sala") == 90
    assert _nota(70, [], "afin", "Jefe de Partida Cocina", marcados=("Jefe de partida de cocina",)) == 70
    assert _nota(80, [], "afin", "Gestoría: auxiliar", marcados=("Gerocultor",)) == 80  # no es un cargo


def test_una_profesion_que_exige_titulo_no_se_recomienda_sin_el():
    for titulo in ("Enfermero/a", "DUE / Enfermero/a", "Enfermera de UCI", "Fisioterapeuta", "Médico/a",
                   "Farmacéutico adjunto", "Psicólogo/a", "Abogado/a Mercantil", "Veterinario",
                   "Maestro/a de Educación Infantil"):
        assert _nota(30, ["es"], "afin", titulo, titulos=("Técnico en Farmacia",),
                     requisitos=["Turno de mañana"]) == 29, titulo
        assert _nota(80, [], "mismo_puesto", titulo) == 29, titulo


def test_con_el_titulo_o_habiendo_ejercido_la_profesion_no_se_capa():
    assert _nota(30, [], "afin", "Enfermero/a", titulos=("Grado en Enfermería",)) == 30
    assert _nota(30, [], "afin", "Abogado/a", titulos=("Licenciatura en Derecho",)) == 30
    assert _nota(70, [], "mismo_puesto", "Enfermero/a", puesto="Enfermera") == 80


def test_lo_que_solo_se_parece_a_una_profesion_con_titulo_no_se_capa():
    for titulo in ("Auxiliar de enfermería", "Técnico en farmacia", "Ayudante de veterinario",
                   "Recepcionista de clínica veterinaria", "Visitador médico", "Maestro pizzero",
                   "Maestro industrial", "Gerocultor/ enfermera"):
        assert _nota(60, [], "afin", titulo) == 60, titulo


def test_tu_puesto_y_algo_mas_cumpliendo_solo_estudios_no_se_recomienda():
    estudios = ["Formación equivalente o certificado de escolaridad"]
    assert _nota(42, ["es"], "afin", "Camarero/a de pisos", requisitos=estudios,
                 marcados=("Camarero/a de pisos",)) == 29
    assert _nota(42, ["es", "en"], "afin", "Camarero/a de pisos",
                 requisitos=["Graduado en ESO", "Experiencia en pisos"]) == 29
    assert _nota(42, ["es"], "afin", "Camarero/a de pisos", requisitos=["Experiencia en sala"]) == 90


def test_tecnico_en_exigido_cuenta_como_titulo():
    for titulo in ("Técnico en atención a personas en situación de dependencia.",
                   "Técnico cuidados auxiliares de enfermería.", "Técnico/a Superior en Educación Infantil"):
        assert _nota(55, ["es", "en"], requisitos=["Experiencia", titulo]) == 29, titulo
    alternativa = ["Técnico en atención sociosanitaria o certificado de profesionalidad"]
    assert _nota(55, ["es"], requisitos=alternativa) == 90  # la alternativa que admite la oferta vale
    assert _nota(55, ["es", "en"], requisitos=["Experiencia", "Técnicas de venta"]) == 55
