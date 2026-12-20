"""Pruebas de variables, pesos e índice de oportunidad."""

import pandas as pd

from src.config import ESCENARIOS_ALCALDIA, ESCENARIOS_COLONIA, FILES
from src.features import agregar_colonia_cp, construir_features_alcaldia, minmax
from src.io_utils import leer_csv
from src.cleaning import limpiar_denue_alcaldia, limpiar_poblacion_alcaldia
from src.opportunity import ranking_alcaldias


def test_pesos_suman_uno():
    for escenarios in (ESCENARIOS_ALCALDIA, ESCENARIOS_COLONIA):
        for cfg in escenarios.values():
            total = sum(p for p, _s in cfg["pesos"].values())
            assert abs(total - 1.0) < 1e-9


def test_minmax_constante():
    s = pd.Series([5.0, 5.0, 5.0])
    assert (minmax(s) == 0.5).all()


def test_features_y_ranking_alcaldias_reales():
    denue = limpiar_denue_alcaldia(
        leer_csv(FILES["denue_alcaldia"], dtype={"cve_alcaldia": str})
    )
    pob = limpiar_poblacion_alcaldia(
        leer_csv(FILES["poblacion_alcaldia"], dtype={"cve_alcaldia": str})
    )
    feat = construir_features_alcaldia(denue, pob)
    assert len(feat) == 16
    assert int(feat["unidades_economicas_total"].sum()) == 463_740
    assert (feat["densidad_comercial_km2"] > 0).all()
    ranking, sens = ranking_alcaldias(feat)
    assert set(ranking["rank_balanceado"]) == set(range(1, 17))
    assert ranking["score_balanceado"].between(0, 100).all()
    assert len(sens) == 16


def test_agregar_colonia_suma_tipos():
    df = pd.DataFrame(
        {
            "cve_alcaldia": ["015", "015"],
            "alcaldia": ["Cuauhtémoc", "Cuauhtémoc"],
            "tipo_asentamiento": ["COLONIA", "BARRIO"],
            "asentamiento": ["CENTRO", "CENTRO"],
            "codigo_postal": ["06000", "06000"],
            "unidades_total": [10, 3],
            "comercio_menor_46": [4, 1],
            "comercio_mayor_43": [1, 0],
            "mensajeria_paqueteria_492": [1, 0],
        }
    )
    out = agregar_colonia_cp(df)
    assert len(out) == 1
    assert int(out.iloc[0]["unidades_total"]) == 13
    assert "BARRIO" in out.iloc[0]["tipos_asentamiento"]
