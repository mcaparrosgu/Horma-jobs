"""El buzón de la dirección de Horma (spec 011, RF-11.20c): una pieza intercambiable."""
from horma.config import Ajustes
from horma.web.buzon.base import Buzon


def crear(a: Ajustes) -> Buzon | None:
    """El configurado en `HORMA_BUZON` (`local` o `ses`), o ninguno."""
    if a.horma_buzon == "local" and a.horma_buzon_carpeta:
        from horma.web.buzon.local import Local

        return Local(a.horma_buzon_carpeta)
    if a.horma_buzon == "ses" and a.horma_s3_correo:
        from horma.web.buzon.ses import Ses

        return Ses.de_ajustes(a)
    return None
