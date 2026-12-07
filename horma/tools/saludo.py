"""El saludo de la carta lo decide el código (RF-13.10, D-057, D-060): a la persona de selección si la
oferta da su nombre (con «Sr.» o «Sra.» solo si deja claro cuál); si no, al equipo de selección con el
nombre exacto de la empresa."""

_TRATO = {"sr": "Sr. ", "sra": "Sra. "}


def saludo_de_la_carta(oferta) -> str:
    persona = getattr(oferta, "persona_seleccion", None)
    if persona is not None:
        return f"Hola, {_TRATO.get(persona.trato, '')}{persona.nombre}:"
    empresa = (getattr(oferta, "empresa", None) or "").strip()
    return f"Hola, equipo de selección de {empresa}:" if empresa else "Hola, equipo de selección:"
