from pydantic import BaseModel, Field


class EntradaPuntuador(BaseModel):
    texto: str = Field(description="Lo que dictó, tal como lo entregó el navegador: no fiable.")


class SalidaPuntuador(BaseModel):
    texto: str = Field(description="El mismo texto, con signos de puntuación y mayúsculas.")
