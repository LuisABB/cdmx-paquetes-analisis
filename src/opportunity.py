"""Índice Compuesto de Oportunidad y análisis de sensibilidad por escenarios."""

from __future__ import annotations

import pandas as pd

from src.config import ESCENARIOS_ALCALDIA, ESCENARIOS_COLONIA, MIN_UNIDADES_COLONIA
from src.features import minmax


def _validar_pesos(escenarios: dict) -> None:
    for clave, cfg in escenarios.items():
        total = sum(peso for peso, _signo in cfg["pesos"].values())
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"Los pesos de {clave} suman {total}, no 1.")


def calcular_indice(
    df: pd.DataFrame,
    pesos: dict[str, tuple[float, int]],
    prefijo: str,
) -> pd.DataFrame:
    """Índice 0–100: suma ponderada de variables Min-Max, con signo de competencia."""
    out = df.copy()
    score = pd.Series(0.0, index=out.index)
    for col, (peso, signo) in pesos.items():
        if col not in out.columns:
            raise KeyError(f"Falta la variable {col} para el índice {prefijo}.")
        escalada = minmax(out[col])
        if signo < 0:
            escalada = 1.0 - escalada
        out[f"{prefijo}__{col}"] = escalada
        score = score + peso * escalada
    out[f"{prefijo}_score"] = (score * 100).round(4)
    out[f"{prefijo}_rank"] = out[f"{prefijo}_score"].rank(ascending=False, method="min").astype(int)
    return out


def ranking_alcaldias(features: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ranking de las 16 alcaldías bajo los tres escenarios."""
    _validar_pesos(ESCENARIOS_ALCALDIA)
    base = features.copy()
    detalle = base[
        [
            "cve_alcaldia",
            "alcaldia",
            "unidades_economicas_total",
            "comercio_menor_46",
            "mensajeria_paqueteria_492",
            "pct_con_sitio_web",
            "densidad_comercial_km2",
            "densidad_2020_hab_km2",
            "poblacion_censo_2020",
            "tasa_crec_anual_pct_2010_2020",
            "paqueterias_por_10k_hab",
            "paqueterias_por_1000_comercio_menor",
        ]
    ].copy()
    sensibilidad = detalle[["cve_alcaldia", "alcaldia"]].copy()
    for clave, cfg in ESCENARIOS_ALCALDIA.items():
        calc = calcular_indice(base, cfg["pesos"], clave)
        detalle[f"score_{clave}"] = calc[f"{clave}_score"]
        detalle[f"rank_{clave}"] = calc[f"{clave}_rank"]
        sensibilidad[f"score_{clave}"] = calc[f"{clave}_score"]
        sensibilidad[f"rank_{clave}"] = calc[f"{clave}_rank"]
    detalle = detalle.sort_values("rank_balanceado").reset_index(drop=True)
    sensibilidad["rango_max"] = sensibilidad[
        ["rank_balanceado", "rank_comercio_digital", "rank_densidad_poblacion"]
    ].max(axis=1)
    sensibilidad["rango_min"] = sensibilidad[
        ["rank_balanceado", "rank_comercio_digital", "rank_densidad_poblacion"]
    ].min(axis=1)
    sensibilidad["amplitud_rank"] = sensibilidad["rango_max"] - sensibilidad["rango_min"]
    sensibilidad = sensibilidad.sort_values("rank_balanceado").reset_index(drop=True)
    return detalle, sensibilidad


def ranking_colonias(
    features_colonia: pd.DataFrame, top_n: int = 30
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Top N colonias/asentamientos + CP bajo los tres escenarios.

    Solo entran filas con al menos MIN_UNIDADES_COLONIA unidades DENUE, para
    evitar que un local aislado distorsione el ranking.
    """
    _validar_pesos(ESCENARIOS_COLONIA)
    universo = features_colonia.loc[
        features_colonia["unidades_total"] >= MIN_UNIDADES_COLONIA
    ].copy()
    if universo.empty:
        raise ValueError("No hay colonias con suficientes unidades para el ranking.")

    scored = universo.copy()
    for clave, cfg in ESCENARIOS_COLONIA.items():
        calc = calcular_indice(universo, cfg["pesos"], clave)
        scored[f"score_{clave}"] = calc[f"{clave}_score"].to_numpy()
        scored[f"rank_{clave}"] = calc[f"{clave}_rank"].to_numpy()

    cols = [
        "cve_alcaldia",
        "alcaldia",
        "tipo_asentamiento",
        "asentamiento",
        "codigo_postal",
        "etiqueta",
        "unidades_total",
        "comercio_menor_46",
        "comercio_mayor_43",
        "mensajeria_paqueteria_492",
        "pct_con_sitio_web_alcaldia",
        "densidad_2020_hab_km2",
        "poblacion_censo_2020",
        "tasa_crec_anual_pct_2010_2020",
        "paqueterias_por_1000_comercio_menor",
        "participacion_comercio_alcaldia",
        "score_balanceado",
        "rank_balanceado",
        "score_comercio_digital",
        "rank_comercio_digital",
        "score_densidad_poblacion",
        "rank_densidad_poblacion",
    ]
    ranking_completo = scored[cols].sort_values("rank_balanceado").reset_index(drop=True)

    tops = []
    for clave in ESCENARIOS_COLONIA:
        top = ranking_completo.nsmallest(top_n, f"rank_{clave}").copy()
        top["escenario"] = ESCENARIOS_COLONIA[clave]["etiqueta"]
        top["rank_escenario"] = top[f"rank_{clave}"]
        top["score_escenario"] = top[f"score_{clave}"]
        tops.append(top)
    top_por_escenario = pd.concat(tops, ignore_index=True)
    return ranking_completo, top_por_escenario
