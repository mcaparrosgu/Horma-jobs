"""Spec 011, T49: lector de las alertas de LinkedIn y su medida (RF-11.36c, 11.36g). Correo inventado."""
from test_s11_t48_alertas import CORREOS, _sin_datos_del_correo, correo

from horma.tools.alertas import LECTORES, linkedin


def test_linkedin_saca_los_campos_con_el_enlace_limpio():
    ofertas = linkedin.leer(correo("linkedin"))
    assert LECTORES["linkedin"] is linkedin.leer
    assert [(o.titulo, o.empresa, o.lugar) for o in ofertas] == [
        ("Auxiliar de oficina", "Papelería Inventada", "Zaragoza (Híbrido)"),
        ("Contable junior", "Cuentas Ficticias", "España (En remoto)"),
        ("Recepcionista", "Hotel Inventado", "Jaca"),
    ]
    assert [o.id_externo for o in ofertas] == ["1111111111", "2222222222", "3333333333"]
    assert ofertas[0].enlace == "https://www.linkedin.com/jobs/view/1111111111/"
    _sin_datos_del_correo(ofertas)


def test_la_medida_cuenta_las_de_linkedin(tmp_path):
    import shutil

    from test_s11_t48_alertas import medidor

    shutil.copy(CORREOS / "linkedin.eml", tmp_path)
    fila = medidor().medir(tmp_path)["linkedin"]
    assert (fila["anunciadas"], fila["leidas"], fila["enlace"]) == (3, 3, 3)
