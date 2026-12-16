"""Fase 4 · T08: `flujo correr candidatura` se para en la pausa y con `--aprobar` sigue con `entregar` y
guarda los dos PDF en la carpeta de la traza (RF-4.3)."""
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from horma import config
from horma.cli import app as cli
from horma.evals import SETS, EsperadoCv, _entrada_cv

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _desde_la_raiz(monkeypatch):
    monkeypatch.chdir(RAIZ)
    config.ajustes.cache_clear()
    yield
    config.ajustes.cache_clear()


def _consola(tmp_path, *extra):
    caso = RAIZ / "evals/cv/casos/10-flujo-camarera-con-tres-cv-base"
    e = _entrada_cv(caso)
    esperado = EsperadoCv.model_validate_json((caso / "esperado.json").read_text(encoding="utf-8"))
    resp = tmp_path / "r.json"
    resp.write_text(json.dumps(SETS["cv"].simuladas(esperado, e)), encoding="utf-8")
    ofertas = tmp_path / "o.json"
    ofertas.write_text(json.dumps({"ofertas": [{"oferta_id": 5, "oferta": e["oferta"]}]}), encoding="utf-8")
    orden = ["flujo", "correr", "candidatura", "--usuaria", e["usuaria"], "--oferta", "5", "--ofertas",
             str(ofertas), "--simulado", "--respuestas", str(resp), *extra]
    return CliRunner().invoke(cli, orden, input="\n" * 20)


def test_flujo_correr_paso_a_paso_con_traza(tmp_path):
    r = _consola(tmp_path, "--paso-a-paso", "--traza", str(tmp_path / ".local" / "t"))
    assert r.exit_code == 0, r.output
    assert "componer" in r.output and "En pausa" in r.output
    assert sorted(p.name for p in (tmp_path / ".local" / "t").iterdir())[-1].endswith("componer.json")


@pytest.mark.usefixtures("limites_reales")
def test_eval_correr_cv_simulado_aprueba():
    r = CliRunner().invoke(cli, ["eval", "correr", "cv", "--simulado"])
    assert r.exit_code == 0, r.output
    assert "APROBADO" in r.output


def test_sin_aprobar_termina_en_pausa_y_no_hay_pdf(tmp_path):
    r = _consola(tmp_path, "--traza", str(tmp_path / ".local" / "t"))
    assert r.exit_code == 0, r.output
    assert "En pausa: falta la aprobación" in r.output
    assert not list((tmp_path / ".local" / "t").glob("*.pdf"))


def test_con_aprobar_sigue_con_entregar_y_guarda_los_dos_pdf(tmp_path):
    r = _consola(tmp_path, "--aprobar", "--traza", str(tmp_path / ".local" / "t"))
    assert r.exit_code == 0, r.output
    assert "En pausa" not in r.output and "entregar" in r.output
    carpeta = tmp_path / ".local" / "t"
    assert (carpeta / "cv.pdf").read_bytes().startswith(b"%PDF")
    assert (carpeta / "carta.pdf").read_bytes().startswith(b"%PDF")
    assert sorted(p.name for p in carpeta.glob("*.json"))[-1].endswith("entregar.json")


def test_aprobar_sin_traza_avisa_de_que_no_guarda_los_pdf(tmp_path):
    r = _consola(tmp_path, "--aprobar")
    assert r.exit_code == 0, r.output
    assert "--traza" in r.output


def test_aprobar_en_un_flujo_sin_pausa_da_error(tmp_path):
    entrada = tmp_path / "e.md"
    entrada.write_text("texto", encoding="utf-8")
    resp = tmp_path / "r.json"
    resp.write_text("[]", encoding="utf-8")
    r = CliRunner().invoke(cli, ["flujo", "correr", "procesar_oferta", "--entrada", str(entrada),
                                 "--aprobar", "--simulado", "--respuestas", str(resp)])
    assert r.exit_code == 2 and "pausa" in r.output
