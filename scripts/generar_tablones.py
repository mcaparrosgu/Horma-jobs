"""Genera config/tablones/<plataforma>.json, la lista de tablones que leen los conectores.

Fuentes: el directorio abierto «ATS Career Page URLs» (CC BY 4.0,
https://huggingface.co/datasets/latmay/ats-career-page-urls) y las ofertas de la prueba
práctica (los tablones que ya tenían ofertas en España). Uso, con los ficheros ya descargados:

    python -I scripts/generar_tablones.py <ats_career_page_urls.csv> [carpeta de la prueba con *.jsonl]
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
HOST = re.compile(r"^[a-z0-9][a-z0-9.-]*\.[a-z]{2,}$")
ORIGEN = ("ATS Career Page URLs (CC BY 4.0, huggingface.co/datasets/latmay/ats-career-page-urls) y la prueba "
          "práctica de ingesta. Se genera con scripts/generar_tablones.py.")


def main() -> None:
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
