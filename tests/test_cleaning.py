"""Pruebas de limpieza y normalización de códigos postales."""

import pandas as pd

from src.cleaning import (
    limpiar_denue_asentamiento,
    normalizar_codigo_postal,
)


def test_normalizar_cp_ceros_izquierda():
    assert normalizar_codigo_postal("6000") == "06000"
    assert normalizar_codigo_postal("06000") == "06000"
    assert normalizar_codigo_postal(6000) == "06000"
    assert normalizar_codigo_postal("2010") == "02010"
    assert normalizar_codigo_postal("142") == "00142"
    assert normalizar_codigo_postal("00000") == "00000"


def test_normalizar_cp_invalido():
    assert pd.isna(normalizar_codigo_postal(""))
    assert pd.isna(normalizar_codigo_postal(None))
    assert pd.isna(normalizar_codigo_postal("123456"))


def test_agrupa_duplicados_tras_normalizar_cp():
    crudo = pd.DataFrame(
        {
            "cve_alcaldia": ["015", "015", "015"],
            "alcaldia": ["Cuauhtémoc", "Cuauhtémoc", "Cuauhtémoc"],
            "tipo_asentamiento": ["COLONIA", "COLONIA", "COLONIA"],
            "asentamiento": ["CENTRO", "CENTRO", "CENTRO"],
            "codigo_postal": ["6000", "06000", "06000"],
            "unidades_total": [1, 10, 5],
            "comercio_menor_46": [1, 4, 2],
            "comercio_mayor_43": [0, 1, 0],
            "mensajeria_paqueteria_492": [0, 1, 0],
        }
    )
    limpio, _problemas = limpiar_denue_asentamiento(crudo)
    assert len(limpio) == 1
    fila = limpio.iloc[0]
    assert fila["codigo_postal"] == "06000"
    assert int(fila["unidades_total"]) == 16
    assert int(fila["comercio_menor_46"]) == 7
    assert int(fila["filas_origen"]) == 3
