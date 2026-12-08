"""Marca de «datos reales» (RF-15.27): la llevan los archivos que salen de la app con datos de usuarias
(el caso exportado y las trazas de la consola). Un archivo con la marca no puede entrar en el repositorio:
lo comprueba `tests/test_sin_datos_reales.py`. Se arma por partes para que este archivo no la lleve entera."""
CLAVE = "_marca"
MARCA = "HORMA-DATOS-" + "REALES"
