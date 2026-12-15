from datetime import date

import controles_calidad as cc
from conftest import RAIZ

XLS = RAIZ / "xls"


def test_estan_los_17_archivos_del_dashboard():
    assert len(list(XLS.glob("*.xls"))) == 17


def test_leer_ue_pliego_trae_fecha_y_pliego_452():
    info = cc.leer(XLS / "ue_pliego.xls")
    assert isinstance(info["fecha"], date)
    assert any(f["etiqueta"].startswith("Pliego 452") for f in info["filas"])


def test_cada_fila_tiene_8_medidas_numericas():
    for nombre, info in cc.leer_todos(XLS).items():
        assert info["filas"], f"{nombre} no trae filas"
        for f in info["filas"]:
            assert len(f["n"]) == 8, nombre


def test_los_17_archivos_son_de_gasto_con_fecha():
    for nombre, info in cc.leer_todos(XLS).items():
        assert info["fecha"] is not None, nombre
