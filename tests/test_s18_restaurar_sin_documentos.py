"""018 T17: una copia sin documentos (la de producción con datos inventados) también se restaura. El `grep` de las huellas
esperadas no encuentra nada y, con `set -e`, abortaba la restauración justo antes de dar el visto bueno."""
from pathlib import Path

GUION = (Path(__file__).resolve().parent.parent / "deploy" / "restaurar.sh").read_text(encoding="utf-8")


def test_el_grep_de_huellas_no_aborta_si_la_copia_no_lleva_documentos():
    linea = next(x for x in GUION.splitlines() if x.startswith("grep '^huella '"))
    assert "|| true" in linea
