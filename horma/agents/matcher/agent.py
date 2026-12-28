from pathlib import Path

from horma.agents.base import Agente
from horma.agents.matcher.schemas import EntradaMatcher, SalidaMatcher


class Matcher(Agente[EntradaMatcher, SalidaMatcher]):
    nombre = "matcher"
    modelo = "mayor"
    entrada = EntradaMatcher
    salida = SalidaMatcher

    @classmethod
    def prompt_para(cls, entrada: EntradaMatcher) -> str:
        """El apartado de las tareas, solo si alguna oferta las trae (RF-12.46): sin ellas, el modelo recibe
        lo mismo que antes de tenerlas."""
        if not any(o.oferta.tareas for o in entrada.ofertas):
            return cls.prompt()
        return cls.prompt() + (Path(__file__).parent / "prompt_tareas.md").read_text(encoding="utf-8")
