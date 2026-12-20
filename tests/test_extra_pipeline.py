"""Pruebas de integración de extras y del pipeline completo."""

from pathlib import Path

import pandas as pd

from src.config import CHARTS_DIR, REPORT_PATH, TABLES_DIR
from src.extra import resumir_afluencia_metro, resumir_afluencia_metrobus
from src.pipeline import ejecutar
from src.population import integrar_proyeccion_municipal


def test_resumen_metro_y_metrobus_sintetico():
    metro = pd.DataFrame(
        {
            "fecha": ["2024-01-01", "2024-01-01", "2024-01-02"],
            "linea": ["1", "1", "2"],
            "estacion": ["Pino Suárez", "Isabel la Católica", "Zócalo"],
            "afluencia": [10, 5, 7],
        }
    )
    tablas = resumir_afluencia_metro(metro)
    assert int(tablas["metro_por_anio"]["afluencia"].sum()) == 22
    mb = pd.DataFrame(
        {
            "fecha": ["2024-01-01", "2024-01-02"],
            "linea": ["1", "1"],
            "afluencia": [100, 50],
        }
    )
    tablas_mb = resumir_afluencia_metrobus(mb)
    assert int(tablas_mb["metrobus_por_linea"]["afluencia"].iloc[0]) == 150


def test_conapo_municipal_filtra_cdmx():
    df = pd.DataFrame(
        {
            "CVEGEO": ["09002", "09002", "15001"],
            "NOM_MUN": ["Azcapotzalco", "Azcapotzalco", "Toluca"],
            "ANO": [2026, 2026, 2026],
            "POB_TOTAL": [100, 50, 999],
        }
    )
    out = integrar_proyeccion_municipal(df)
    assert len(out) == 1
    assert out.iloc[0]["cve_alcaldia"] == "002"
    assert int(out.iloc[0]["poblacion"]) == 150


def test_pipeline_completo_genera_salidas():
    resumen = ejecutar()
    assert resumen["chequeos_ok"] is True
    assert REPORT_PATH.exists()
    texto = REPORT_PATH.read_text(encoding="utf-8")
    assert "Índice Compuesto de Oportunidad" in texto
    assert "fuentes oficiales" in texto.lower() or "únicamente" in texto
    assert (TABLES_DIR / "ranking_alcaldias_escenarios.csv").exists()
    assert (TABLES_DIR / "top30_colonias_por_escenario.csv").exists()
    ranking = pd.read_csv(TABLES_DIR / "ranking_alcaldias_escenarios.csv")
    assert len(ranking) == 16
    top = pd.read_csv(TABLES_DIR / "top30_colonias_por_escenario.csv")
    assert set(top["escenario"]) == {
        "Balanceado",
        "Enfoque Comercio/Digital",
        "Enfoque Densidad/Población",
    }
    assert (top.groupby("escenario").size() == 30).all()
    pngs = list(Path(CHARTS_DIR).glob("*.png"))
    assert len(pngs) >= 10
