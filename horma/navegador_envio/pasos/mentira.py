"""Los pasos fijos del portal de mentira (spec 011, RF-11.17b): cada campo, por su `id`."""
from horma.navegador_envio.pasos.comun import Conductor, pdf


class ConductorDeMentira(Conductor):
    def rellenar(self, pagina, campo: str, valor: str, ficheros: dict[str, str]) -> None:
        control = pagina.locator(f'[id="{campo}"]')
        tipo = control.evaluate("e => e.tagName === 'SELECT' ? 'select' : e.type")
        if tipo == "file":
            control.set_input_files(pdf(valor, ficheros))
        elif tipo == "checkbox":
            control.check()
        elif tipo == "select":
            control.select_option(label=valor)
        else:
            control.fill(valor)
