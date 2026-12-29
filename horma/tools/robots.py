"""¿Permite el robots.txt del portal leer esa URL? (RF-1.7, RT-15, D-104). El mismo criterio para la ingesta
y para el lector de enlaces (RF-14.45)."""
import re
from urllib.robotparser import RobotFileParser

from protego import Protego

AGENTE = "HormaBot"
USER_AGENT = "HormaBot/0.1 (robot@hormajobs.com)"  # D-381
AGENTES_IA = ("ClaudeBot", "Claude-Web", "Claude-User", "anthropic-ai", "GPTBot", "OAI-SearchBot",
              "ChatGPT-User", "PerplexityBot", "Google-Extended", "CCBot")
SIN_ENTRADA_IA = re.compile(r"(?im)^\s*content-signal\s*:[^#\n]*\bai-input\s*=\s*no\b")


def motivo_veto(robots_txt: str, url: str) -> str | None:
    """None si se puede leer; si no, «todos», «IA (agente)» o «ai-input=no»."""
    if SIN_ENTRADA_IA.search(robots_txt):
        return "ai-input=no"
    reglas = Protego.parse(robots_txt)
    if not reglas.can_fetch(url, AGENTE):
        return "todos"
    return next((f"IA ({a})" for a in AGENTES_IA if not reglas.can_fetch(url, a)), None)


def permite(robots_txt: str | None, url: str, agente: str = AGENTE) -> bool | None:
    """True/False según el robots.txt; None si no se pudo leer. Un robots.txt vacío no restringe."""
    if robots_txt is None:
        return None
    p = RobotFileParser()
    p.parse(robots_txt.splitlines())
    return p.can_fetch(agente, url)
