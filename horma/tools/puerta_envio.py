"""La puerta (spec 011, RF-11.12): las ocho condiciones, por código. Pasa lo que no tiene ningún freno.

Cada freno dice a dónde va el envío: «pendiente_de_ti» (ella puede resolverlo), «enviala_tu» (RF-11.14b y
11.23: Horma no puede) o «espera» (sigue en la tanda y sale cuando se pueda)."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Puerta:
    origen: str            # por_mi | regla | igual
    modo: str              # prueba | real
    cumple_regla: bool
    candidatura_lista: bool
    pdf: str               # comprobado | sin_comprobar | ilegible
    eliminatorios: tuple[str, ...]
    sin_responder: tuple[str, ...]
    instrucciones_o_fraude: bool
    abierta: bool
    portal_admitido: bool
    portal_en_pausa: bool
    enviados_hoy: int
    tope_diario: int
    presupuesto_ok: bool
    encendido: bool
    consentimiento: bool


@dataclass(frozen=True)
class Freno:
    condicion: int
    motivo: str   # el `Motivo` de la pausa, si va a «Pendientes de ti»
    texto: str
    destino: Literal["pendiente_de_ti", "enviala_tu", "espera"] = "pendiente_de_ti"


def puerta(p: Puerta) -> list[Freno]:
    frenos: list[Freno] = []
    por_regla = p.origen == "regla"
    if por_regla and not p.cumple_regla:
        frenos.append(Freno(1, "aviso", "La oferta ya no cumple tu regla de envío."))
    if not p.candidatura_lista:
        frenos.append(Freno(2, "aviso", "El CV o la carta tienen avisos por revisar."))
    if p.pdf == "ilegible":
        frenos.append(Freno(3, "aviso", "El PDF no se lee bien: no sale así."))
    elif p.pdf != "comprobado" and p.modo == "real":
        frenos.append(Freno(3, "aviso", "No se ha podido comprobar el PDF."))
    if por_regla and p.eliminatorios:
        frenos.append(Freno(4, "eliminatorio", "; ".join(p.eliminatorios)))
    if p.sin_responder:
        frenos.append(Freno(5, "pregunta", "; ".join(p.sin_responder)))
    if p.instrucciones_o_fraude:
        frenos.append(Freno(6, "aviso", "La oferta trae instrucciones escondidas o señales de fraude."))
    if not p.abierta:
        frenos.append(Freno(7, "portal", "La oferta ya no está abierta.", "enviala_tu"))
    elif p.portal_en_pausa or (p.modo == "real" and not p.portal_admitido):
        frenos.append(Freno(7, "portal", "Horma no puede enviar a este portal ahora.", "enviala_tu"))
    if not p.consentimiento or not p.encendido:
        frenos.append(Freno(8, "aviso", "El envío está apagado.", "espera"))
    elif p.enviados_hoy >= p.tope_diario:
        frenos.append(Freno(8, "aviso", "Ya has llegado al tope de hoy.", "espera"))
    elif not p.presupuesto_ok:
        frenos.append(Freno(8, "aviso", "Hoy no queda presupuesto.", "espera"))
    return frenos
