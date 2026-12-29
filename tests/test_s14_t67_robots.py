"""Spec 014, T67 (RF-14.45, D-104): un solo criterio de `robots.txt` para la ingesta y el lector."""
import pytest

from horma.ingesta import middlewares, scrapy_base
from horma.tools import robots, sigue_abierta

URL = "https://empresa.com/empleo/1"


@pytest.mark.parametrize("texto", [
    "", "User-agent: *\nDisallow: /privado/", "User-agent: Googlebot\nDisallow: /",
    "User-agent: *\nContent-Signal: ai-train=no\nAllow: /"])
def test_se_puede_leer(texto):
    assert robots.motivo_veto(texto, URL) is None


@pytest.mark.parametrize("texto, motivo", [
    ("User-agent: *\nDisallow: /", "todos"),
    ("User-agent: HormaBot\nDisallow: /empleo/", "todos"),
    ("User-agent: ClaudeBot\nDisallow: /", "IA (ClaudeBot)"),
    ("User-agent: GPTBot\nDisallow: /empleo", "IA (GPTBot)"),
    ("User-agent: *\nContent-Signal: ai-input=no\nAllow: /", "ai-input=no"),
])
def test_veta(texto, motivo):
    assert robots.motivo_veto(texto, URL) == motivo


def test_la_ingesta_usa_los_mismos_nombres():
    assert middlewares.AGENTES_IA is robots.AGENTES_IA
    assert middlewares.AGENTE == robots.AGENTE
    assert scrapy_base.USER_AGENT == sigue_abierta.USER_AGENT == robots.USER_AGENT
