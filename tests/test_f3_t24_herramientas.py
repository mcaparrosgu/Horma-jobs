"""Fase 3 · T24: herramienta `avisos_vigentes` (RF-3.6c, RF-3.8)."""


from horma.schemas.candidatura import Aviso, Problema
from horma.tools.avisos_vigentes import avisos_vigentes


# --- avisos_vigentes ---------------------------------------------------------------------------
def _p(documento, frase, tipo="inflado"):
    return Problema(documento=documento, tipo=tipo, frase=frase, motivo="m")


def test_conserva_solo_los_problemas_cuya_frase_sigue_literal():
    cv = "## Experiencia\nLíder de sala en Bar Sol\nManejo de TPV"
    problemas = [_p("cv", "Líder de sala en Bar Sol"), _p("cv", "Frase que ya se reescribió")]
    avisos = avisos_vigentes("cv", cv, problemas)
    assert [a.frase for a in avisos] == ["Líder de sala en Bar Sol"] and isinstance(avisos[0], Aviso)
    assert avisos[0].documento == "cv" and "inflado" not in avisos[0].mensaje


def test_solo_cuenta_los_problemas_de_su_documento():
    problemas = [_p("cv", "frase uno"), _p("carta", "frase uno")]
    assert [a.documento for a in avisos_vigentes("carta", "frase uno", problemas)] == ["carta"]
    assert [a.documento for a in avisos_vigentes("cv", "frase uno", problemas)] == ["cv"]


def test_acepta_dicts_y_no_repite_avisos():
    d = {"documento": "carta", "tipo": "repite_cv", "frase": "Copia", "motivo": "m"}
    assert len(avisos_vigentes("carta", "Copia del CV", [d, d])) == 1


def test_un_documento_editado_sin_la_frase_ya_no_tiene_aviso():
    assert avisos_vigentes("cv", "Texto nuevo", [_p("cv", "Texto viejo")]) == []
    assert avisos_vigentes("cv", "", [_p("cv", "")]) == []
