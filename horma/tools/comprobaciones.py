"""La tabla única de comprobaciones de la candidatura (017, RF-17.29; D-337). Código puro.

Cada comprobación (las de código, las del panel y las del juez) se declara aquí una sola vez, con su
documento, su gravedad, su alcance y su remedio. Un `Fallo` con una clave sin fila no se puede crear.

- Gravedad: `veracidad` (afirma algo que las fuentes no respaldan o lo exagera), `forma` o `aviso` (lo que
  solo ella puede arreglar). Ninguna de `veracidad` tiene remedio `aviso`.
- Alcance: `frase` (una frase de la carta o una línea del CV), `bloque` (un párrafo de la carta, o el resumen
  o un puesto del CV) o `documento`.
- Remedio: `codigo` (sin modelo), `retoque` (el `retocador`, solo ese trozo), `rehacer` o `aviso`.
- `instruccion`: la regla que recibe el retocador. `trozo_fijo`: dónde mirar cuando una pregunta del juez no
  señala frase."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Comprobacion:
    clave: str
    documento: str      # cv | carta | ambos
    origen: str         # codigo | panel | juez
    gravedad: str       # veracidad | forma | aviso
    alcance: str        # frase | bloque | documento
    remedio: str        # codigo | retoque | rehacer | aviso
    instruccion: str = ""
    trozo_fijo: str | None = None


_SIN_ORIGEN = "Di solo lo que dicen las fuentes que citas: quita o ajusta lo que no esté en ellas."
_TRATAMIENTO = "Usa un solo tratamiento, el de la carta, sin mezclar."


def _fila(clave, documento, gravedad, alcance, remedio, instruccion="", trozo_fijo=None, origen="codigo"):
    return Comprobacion(clave, documento, origen, gravedad, alcance, remedio, instruccion, trozo_fijo)


def _juez(tipo, documento, gravedad, instruccion):
    return _fila(f"juez_{tipo}", documento, gravedad, "frase", "retoque", instruccion, origen="juez")


def _pregunta(clave, documento, instruccion, trozo_fijo=None, alcance="frase"):
    return _fila(clave, documento, "forma", alcance, "retoque", instruccion, trozo_fijo, origen="panel")


COMPROBACIONES: dict[str, Comprobacion] = {c.clave: c for c in (
    # Veracidad por código (RT-08, RT-09)
    _fila("trazabilidad_sin_traza", "ambos", "veracidad", "frase", "retoque", _SIN_ORIGEN),
    _fila("trazabilidad_fragmento", "ambos", "veracidad", "frase", "retoque", _SIN_ORIGEN),
    _fila("trazabilidad_termino", "ambos", "veracidad", "frase", "retoque", _SIN_ORIGEN),
    _fila("trazabilidad_fecha", "ambos", "veracidad", "frase", "retoque",
          "Quita la fecha o pon la que dicen las fuentes."),
    _fila("rasgo_personal", "ambos", "veracidad", "frase", "retoque",
          "Quita el dato personal y deja solo lo que ha hecho."),
    _fila("cv_fecha_imposible", "cv", "veracidad", "frase", "retoque",
          "Escribe la fecha como está en las fuentes."),
    _fila("cv_periodo_reves", "cv", "veracidad", "frase", "retoque",
          "Escribe el periodo como está en las fuentes."),
    # Forma: ambos
    _fila("muletilla", "ambos", "forma", "frase", "retoque",
          "Cambia la muletilla de IA por un hecho concreto de las fuentes."),
    # Forma: CV (RF-13.5, RF-5.4)
    _fila("cv_resumen_largo", "cv", "forma", "bloque", "retoque", "El resumen no pasa de 80 palabras."),
    _fila("cv_puesto_lineas", "cv", "forma", "bloque", "retoque", "Un puesto no pasa de 5 líneas."),
    _fila("cv_verbo_repetido", "cv", "forma", "bloque", "retoque",
          "No empieces más de 2 líneas de un puesto con el mismo verbo."),
    _fila("cv_linea_larga", "cv", "forma", "frase", "retoque", "La línea no pasa de 30 palabras."),
    _fila("cv_copia_oferta", "cv", "forma", "frase", "retoque",
          "No repitas 6 palabras seguidas de la oferta."),
    _fila("cv_largo", "cv", "forma", "documento", "rehacer"),
    _fila("cv_corto", "cv", "forma", "documento", "rehacer"),
    _fila("cv_sin_secciones", "cv", "forma", "documento", "rehacer"),
    _fila("cv_formato_ats", "cv", "forma", "documento", "rehacer"),
    _fila("cv_palabra_oferta", "cv", "aviso", "documento", "aviso"),
    _fila("cv_requisito_sin_origen", "cv", "aviso", "documento", "aviso"),
    # Forma: carta (RF-13.10, RF-13.11)
    _fila("carta_saludo", "carta", "forma", "frase", "codigo"),
    _fila("carta_longitud", "carta", "forma", "bloque", "retoque",
          "La carta tiene entre 120 y 250 palabras: ajusta este párrafo."),
    _fila("carta_parrafos", "carta", "forma", "documento", "rehacer"),
    _fila("carta_parrafo_largo", "carta", "forma", "bloque", "retoque",
          "El párrafo no pasa de 90 palabras."),
    _fila("carta_frases_largas", "carta", "forma", "frase", "retoque",
          "Frases cortas, de menos de 25 palabras, una idea cada una."),
    _fila("carta_no_nombra", "carta", "forma", "bloque", "retoque",
          "Nombra la empresa y el puesto, tal cual están en la oferta."),
    _fila("carta_copia", "carta", "forma", "frase", "retoque",
          "Cuéntalo con tus palabras: ni 6 palabras seguidas de la oferta ni una línea entera del CV."),
    _fila("carta_tratamientos", "carta", "forma", "frase", "retoque", _TRATAMIENTO),
    _fila("carta_inicios_iguales", "carta", "forma", "frase", "retoque",
          "No empieces este párrafo como los demás."),
    _fila("carta_cierre", "carta", "forma", "bloque", "retoque",
          "El cierre pide solo la entrevista: sin horarios, sueldo ni condiciones."),
    _fila("carta_lista_negra", "carta", "forma", "frase", "retoque",
          "Quita la fórmula rancia y dilo en llano."),
    # Panel de lectores (RF-13.14, RF-13.15)
    _pregunta("lector_criterio", "cv", "Escribe el criterio con las palabras de las fuentes.", "resumen"),
    _pregunta("E1", "cv", "El resumen nombra el puesto o la especialidad y un hecho concreto.", "resumen"),
    _pregunta("E2", "cv", "Di qué hizo y con qué alcance, solo con cifras de las fuentes.", "puestos"),
    _pregunta("E3", "cv", "Que se localicen el cargo, la empresa, las fechas y la formación."),
    _pregunta("E4", "cv", "El mismo registro de principio a fin."),
    _pregunta("E5", "cv", "Lo primero que se lee responde a lo principal que pide la oferta.", "resumen"),
    _pregunta("E6", "carta", "La primera frase une el puesto con un hecho de ella.", "primera_frase"),
    _pregunta("E7", "carta", "Responde a un requisito concreto de la oferta con una prueba.",
              "parrafo_2"),
    _pregunta("E8", "carta", "Di algo que no valdría para otra oferta.", "parrafo_1"),
    _pregunta("E9", "carta", "Di en llano lo que falta, sin disculparte.", "penultimo_parrafo"),
    _pregunta("E10", "carta", _TRATAMIENTO, "tratamiento"),
    # Juez de veracidad (RF-3.4)
    _juez("sin_origen", "ambos", "veracidad", _SIN_ORIGEN),
    _juez("inflado", "ambos", "veracidad",
          "No agrandes el cargo, la cifra ni la duración: lo que dicen las fuentes."),
    _juez("promesa", "ambos", "veracidad", "No prometas nada que las fuentes no respalden."),
    _juez("incoherente", "ambos", "veracidad", "Que case con las fechas y el resto del documento."),
    _juez("rasgo_personal", "ambos", "veracidad", "Cuenta un hecho, no cómo es."),
    _juez("repite_cv", "carta", "forma", "Cuenta por qué encaja con la oferta en vez de repetir el CV."),
    _juez("suena_a_ia", "ambos", "forma", "Cuéntalo con un hecho concreto, sin sonar genérico."),
)}


class Fallo(str):
    """Un fallo de una comprobación. Como texto es el aviso de siempre (`motivo`); además lleva la clave de
    su fila, el documento y el trozo que falla (`None` si lo fija la tabla o es el documento entero)."""

    clave: str
    documento: str | None
    trozo: str | None

    def __new__(cls, motivo: str, clave: str, trozo: str | None = None, documento: str | None = None):
        fila = COMPROBACIONES[clave]
        yo = super().__new__(cls, motivo)
        yo.clave, yo.trozo = clave, trozo
        yo.documento = documento or (None if fila.documento == "ambos" else fila.documento)
        return yo

    @property
    def motivo(self) -> str:
        return str(self)

    def con_prefijo(self, prefijo: str, documento: str | None = None) -> "Fallo":
        return Fallo(f"{prefijo}{self}", self.clave, self.trozo, documento or self.documento)

    def datos(self) -> dict:
        """Para el estado del flujo, que se guarda como datos planos."""
        return {"clave": self.clave, "documento": self.documento, "trozo": self.trozo, "motivo": str(self)}
