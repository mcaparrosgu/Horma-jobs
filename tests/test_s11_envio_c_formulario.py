"""Spec 011, bloque C, T19: lo que el código resuelve de un formulario (RF-11.6b y 11.8)."""
import pytest

from horma.schemas.contacto import Contacto
from horma.schemas.envio import Campo, Formulario
from horma.tools.clasificar_casilla import clasificar
from horma.tools.responder_formulario import Datos, completar, responder

CONTACTO = Contacto(nombre="Ana Prueba", correo="ana@ejemplo.test", telefono="600000000", ciudad="Madrid")


def campo(etiqueta, tipo="texto", obligatorio=True, opciones=(), enlace=None):
    return Campo(id="c", etiqueta=etiqueta, tipo=tipo, obligatorio=obligatorio, opciones=list(opciones),
                 enlace=enlace)


def uno(c, **datos):
    """(valor, origen) de un campo, o el motivo de la pausa, o «agente»."""
    datos.setdefault("contacto", CONTACTO)
    r = responder(Formulario(portal="mentira", campos=[c]), Datos(**datos))
    if r.pausas:
        return r.pausas[0].motivo
    if r.pendientes:
        return "agente"
    return r.respuestas[0].valor, r.respuestas[0].origen


@pytest.mark.parametrize(("etiqueta", "esperado"), [
    ("Nombre y apellidos *", ("Ana Prueba", "contacto")), ("Nombre", ("Ana Prueba", "contacto")),
    ("Full name", ("Ana Prueba", "contacto")), ("Teléfono", ("600000000", "contacto")),
    ("City", ("Madrid", "contacto")),
])
def test_campos_fijos_del_contacto_de_perfil(etiqueta, esperado):
    assert uno(campo(etiqueta)) == esperado


def test_el_correo_es_la_direccion_de_horma_nunca_el_suyo():
    c = campo("Correo electrónico", "correo")
    assert uno(c, direccion="ana.prueba@hormajobs.com") == ("ana.prueba@hormajobs.com", "direccion")
    assert uno(c) == "pregunta"


def test_nombre_y_apellidos_por_separado():
    campos = [Campo(id="n", etiqueta="First name", tipo="texto", obligatorio=True),
              Campo(id="a", etiqueta="Last name", tipo="texto", obligatorio=True)]
    r = responder(Formulario(portal="mentira", campos=campos), Datos(contacto=CONTACTO))
    assert [x.valor for x in r.respuestas] == ["Ana", "Prueba"]
    tres = Contacto(nombre="María José García")  # no se sabe dónde parte: se pregunta
    r = responder(Formulario(portal="mentira", campos=campos), Datos(contacto=tres))
    assert [p.motivo for p in r.pausas] == ["pregunta", "pregunta"]


def test_los_dos_pdf():
    documentos = {"cv": "cv.pdf", "carta": "carta.pdf"}
    assert uno(campo("CV / Resume", "archivo"), documentos=documentos) == ("cv.pdf", "documento")
    assert uno(campo("Carta de presentación", "archivo"), documentos=documentos) == ("carta.pdf", "documento")
    assert uno(campo("Foto", "archivo"), documentos=documentos) == "pregunta"


def test_obligatoria_sin_origen_pausa_y_voluntaria_al_agente():
    assert uno(campo("Teléfono"), contacto=Contacto()) == "pregunta"
    assert uno(campo("Teléfono", obligatorio=False), contacto=Contacto()) == (None, None)
    assert uno(campo("¿Por qué quieres este puesto?", "texto_largo")) == "agente"


@pytest.mark.parametrize("etiqueta", ["Género", "Gender", "Do you have a disability?", "Ethnicity",
                                      "¿Cuál es tu orientación sexual?", "Veteran status"])
def test_datos_del_articulo_9_nunca_se_contestan(etiqueta):
    opciones = ["Sí", "No", "Prefiero no contestar"]
    assert uno(campo(etiqueta, "seleccion", opciones=opciones)) == ("Prefiero no contestar", "regla")
    assert uno(campo(etiqueta, "seleccion", False, ["Yes", "No"])) == (None, None)
    assert uno(campo(etiqueta, "seleccion", opciones=["Yes", "No"])) == "delicada"


@pytest.mark.parametrize(("etiqueta", "clase"), [
    ("He leído la política de privacidad", "acuse"), ("I have read the Privacy Notice *", "acuse"),
    ("He leído y acepto la política de privacidad", "acuse"),
    ("Consiento que guarden mi CV para futuras ofertas", "consentimiento"),
    ("He leído la política de privacidad y acepto la cesión de mis datos a terceros", "consentimiento"),
    ("I agree to receive marketing emails", "consentimiento"),
    ("Keep my data in your talent pool (privacy policy)", "consentimiento"),
    ("Acepto las condiciones", "consentimiento"),
    ("He revisado personalmente esta candidatura", "declaracion"),
    ("I certify that the information is true and accurate", "declaracion"),
])
def test_clasificar_casillas(etiqueta, clase):
    assert clasificar(etiqueta) == clase


