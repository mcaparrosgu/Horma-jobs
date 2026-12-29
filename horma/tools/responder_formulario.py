"""Lo que el código resuelve de un formulario (spec 011, RF-11.6b y 11.8). Código puro: sin modelo.

Cada campo acaba en una de tres: respuesta (con su origen, o en blanco), pausa («Pendientes de ti») o
pendiente para el agente `rellenador-formulario`. Nunca adivina."""
import re
from dataclasses import dataclass, field

from horma.schemas.contacto import Contacto
from horma.schemas.envio import Campo, Formulario, Pausa, Respuesta
from horma.tools.clasificar_casilla import clasificar, es_declaracion
from horma.tools.normalizar import normalizar_pregunta
from horma.tools.preguntas_entrevista import _plano


@dataclass
class Datos:
    """Todo lo que el código puede escribir. `datos`: lo de RF-11.9 ya descifrado."""
    contacto: Contacto
    direccion: str | None = None
    documentos: dict[str, str] = field(default_factory=dict)  # «cv» y «carta»: la referencia a su PDF
    permiso: dict[str, dict] = field(default_factory=dict)  # país → {puedo, patrocinio}
    pais: str | None = None  # el de la oferta
    datos: dict[str, str] = field(default_factory=dict)  # tipo → valor
    guardadas: list[dict] = field(default_factory=list)  # filas de `respuestas`
    reutilizar: list[str] = field(default_factory=list)


@dataclass
class Resultado:
    respuestas: list[Respuesta] = field(default_factory=list)
    pausas: list[Pausa] = field(default_factory=list)
    pendientes: list[Campo] = field(default_factory=list)  # para el agente


def _re(patron: str) -> re.Pattern:
    return re.compile(patron)


_ART9 = _re(
    r"\bgenero\b|\bsexo\b|\bpronombres?\b|\betnia\b|\braza\b|origen etnico|discapacidad|minusvalia"
    r"|orientacion sexual|religi|creencias|sindica|ideologia|estado de salud|embaraz"
    r"|\bgender\b|\bpronouns?\b|\bethnicity\b|\brace\b|disabilit|sexual orientation|\bveteran|religion"
    r"|\bpregnan|hispanic|latino")
_NO_CONTESTAR = _re(r"prefiero no|no deseo|no quiero (?:contestar|responder|decir)|prefer not"
                    r"|decline|(?:do not|don't) wish|not (?:to )?(?:answer|say|disclose)")
# RF-11.9: se piden en el momento y no llegan al modelo.
_DATOS = {
    "nacionalidad": _re(r"nacionalidad|\bnationality\b|citizenship"),
    "fecha_nacimiento": _re(r"fecha de nacimiento|date of birth|birth ?date|\bdob\b"),
    "tipo_permiso": _re(r"tipo de (?:permiso|visado|autorizacion)|\bnie\b|(?:visa|permit) type"
                        r"|type of (?:visa|work permit|work authori)"),
}
_PATROCINIO = _re(r"patrocini|sponsor")
_PUEDE = _re(r"permiso (?:de|para) trabaj|autorizad[oa] (?:a|para) trabajar|autorizacion (?:de|para) trabaj"
             r"|derecho a trabajar|(?:authori[sz]ed|eligible|right|permit(?:ted)?) to work|work authori")
_PAISES = {
    "ES": r"espana|\bspain\b", "PT": r"portugal", "FR": r"francia|\bfrance\b", "DE": r"alemania|germany",
    "IT": r"italia|\bitaly\b", "NL": r"paises bajos|netherlands", "BE": r"belgica|belgium",
    "LU": r"luxemburgo|luxembourg", "IE": r"irlanda|ireland", "AT": r"austria",
    "GB": r"reino unido|united kingdom|\buk\b", "CH": r"suiza|switzerland", "DK": r"dinamarca|denmark",
    "SE": r"suecia|sweden", "NO": r"noruega|norway", "FI": r"finlandia|finland", "PL": r"polonia|poland",
    "US": r"estados unidos|united states|\busa?\b(?= )", "CA": r"canada", "MX": r"mexico",
}
_NOMBRE = _re(r"^(?:nombre y apellidos|nombre completo|tu nombre|su nombre|full name|your name)\b")
_PILA = _re(r"^(?:nombre|first name|given name)$")
_APELLIDOS = _re(r"^(?:apellidos?|last name|surname|family name)$")
_CORREO = _re(r"^(?:tu |su |your )?(?:correo|e-?mail)(?: electronico| address)?$|^direccion de correo")
_TELEFONO = _re(r"^(?:tu |su |your )?(?:telefono|movil|phone|mobile)(?: number| movil)?$"
               r"|^numero de telefono$")
