"""Contrato, jornada y modalidad desde los campos propios de cada fuente (RF-14.37, D-324).

Por código y sin modelo. Lo que no está en el mapa queda vacío y lo lee el analizador: no se adivina. La
clave es el conector de la fuente o, en las genéricas (`api_json`), su nombre."""
import re

# Valor de la fuente, en minúsculas y sin separadores («Full-Time», «full_time» → «fulltime»).
_HORAS = {"fulltime": "completa", "parttime": "parcial"}
_CONTRATOS = {
    "jobicy": {"internship": "practicas"},
    "himalayas": {"contractor": "freelance", "temporary": "temporal", "intern": "practicas"},
    "adzuna": {"permanent": "indefinido"},
    "arbeitnow": {"internship": "practicas"},
    "lever": {"intern": "practicas"},
    "workable": {"temporary": "temporal"},
}
# Fuente → campos donde dice el contrato y la jornada (los de Lever van dentro de `categories`).
_CAMPOS = {
    "jobicy": (("jobType",), ("jobType",)),
    "himalayas": (("employmentType",), ("employmentType",)),
    "adzuna": (("contract_type",), ("contract_time",)),
    "arbeitnow": (("job_types",), ("job_types",)),
    "lever": (("commitment",), ("commitment",)),
    "workable": (("jobtype",), ("jobtype",)),
}
_MODALIDAD = {
    "teamtailor": ("remoteStatus", {"fully": "remoto", "hybrid": "hibrido", "none": "presencial"}),
    "lever": ("workplaceType", {"remote": "remoto", "hybrid": "hibrido", "onsite": "presencial"}),
    "arbeitnow": ("remote", {"true": "remoto"}),
    "workable": ("remote", {"true": "remoto"}),
}


def _plano(valor) -> str:
    return re.sub(r"[^a-z]", "", str(valor).casefold())


def _valores(campos: dict, nombres: tuple[str, ...]) -> list[str]:
    salida = []
    for nombre in nombres:
        v = campos.get(nombre)
        salida += [_plano(x) for x in (v if isinstance(v, list) else [v]) if x not in (None, "")]
    return salida


def _unico(hallados: set) -> str | None:
    """Si la fuente dice dos cosas distintas, no se elige."""
    return hallados.pop() if len(hallados) == 1 else None


def _manfred(remoto) -> str | None:
    if not isinstance(remoto, int | float) or isinstance(remoto, bool) or not 0 <= remoto <= 100:
        return None
    return "remoto" if remoto == 100 else "presencial" if remoto == 0 else "hibrido"


def traducir(fuente: str, campos: dict) -> dict[str, str | None]:
    de_contrato, de_jornada = _CAMPOS.get(fuente, ((), ()))
    contratos = _CONTRATOS.get(fuente, {})
    contrato = _unico({contratos[v] for v in _valores(campos, de_contrato) if v in contratos})
    # «fulltime permanent» (Arbeitnow) empieza por las horas.
    jornada = _unico({j for v in _valores(campos, de_jornada) for k, j in _HORAS.items() if v.startswith(k)})
    modalidad = None
    if fuente == "manfred":
        modalidad = _manfred(campos.get("remote"))
    elif fuente in _MODALIDAD:
        nombre, mapa = _MODALIDAD[fuente]
        modalidad = _unico({mapa[v] for v in _valores(campos, (nombre,)) if v in mapa})
    return {"contrato": contrato, "jornada": jornada, "modalidad": modalidad}
