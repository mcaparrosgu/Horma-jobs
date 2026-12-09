"""Lectores de las alertas de empleo (spec 011, bloque I): uno por portal, solo código."""
from horma.tools.alertas import indeed, infojobs, linkedin

LECTORES = {"indeed": indeed.leer, "infojobs": infojobs.leer, "linkedin": linkedin.leer}
