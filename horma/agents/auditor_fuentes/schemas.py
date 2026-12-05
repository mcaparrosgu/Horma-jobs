from pydantic import BaseModel, Field


class EntradaAuditorFuentes(BaseModel):
    url: str
    condiciones: str = Field(min_length=1, description="Texto de las condiciones de uso.")
    robots: str | None = None


class SalidaAuditorFuentes(BaseModel):
    son_condiciones: bool = Field(
        description="Verdadero si el texto son las condiciones de uso o el aviso legal del portal.")
    permite_uso_automatizado: bool | None = Field(
        description="Verdadero si permiten expresamente una API o el acceso automatizado; falso si "
                    "prohíben robots, scraping, minería de datos o extracción automática; vacío "
                    "si no lo dicen.")
    prohibe_copiar: bool = Field(
        description="Verdadero si prohíben copiar o reproducir los contenidos.")
    limita_uso: bool = Field(
        description="Verdadero si limitan el uso a personal, privado o no comercial, o prohíben "
                    "extraer o reutilizar los contenidos.")
    requiere_clave: bool = Field(description="Verdadero si el acceso exige registro o clave de API.")
    motivos: list[str] = Field(min_length=1, max_length=4,
                               description="De 1 a 4 frases cortas que expliquen la decisión.")
    citas: list[str] = Field(default_factory=list,
                             description="Frases literales de las condiciones que la respaldan.")
    instrucciones_embebidas: list[str] = Field(default_factory=list)
