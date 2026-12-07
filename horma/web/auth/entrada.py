"""Entrada cerrada hasta el paso 9 (spec 015, RF-15.1)."""
from horma.config import ajustes


def puede_entrar(sub: str, correo_verificado: str | None) -> bool:
    """Con la entrada abierta, cualquiera. Cerrada, solo las cuentas de HORMA_ADMINS y los correos verificados
    de HORMA_CUENTAS_PRUEBA."""
    a = ajustes()
    if a.entrada_abierta():
        return True
    if sub and sub in a.admins():
        return True
    return bool(correo_verificado) and correo_verificado.strip().lower() in a.cuentas_prueba()
