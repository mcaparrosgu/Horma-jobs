"""Spec 014 · T02 (RF-14.1): el ingestor es un paquete y lee con Scrapy."""
import importlib


def test_la_api_del_ingestor_vive_en_su_modulo():
    api = importlib.import_module("horma.ingesta.api")
    import horma.ingesta

    assert horma.ingesta.ClienteApi is api.ClienteApi and horma.ingesta.ErrorApi is api.ErrorApi
    assert importlib.import_module("scrapy")
