"""Los pasos fijos de Teamtailor (spec 011, RF-11.40): cada campo, por su nombre interno. Como en el original,
el archivo se sube al elegirlo y hay que esperar a que vuelva su dirección."""
from horma.navegador_envio.pasos.comun import ESPERA_MS, Conductor, pdf

# El campo de archivo → el de texto donde queda la dirección de lo subido.
_SUBIDAS = {"candidate_resume_remote_url": "candidate[resume_remote_url]",
            "candidate_file_remote_url": "candidate[file_remote_url]"}


class ConductorDeTeamtailor(Conductor):
    def rellenar(self, pagina, campo: str, valor: str, ficheros: dict[str, str]) -> None:
        control = pagina.locator(f'[name="{campo}"], [id="{campo}"]')
        tipo = control.first.evaluate("e => e.tagName === 'SELECT' ? 'select' : e.type")
        if tipo == "file":
            self._subir(pagina, control, campo, valor, ficheros)
        elif tipo == "radio" or (tipo == "checkbox" and control.count() > 1):
            self._marcar(control, valor)
        elif tipo == "checkbox":
            control.check()
        elif tipo == "select":
            control.select_option(label=valor)
        else:
            control.fill(valor)

    @staticmethod
    def _subir(pagina, control, campo: str, valor: str, ficheros: dict[str, str]) -> None:
        from playwright.sync_api import expect

        control.set_input_files(pdf(valor, ficheros))
        expect(pagina.locator(f'[name="{_SUBIDAS[campo]}"]')).not_to_have_value("", timeout=ESPERA_MS)

    @staticmethod
    def _marcar(control, valor: str) -> None:
        """La opción cuya etiqueta es la respuesta; si ya no está, el formulario ha cambiado."""
        for i in range(control.count()):
            opcion = control.nth(i)
            texto = opcion.evaluate("e => e.labels[0] ? e.labels[0].textContent : ''")
            if " ".join(texto.split()) == valor:
                return opcion.check()
        raise LookupError("no está esa opción")
