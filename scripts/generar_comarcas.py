"""Genera `horma/assets/ine/comarcas.csv`: cada comarca oficial con los códigos INE de sus municipios (D-186).

Hoy, solo Cataluña. Fuente: «Municipis de Catalunya Geo» (Generalitat de Catalunya, Idescat e ICGC), en
https://analisi.transparenciacatalunya.cat/d/9aju-tpwc, bajo la «Llicència oberta d'ús d'informació -
Catalunya» (se puede reutilizar citando la fuente y la fecha de actualización).
Uso: python scripts/generar_comarcas.py cataluna.json
Fichero: https://analisi.transparenciacatalunya.cat/resource/9aju-tpwc.json?$limit=2000
El código de municipio de Idescat tiene 6 cifras: las cinco primeras son las del INE. Se comprueba contra
`municipios.csv`: si alguno no existe, el script falla y no escribe nada."""
import csv
import json
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "horma" / "assets" / "ine"
SALIDA = ASSETS / "comarcas.csv"
COMUNIDAD = "09"  # Cataluña, en `municipios.csv`


def main(ruta: str) -> None:
    with (ASSETS / "municipios.csv").open(encoding="utf-8", newline="") as f:
        ine = {fila["municipio"]: fila["comunidad"] for fila in csv.DictReader(f)}
    filas, desconocidos = [], []
    for m in json.loads(Path(ruta).read_text(encoding="utf-8")):
        if m["codi"].startswith("9999"):  # «No consta» y «Altres/Diversos»: no son municipios
            continue
        codigo = m["codi"][:5]
        if ine.get(codigo) != COMUNIDAD:
            desconocidos.append((m["codi"], m["nom"]))
        filas.append((f"{COMUNIDAD}-{m['codi_comarca']}", m["nom_comarca"], codigo))
    if desconocidos:
        sys.exit(f"Códigos que no son de Cataluña en el INE: {desconocidos[:5]} ({len(desconocidos)})")
    filas.sort()
    with SALIDA.open("w", encoding="utf-8", newline="") as salida:
        escritor = csv.writer(salida, lineterminator="\n")
        escritor.writerow(("comarca", "nombre", "municipio"))
        escritor.writerows(filas)
    print(f"{len({f[0] for f in filas})} comarcas y {len(filas)} municipios en {SALIDA}")


if __name__ == "__main__":
    main(sys.argv[1])
