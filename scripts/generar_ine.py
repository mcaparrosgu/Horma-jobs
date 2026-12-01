"""Genera `horma/assets/ine/municipios.csv` desde la relación oficial de municipios del INE (RF-14.14).

Uso: python scripts/generar_ine.py diccionario26.xlsx
Fichero: https://www.ine.es/daco/daco42/codmun/diccionario26.xlsx"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SALIDA = Path(__file__).resolve().parents[1] / "horma" / "assets" / "ine" / "municipios.csv"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def filas(ruta: str):
    """Las filas de la primera hoja, como listas de texto (sin dependencias de Excel)."""
    with zipfile.ZipFile(ruta) as z:
        compartidas = []
        if "xl/sharedStrings.xml" in z.namelist():
            compartidas = ["".join(t.text or "" for t in si.iter(f"{NS}t"))
                           for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{NS}si")]
        for fila in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(f"{NS}row"):
            valores = []
            for celda in fila.iter(f"{NS}c"):
                v = celda.findtext(f"{NS}v")
                if celda.get("t") == "s":
                    v = compartidas[int(v)]
                elif celda.get("t") == "inlineStr":
                    v = "".join(t.text or "" for t in celda.iter(f"{NS}t"))
                valores.append((v or "").strip())
            yield valores


def main(ruta: str) -> None:
    cabecera, municipios = None, []
    for f in filas(ruta):
        if cabecera is None:
            if "CPRO" in f and "NOMBRE" in f:
                cabecera = f
            continue
        d = dict(zip(cabecera, f, strict=False))
        if re.fullmatch(r"\d{1,2}", d.get("CPRO", "")) and d.get("CMUN"):
            provincia = d["CPRO"].zfill(2)
            municipios.append((provincia + d["CMUN"].zfill(3), d["CODAUTO"].zfill(2), d["NOMBRE"]))
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("w", encoding="utf-8", newline="") as salida:
        escritor = csv.writer(salida, lineterminator="\n")
        escritor.writerow(("municipio", "comunidad", "nombre"))
        escritor.writerows(sorted(municipios))
    print(f"{len(municipios)} municipios en {SALIDA}")


if __name__ == "__main__":
    main(sys.argv[1])
