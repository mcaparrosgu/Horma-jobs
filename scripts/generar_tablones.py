"""Genera config/tablones/<plataforma>.json, la lista de tablones que leen los conectores.

Fuentes: el directorio abierto «ATS Career Page URLs» (CC BY 4.0,
https://huggingface.co/datasets/latmay/ats-career-page-urls) y las ofertas de la prueba
práctica (los tablones que ya tenían ofertas en España). Uso, con los ficheros ya descargados:

    python -I scripts/generar_tablones.py <ats_career_page_urls.csv> [carpeta de la prueba con *.jsonl]

Lever y Ashby salen del directorio de ATS de LastRound AI (CC BY 4.0, datahub.io/lastroundai-hiring-data),
que además da el nombre de cada empresa:

    python -I scripts/generar_tablones.py --lastround <lastroundai-ats-company-directory.csv>
"""
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

SALIDA = Path(__file__).resolve().parents[1] / "config" / "tablones"
FIJOS = {"teamtailor": [f"{s}.teamtailor.com" for s in ("leroymerlinspain", "temporing", "sanitas", "dia",
                                                        "sacyr")],
         "personio": []}
# Amavir y la Clínica Universidad de Navarra usan dominio propio.
FIJOS["teamtailor"] += ["empleo.amavir.es", "jobs.cun.es"]
SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
HOST = re.compile(r"^[a-z0-9][a-z0-9.-]*\.[a-z]{2,}$")
ORIGEN = ("ATS Career Page URLs (CC BY 4.0, huggingface.co/datasets/latmay/ats-career-page-urls) y la prueba "
          "práctica de ingesta. Se genera con scripts/generar_tablones.py.")


def lastround(ruta: str) -> None:
    empresas: dict[str, dict[str, str]] = {"lever": {}, "ashby": {}}
    with open(ruta, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            if fila["ats_vendor"] in empresas and SLUG.match(fila["board_slug"]):
                empresas[fila["ats_vendor"]][fila["board_slug"]] = fila["company_name"]
    SALIDA.mkdir(parents=True, exist_ok=True)
    for plataforma, nombres in empresas.items():
        datos = {"_origen": "LastRound AI hiring data (CC BY 4.0, datahub.io/lastroundai-hiring-data). "
                            "Se genera con scripts/generar_tablones.py --lastround.",
                 "tablones": sorted(nombres), "empresas": dict(sorted(nombres.items()))}
        (SALIDA / f"{plataforma}.json").write_text(json.dumps(datos, indent=1, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
        print(plataforma, len(nombres))


def main() -> None:
    if sys.argv[1] == "--lastround":
        return lastround(sys.argv[2])
    hosts = {p: set(fijos) for p, fijos in FIJOS.items()}
    with open(sys.argv[1], encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            plataforma = fila["ats_platform"].lower()
            if plataforma in hosts:
                hosts[plataforma].add((urlsplit(fila["canonical_url"]).hostname or "").lower())
    if len(sys.argv) > 2:
        for plataforma, lista in hosts.items():
            prueba = Path(sys.argv[2]) / f"{plataforma}.jsonl"
            if prueba.exists():
                lista |= {(urlsplit(json.loads(x)["url"]).hostname or "").lower()
                          for x in prueba.read_text(encoding="utf-8").splitlines()}
    SALIDA.mkdir(parents=True, exist_ok=True)
    for plataforma, lista in hosts.items():
        buenos = sorted(h for h in lista if HOST.match(h))
        (SALIDA / f"{plataforma}.json").write_text(
            json.dumps({"_origen": ORIGEN, "tablones": buenos}, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8")
        print(plataforma, len(buenos))


if __name__ == "__main__":
    main()
