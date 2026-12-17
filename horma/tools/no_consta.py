"""Lo que la oferta pide y el perfil no cubre del todo (spec 012, RF-12.40). Código puro, sin modelo.

Sale de las marcas guardadas al puntuar: un requisito exigido que el matcher marcó «a medias» o «no». Se dice
bajo los motivos, para que la usuaria sepa qué más pide la oferta y decida. No toca la nota."""
import re

from horma.tools.eliminatorios import _VACIAS, plano

MAXIMO = 2
SIN_VEREDICTO = "No te la recomendamos"


def _raices(texto: str) -> set[str]:
    return {p[:5] for p in re.findall(r"[^\W_]+", plano(texto)) if p not in _VACIAS and len(p) > 2}


def no_consta_del_todo(marcas: list[dict] | None, requisitos: list[str], motivos: str,
                       eliminatorios: list[dict], veredicto: str | None) -> list[dict]:
    """Hasta dos `{requisito, a_medias}`: los exigidos «a medias» o «no», sin repetir los que ya nombra un
    motivo ni los eliminatorios (RF-13.23). Sin marcas, o con el veredicto «No te la recomendamos», no sale
    nada."""
    if not marcas or veredicto in (None, SIN_VEREDICTO):
        return []
    dichas = _raices(motivos)
    ya_avisados = {plano(e["requisito"]).strip(" .") for e in eliminatorios}
    salida = []
    for marca in sorted(marcas, key=lambda m: m["cubierto"] != "no"):   # primero lo que no consta
        if marca["tipo"] != "exigido" or marca["cubierto"] == "si":
            continue
        if not 1 <= marca["requisito"] <= len(requisitos):
            continue
        requisito = requisitos[marca["requisito"] - 1].strip()
        raices = _raices(requisito)
        if not requisito or plano(requisito).strip(" .") in ya_avisados or (raices and raices <= dichas):
            continue
        salida.append({"requisito": requisito, "a_medias": marca["cubierto"] == "a_medias"})
        if len(salida) == MAXIMO:
            break
    return salida
