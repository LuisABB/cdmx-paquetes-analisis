"""Auditoría de calidad: nulos, tipos, duplicados y outliers IQR / Z-score."""

from __future__ import annotations

import numpy as np
import pandas as pd


def resumen_nulos(df: pd.DataFrame, nombre: str) -> pd.DataFrame:
    """Cuenta nulos y porcentaje por columna."""
    n = len(df)
    filas = []
    for col in df.columns:
        nulos = int(df[col].isna().sum())
        filas.append(
            {
                "dataset": nombre,
                "columna": col,
                "n_filas": n,
                "n_nulos": nulos,
                "pct_nulos": round(100.0 * nulos / n, 4) if n else 0.0,
                "dtype": str(df[col].dtype),
            }
        )
    return pd.DataFrame(filas)


def detectar_outliers_iqr(serie: pd.Series, k: float = 1.5) -> pd.Series:
    """Marca outliers con la regla de Tukey (IQR)."""
    valores = pd.to_numeric(serie, errors="coerce")
    q1 = valores.quantile(0.25)
    q3 = valores.quantile(0.75)
    iqr = q3 - q1
    if pd.isna(iqr) or iqr == 0:
        return pd.Series(False, index=serie.index)
    bajo = q1 - k * iqr
    alto = q3 + k * iqr
    return (valores < bajo) | (valores > alto)


def detectar_outliers_zscore(serie: pd.Series, umbral: float = 3.0) -> pd.Series:
    """Marca outliers con |Z| > umbral. Con n pequeño el Z es solo descriptivo."""
    valores = pd.to_numeric(serie, errors="coerce")
    media = valores.mean()
    desv = valores.std(ddof=0)
    if pd.isna(desv) or desv == 0:
        return pd.Series(False, index=serie.index)
    z = (valores - media) / desv
    return z.abs() > umbral


def tabla_outliers(
    df: pd.DataFrame,
    columnas: list[str],
    id_cols: list[str],
    dataset: str,
) -> pd.DataFrame:
    """Lista observaciones marcadas por IQR o Z-score en cada columna numérica."""
    registros = []
    for col in columnas:
        if col not in df.columns:
            continue
        iqr_mask = detectar_outliers_iqr(df[col])
        z_mask = detectar_outliers_zscore(df[col])
        marcados = df.loc[iqr_mask | z_mask]
        for idx, fila in marcados.iterrows():
            rec = {c: fila[c] for c in id_cols if c in df.columns}
            rec.update(
                {
                    "dataset": dataset,
                    "columna": col,
                    "valor": fila[col],
                    "outlier_iqr": bool(iqr_mask.loc[idx]),
                    "outlier_zscore": bool(z_mask.loc[idx]),
                }
            )
            registros.append(rec)
    if not registros:
        return pd.DataFrame(
            columns=id_cols + ["dataset", "columna", "valor", "outlier_iqr", "outlier_zscore"]
        )
    return pd.DataFrame(registros)


def auditoria_cruzada_denue(
    alcaldia: pd.DataFrame, asentamiento: pd.DataFrame
) -> pd.DataFrame:
    """Compara totales DENUE por alcaldía contra la suma de asentamientos."""
    suma = (
        asentamiento.groupby(["cve_alcaldia", "alcaldia"], as_index=False)
        .agg(
            unidades_asentamientos=("unidades_total", "sum"),
            comercio_menor_asentamientos=("comercio_menor_46", "sum"),
            paqueteria_asentamientos=("mensajeria_paqueteria_492", "sum"),
        )
    )
    cruce = alcaldia.merge(suma, on=["cve_alcaldia", "alcaldia"], how="outer")
    cruce["diff_unidades"] = (
        cruce["unidades_economicas_total"] - cruce["unidades_asentamientos"]
    )
    cruce["diff_comercio_menor"] = (
        cruce["comercio_menor_46"] - cruce["comercio_menor_asentamientos"]
    )
    cruce["diff_paqueteria"] = (
        cruce["mensajeria_paqueteria_492"] - cruce["paqueteria_asentamientos"]
    )
    return cruce


def chequeos_estructurales(
    denue_alc: pd.DataFrame,
    denue_asent_crudo: pd.DataFrame,
    denue_asent_limpio: pd.DataFrame,
    poblacion: pd.DataFrame,
    etup_mensual: pd.DataFrame,
) -> pd.DataFrame:
    """Chequeos de integridad con umbrales documentados en las fuentes."""
    from src.config import (
        DENUE_TOTAL_ESPERADO,
        N_ALCALDIAS,
        N_FILAS_ASENTAMIENTO_CRUDAS,
    )

    pruebas = []

    def add(nombre: str, ok: bool, detalle: str) -> None:
        pruebas.append({"chequeo": nombre, "ok": bool(ok), "detalle": detalle})

    add(
        "16 alcaldias DENUE",
        denue_alc["cve_alcaldia"].nunique() == N_ALCALDIAS,
        f"n={denue_alc['cve_alcaldia'].nunique()}",
    )
    add(
        "16 alcaldias poblacion",
        poblacion["cve_alcaldia"].nunique() == N_ALCALDIAS,
        f"n={poblacion['cve_alcaldia'].nunique()}",
    )
    total_denue = int(denue_alc["unidades_economicas_total"].sum())
    add(
        "DENUE total 463740",
        total_denue == DENUE_TOTAL_ESPERADO,
        f"suma={total_denue}",
    )
    add(
        "filas asentamiento crudas 11992",
        len(denue_asent_crudo) == N_FILAS_ASENTAMIENTO_CRUDAS,
        f"n={len(denue_asent_crudo)}",
    )
    suma_asent = int(denue_asent_limpio["unidades_total"].sum())
    add(
        "suma asentamientos = total DENUE",
        suma_asent == total_denue,
        f"suma_asent={suma_asent}, total={total_denue}",
    )
    add(
        "CP de 5 digitos",
        denue_asent_limpio["codigo_postal"].astype(str).str.len().eq(5).all(),
        "todos los CP agrupados tienen 5 caracteres",
    )
    add(
        "ETUP 6 sistemas",
        etup_mensual["sistema"].nunique() == 6,
        f"sistemas={sorted(etup_mensual['sistema'].unique())}",
    )
    add(
        "claves alcaldia coinciden DENUE-poblacion",
        set(denue_alc["cve_alcaldia"]) == set(poblacion["cve_alcaldia"]),
        "interseccion de CVE",
    )
    return pd.DataFrame(pruebas)