_CIUDAD = _re(r"^(?:ciudad|localidad|city|town)(?: de residencia)?$")
_LINKEDIN = _re(r"linkedin")
_CARTA = _re(r"\bcarta\b|cover letter")
_CV = _re(r"\bcv\b|curriculum|resume")


def _etiqueta(campo: Campo) -> str:
    """Sin tildes, asteriscos de obligatorio, paréntesis ni signos al final."""
    texto = re.sub(r"\([^)]*\)|\*", " ", _plano(campo.etiqueta))
    return " ".join(texto.split()).strip(" :.¿?")


def tipo_de_dato(etiqueta: str) -> str | None:
    """Cuál de los datos de RF-11.9 pide una pregunta."""
    texto = _plano(etiqueta)
    return next((tipo for tipo, patron in _DATOS.items() if patron.search(texto)), None)


def _opcion(campo: Campo, valor: str) -> str | None:
    """El valor tal como lo admite el campo; None si tiene opciones y no es ninguna."""
    if not campo.opciones:
        return valor
    buscado = normalizar_pregunta(valor)
    return next((o for o in campo.opciones if normalizar_pregunta(o) == buscado), None)


def _si_o_no(campo: Campo, si: bool) -> str | None:
    if not campo.opciones:
        return "Sí" if si else "No"
    palabras = {"si", "yes"} if si else {"no"}
    validas = [o for o in campo.opciones if normalizar_pregunta(o) in palabras]
    return validas[0] if validas else None


def _nombre(contacto: Contacto, parte: str) -> str | None:
    """Con dos palabras se parte solo; con más no se sabe dónde acaba el nombre, y se pregunta."""
    nombre = contacto.nombre
    if not nombre or parte == "entero":
        return nombre
    palabras = nombre.split()
    if len(palabras) != 2:
        return None
    return palabras[0] if parte == "pila" else palabras[1]


