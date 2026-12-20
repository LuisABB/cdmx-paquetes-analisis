"""Ingeniería de variables, transformaciones log y escalados."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler


def minmax(serie: pd.Series) -> pd.Series:
    """Escala Min-Max a [0, 1]. Si no hay variación, devuelve 0.5."""
    valores = pd.to_numeric(serie, errors="coerce").astype(float)
    minimo, maximo = valores.min(), valores.max()
    if pd.isna(minimo) or pd.isna(maximo) or maximo == minimo:
        return pd.Series(0.5, index=serie.index)
    return (valores - minimo) / (maximo - minimo)


def zscore(serie: pd.Series) -> pd.Series:
    """Z-score poblacional. Si no hay variación, devuelve 0."""
    valores = pd.to_numeric(serie, errors="coerce").astype(float)
    desv = valores.std(ddof=0)
    if pd.isna(desv) or desv == 0:
        return pd.Series(0.0, index=serie.index)
    return (valores - valores.mean()) / desv


def robust_scale(serie: pd.Series) -> pd.Series:
    """Escalado robusto (mediana / IQR)."""
    valores = pd.to_numeric(serie, errors="coerce").astype(float)
    mediana = valores.median()
    iqr = valores.quantile(0.75) - valores.quantile(0.25)
    if pd.isna(iqr) or iqr == 0:
        return pd.Series(0.0, index=serie.index)
    return (valores - mediana) / iqr


def construir_features_alcaldia(
    denue: pd.DataFrame, poblacion: pd.DataFrame
) -> pd.DataFrame:
    """Une DENUE y población; calcula densidades, competencia y logs."""
    df = denue.merge(
        poblacion.drop(columns=["alcaldia"]),
        on="cve_alcaldia",
        how="inner",
        validate="one_to_one",
    )
    df["densidad_comercial_km2"] = df["unidades_economicas_total"] / df["area_km2"]
    df["comercio_menor_por_km2"] = df["comercio_menor_46"] / df["area_km2"]
    df["comercio_menor_por_10k_hab"] = (
        df["comercio_menor_46"] / df["poblacion_censo_2020"] * 10_000
    )
    df["paqueterias_por_10k_hab"] = (
        df["mensajeria_paqueteria_492"] / df["poblacion_censo_2020"] * 10_000
    )
    df["paqueterias_por_1000_comercio_menor"] = np.where(
        df["comercio_menor_46"] > 0,
        df["mensajeria_paqueteria_492"] / df["comercio_menor_46"] * 1_000,
        np.nan,
    )
    df["pct_comercio_menor_con_web"] = np.where(
        df["comercio_menor_46"] > 0,
        df["comercio_menor_46_con_sitio_web"] / df["comercio_menor_46"] * 100,
        np.nan,
    )
    df["log_unidades"] = np.log1p(df["unidades_economicas_total"])
    df["log_comercio_menor"] = np.log1p(df["comercio_menor_46"])
    df["log_poblacion"] = np.log1p(df["poblacion_censo_2020"])
    df["log_densidad_comercial"] = np.log1p(df["densidad_comercial_km2"])

    cols_escala = [
        "densidad_comercial_km2",
        "comercio_menor_46",
        "pct_con_sitio_web",
        "densidad_2020_hab_km2",
        "poblacion_censo_2020",
        "tasa_crec_anual_pct_2010_2020",
        "paqueterias_por_10k_hab",
        "paqueterias_por_1000_comercio_menor",
        "log_unidades",
        "log_comercio_menor",
    ]
    for col in cols_escala:
        df[f"{col}_minmax"] = minmax(df[col])
        df[f"{col}_z"] = zscore(df[col])
        df[f"{col}_robust"] = robust_scale(df[col])
    return df.sort_values("cve_alcaldia").reset_index(drop=True)


def agregar_colonia_cp(asentamientos: pd.DataFrame) -> pd.DataFrame:
    """Suma tipos de asentamiento para dejar una fila por alcaldía + colonia + CP."""
    agrupado = (
        asentamientos.groupby(
            ["cve_alcaldia", "alcaldia", "asentamiento", "codigo_postal"],
            as_index=False,
        )
        .agg(
            unidades_total=("unidades_total", "sum"),
            comercio_menor_46=("comercio_menor_46", "sum"),
            comercio_mayor_43=("comercio_mayor_43", "sum"),
            mensajeria_paqueteria_492=("mensajeria_paqueteria_492", "sum"),
            tipos_asentamiento=(
                "tipo_asentamiento",
                lambda s: "|".join(sorted(set(s.astype(str)))),
            ),
            n_tipos=("tipo_asentamiento", "nunique"),
        )
    )
    agrupado["tipo_asentamiento"] = agrupado["tipos_asentamiento"]
    return agrupado


def construir_features_colonia(
    asentamientos: pd.DataFrame, alcaldias: pd.DataFrame
) -> pd.DataFrame:
    """Variables de colonia/asentamiento + contexto de su alcaldía.

    El DENUE resumido por asentamiento no trae sitio web; se usa el % de la
    alcaldía como proxy documentado. Tampoco hay población por colonia.
    """
    ctx = alcaldias[
        [
            "cve_alcaldia",
            "pct_con_sitio_web",
            "densidad_2020_hab_km2",
            "poblacion_censo_2020",
            "tasa_crec_anual_pct_2010_2020",
            "area_km2",
            "comercio_menor_46",
            "densidad_comercial_km2",
        ]
    ].rename(
        columns={
            "pct_con_sitio_web": "pct_con_sitio_web_alcaldia",
            "comercio_menor_46": "comercio_menor_alcaldia",
        }
    )
    df = asentamientos.merge(ctx, on="cve_alcaldia", how="left", validate="many_to_one")
    df["log_unidades_total"] = np.log1p(df["unidades_total"])
    df["log_comercio_menor_46"] = np.log1p(df["comercio_menor_46"])
    df["paqueterias_por_1000_comercio_menor"] = np.where(
        df["comercio_menor_46"] > 0,
        df["mensajeria_paqueteria_492"] / df["comercio_menor_46"] * 1_000,
        0.0,
    )
    df["participacion_comercio_alcaldia"] = np.where(
        df["comercio_menor_alcaldia"] > 0,
        df["comercio_menor_46"] / df["comercio_menor_alcaldia"],
        0.0,
    )
    df["etiqueta"] = (
        df["asentamiento"]
        + " ("
        + df["tipo_asentamiento"].str.title()
        + ", CP "
        + df["codigo_postal"].astype(str)
        + ", "
        + df["alcaldia"]
        + ")"
    )
    return df


def matriz_escalada(df: pd.DataFrame, columnas: list[str], metodo: str = "z") -> np.ndarray:
    """Devuelve una matriz numpy escalada para clustering / PCA."""
    X = df[columnas].astype(float).to_numpy()
    if metodo == "minmax":
        scaler = MinMaxScaler()
    elif metodo == "robust":
        scaler = RobustScaler()
    else:
        scaler = StandardScaler()
    return scaler.fit_transform(X)