def test_casillas_en_el_formulario():
    c = campo("He leído la política de privacidad", "casilla", enlace="https://e.test/privacidad")
    r = responder(Formulario(portal="mentira", campos=[c]), Datos(contacto=CONTACTO))
    assert (r.respuestas[0].valor, r.respuestas[0].enlace) == ("marcada", "https://e.test/privacidad")
    assert uno(campo("Consiento recibir el boletín", "casilla")) == "consentimiento"
    assert uno(campo("He revisado personalmente la candidatura", "casilla")) == "declaracion"
    assert uno(campo("He leído la política de privacidad", "casilla", False)) == (None, None)


def test_una_declaracion_como_pregunta_tampoco_la_hace_horma():
    c = campo("¿Declaras que la información es veraz?", "si_no", opciones=["Sí", "No"])
    assert uno(c) == "declaracion"


def test_permiso_de_trabajo_solo_lo_escrito_por_pais():
    permiso = {"ES": {"puedo": True, "patrocinio": False}}
    c = campo("Are you authorized to work in Spain?", "si_no", opciones=["Yes", "No"])
    assert uno(c, permiso=permiso) == ("Yes", "permiso")
    c = campo("¿Necesitas patrocinio de visado?", "si_no", opciones=["Sí", "No"])
    assert uno(c, permiso=permiso, pais="ES") == ("No", "permiso")
    assert uno(c, permiso=permiso, pais="FR") == "pregunta"
    assert uno(c, permiso=permiso) == "pregunta"
    c = campo("Are you authorized to work in France?", "si_no", opciones=["Yes", "No"])
    assert uno(c, permiso=permiso, pais="ES") == "pregunta"


@pytest.mark.parametrize(("etiqueta", "tipo"), [("Nacionalidad", "nacionalidad"),
                                                ("Date of birth", "fecha_nacimiento"),
                                                ("Tipo de permiso de residencia", "tipo_permiso")])
def test_nacionalidad_nacimiento_y_tipo_de_permiso(etiqueta, tipo):
    assert uno(campo(etiqueta)) == "dato"
    assert uno(campo(etiqueta), datos={tipo: "x"}) == ("x", "datos")
    assert uno(campo(etiqueta, obligatorio=False), datos={tipo: "x"}) == (None, None)


def guardada(pregunta, respuesta, prefiere_no=False):
    return {"pregunta": pregunta, "respuesta": respuesta, "prefiere_no": prefiere_no}


def test_misma_pregunta_casa_con_otras_mayusculas_y_signos_y_no_con_otra():
    guardadas = [guardada("¿Tienes carné de conducir?", "Sí")]
    c = campo("tienes CARNE de conducir")
    assert uno(c, guardadas=guardadas, reutilizar=["misma"]) == ("Sí", "guardada")
    assert uno(c, guardadas=guardadas, reutilizar=["parecida"]) == ("Sí", "guardada")
    assert uno(c, guardadas=guardadas) == "agente"
    assert uno(c, guardadas=guardadas, reutilizar=["nunca"]) == "agente"
    assert uno(campo("¿Tienes coche?"), guardadas=guardadas, reutilizar=["misma"]) == "agente"
    # Fuera de las opciones o «Prefiero no contarlo», no vale.
    assert uno(campo("¿Tienes carné de conducir?", "seleccion", opciones=["B", "C"]), guardadas=guardadas,
               reutilizar=["misma"]) == "agente"
    assert uno(c, guardadas=[guardada(c.etiqueta, "Sí", True)], reutilizar=["misma"]) == "agente"


def test_completar_con_lo_del_agente():
    campos = [Campo(id=i, etiqueta=f"Pregunta {i}", tipo="texto", obligatorio=o)
              for i, o in (("a", True), ("b", True), ("c", False), ("d", True))]
    base = responder(Formulario(portal="mentira", campos=campos), Datos(contacto=CONTACTO))
    r = completar(base, {"a": ("Dos años", "perfil"), "b": ("Inventado", None), "c": (None, None)})
    assert [(x.campo, x.valor, x.origen) for x in r.respuestas] == [("a", "Dos años", "perfil"),
                                                                    ("c", None, None)]
    assert [p.campo for p in r.pausas] == ["b", "d"] and not r.pendientes