class _Resolver:
    def __init__(self, datos: Datos):
        self.d = datos
        self.r = Resultado()

    def pon(self, c: Campo, valor: str | None, origen: str | None = None, enlace: str | None = None) -> None:
        self.r.respuestas.append(Respuesta(campo=c.id, valor=valor, origen=origen if valor else None,
                                           enlace=enlace))

    def para(self, c: Campo, motivo: str) -> None:
        self.r.pausas.append(Pausa(campo=c.id, etiqueta=c.etiqueta, motivo=motivo, tipo=c.tipo,
                                   opciones=c.opciones, enlace=c.enlace))

    def o_para(self, c: Campo, valor: str | None, origen: str, motivo: str = "pregunta") -> None:
        """Con valor, se escribe; sin él, pausa si es obligatorio y en blanco si no."""
        if valor:
            valor = _opcion(c, valor)
        if valor:
            self.pon(c, valor, origen)
        elif c.obligatorio:
            self.para(c, motivo)
        else:
            self.pon(c, None)

    def campo(self, c: Campo) -> None:
        d, e = self.d, _etiqueta(c)
        if c.fijo:
            return self.fijo(c)
        if c.tipo == "casilla":
            return self.casilla(c)
        if _ART9.search(e):
            declina = next((o for o in c.opciones if _NO_CONTESTAR.search(_plano(o))), None)
            if declina:
                return self.pon(c, declina, "regla")
            return self.para(c, "delicada") if c.obligatorio else self.pon(c, None)
        tipo = tipo_de_dato(c.etiqueta)
        if tipo:
            if not c.obligatorio:  # no se pide ni se escribe un dato así si no hace falta
                return self.pon(c, None)
            self.o_para(c, d.datos.get(tipo), "datos", "dato")
            if self.r.respuestas and self.r.respuestas[-1].campo == c.id:
                self.r.respuestas[-1].dato = tipo   # la fila guarda cuál es, nunca su valor
            return
        if es_declaracion(c.etiqueta):
            return self.para(c, "declaracion") if c.obligatorio else self.pon(c, None)
        if _PATROCINIO.search(e) or _PUEDE.search(e):
            return self.permiso(c, e)
        if c.tipo == "archivo":
            clave = "carta" if _CARTA.search(e) else "cv" if _CV.search(e) else None
            return self.o_para(c, d.documentos.get(clave) if clave else None, "documento")
        if c.tipo == "correo" or _CORREO.search(e):
            return self.o_para(c, d.direccion, "direccion")
        if _NOMBRE.search(e):
            return self.o_para(c, _nombre(d.contacto, "entero"), "contacto")
        if _APELLIDOS.search(e):
            return self.o_para(c, _nombre(d.contacto, "apellidos"), "contacto")
        if _PILA.search(e):
            # «Nombre» a solas es el nombre entero, salvo que el formulario pida los apellidos aparte.
            parte = "pila" if self.pide_apellidos else "entero"
            return self.o_para(c, _nombre(d.contacto, parte), "contacto")
        if c.tipo == "telefono" or _TELEFONO.search(e):
            return self.o_para(c, d.contacto.telefono, "contacto")
        if _CIUDAD.search(e):
            return self.o_para(c, d.contacto.ciudad, "contacto")
        if _LINKEDIN.search(e):
            return self.o_para(c, d.contacto.linkedin, "contacto")
        if c.tipo == "texto_largo" and _CARTA.search(e) and d.documentos.get("carta_texto"):
            return self.pon(c, d.documentos["carta_texto"], "documento")
        self.propia(c)

    def fijo(self, c: Campo) -> None:
        """Lo que el adaptador reconoció por su nombre interno (RF-11.39): la etiqueta no decide nada."""
        d = self.d
        if c.fijo == "correo":
            return self.o_para(c, d.direccion, "direccion")
        if c.fijo in ("cv", "carta", "carta_texto"):
            return self.o_para(c, d.documentos.get(c.fijo), "documento")
        if c.fijo in ("nombre_pila", "apellidos"):
            valor = _nombre(d.contacto, "pila" if c.fijo == "nombre_pila" else "apellidos")
        else:
            valor = getattr(d.contacto, c.fijo)  # teléfono o ciudad
        self.o_para(c, valor, "contacto")

    def casilla(self, c: Campo) -> None:
        if not c.obligatorio:
            return self.pon(c, None)
        clase = clasificar(c.etiqueta)
        if clase == "acuse":
            return self.pon(c, "marcada", "regla", c.enlace)
        self.para(c, clase)

    def permiso(self, c: Campo, e: str) -> None:
        pais = next((k for k, p in _PAISES.items() if re.search(p, e)), self.d.pais)
        escrito = self.d.permiso.get(pais) if pais else None
        valor = None
        if escrito is not None:
            clave = "patrocinio" if _PATROCINIO.search(e) else "puedo"
            valor = _si_o_no(c, escrito[clave])
        self.o_para(c, valor, "permiso")

    def propia(self, c: Campo) -> None:
        """Una pregunta de la empresa: la respuesta guardada a la misma pregunta o, si no, el agente."""
        if {"misma", "parecida"} & set(self.d.reutilizar):
            buscada = normalizar_pregunta(c.etiqueta)
            for g in reversed(self.d.guardadas):
                if g["prefiere_no"] or not g["respuesta"].strip():
                    continue
                if normalizar_pregunta(g["pregunta"]) == buscada and _opcion(c, g["respuesta"]):
                    return self.pon(c, _opcion(c, g["respuesta"]), "guardada")
        self.r.pendientes.append(c)


def responder(formulario: Formulario, datos: Datos) -> Resultado:
    resolver = _Resolver(datos)
    resolver.pide_apellidos = any(_APELLIDOS.search(_etiqueta(c)) for c in formulario.campos)
    for campo in formulario.campos:
        resolver.campo(campo)
    return resolver.r


def completar(resultado: Resultado, propuestas: dict[str, tuple[str | None, str | None]]) -> Resultado:
    """Suma lo del agente: `propuestas` es campo → (valor, origen). Sin valor, sin origen o fuera de las
    opciones es «sin respuesta»: pausa si es obligatorio y en blanco si no."""
    final = _Resolver(Datos(contacto=Contacto()))
    final.r = Resultado(list(resultado.respuestas), list(resultado.pausas))
    for c in resultado.pendientes:
        valor, origen = propuestas.get(c.id, (None, None))
        final.o_para(c, valor if origen else None, origen or "perfil")
    return final.r
