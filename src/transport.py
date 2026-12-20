"""Tendencias de transporte público INEGI ETUP 2022–2025."""

from __future__ import annotations

import pandas as pd


def evolucion_mensual(etup: pd.DataFrame) -> pd.DataFrame:
    """Pasajeros mensuales por sistema y total CDMX."""
    mensual = (
        etup.groupby(["fecha", "ANIO", "ID_MES", "sistema"], as_index=False)["VALOR"]
        .sum()
        .rename(columns={"VALOR": "pasajeros"})
    )
    total = (
        mensual.groupby(["fecha", "ANIO", "ID_MES"], as_index=False)["pasajeros"]
        .sum()
        .assign(sistema="Total CDMX")
    )
    return pd.concat([mensual, total], ignore_index=True).sort_values(
        ["fecha", "sistema"]
    )


def participacion_anual(etup_anual: pd.DataFrame) -> pd.DataFrame:
    """Participación de cada sistema en el total anual (2025 es parcial: 3 meses)."""
    out = etup_anual.copy()
    totales = out.groupby("ANIO")["pasajeros_transportados"].transform("sum")
    out["participacion_pct"] = out["pasajeros_transportados"] / totales * 100
    out["nota"] = out.apply(
        lambda r: "Año parcial: enero–marzo" if r["meses"] < 12 else "Año completo",
        axis=1,
    )
    return out


def crecimiento_interanual(etup: pd.DataFrame) -> pd.DataFrame:
    """Crecimiento interanual mensual por sistema (mismo mes del año previo)."""
    mensual = (
        etup.groupby(["ANIO", "ID_MES", "sistema"], as_index=False)["VALOR"]
        .sum()
        .rename(columns={"VALOR": "pasajeros"})
    )
    prev = mensual.copy()
    prev["ANIO"] = prev["ANIO"] + 1
    prev = prev.rename(columns={"pasajeros": "pasajeros_anio_previo"})
    out = mensual.merge(prev, on=["ANIO", "ID_MES", "sistema"], how="left")
    out["crecimiento_ia_pct"] = (
        (out["pasajeros"] - out["pasajeros_anio_previo"])
        / out["pasajeros_anio_previo"]
        * 100
    )
    return out.sort_values(["ANIO", "ID_MES", "sistema"]).reset_index(drop=True)


def crecimiento_anual_comparable(etup: pd.DataFrame) -> pd.DataFrame:
    """Compara años usando solo meses disponibles en ambos (2025: ene–mar)."""
    filas = []
    sistemas = sorted(etup["sistema"].unique()) + ["Total CDMX"]
    for anio in sorted(etup["ANIO"].unique()):
        if anio == etup["ANIO"].min():
            continue
        meses = sorted(etup.loc[etup["ANIO"] == anio, "ID_MES"].unique())
        actual = etup[(etup["ANIO"] == anio) & (etup["ID_MES"].isin(meses))]
        previo = etup[(etup["ANIO"] == anio - 1) & (etup["ID_MES"].isin(meses))]
        for sistema in sistemas:
            if sistema == "Total CDMX":
                a = actual["VALOR"].sum()
                p = previo["VALOR"].sum()
            else:
                a = actual.loc[actual["sistema"] == sistema, "VALOR"].sum()
                p = previo.loc[previo["sistema"] == sistema, "VALOR"].sum()
            filas.append(
                {
                    "anio": anio,
                    "sistema": sistema,
                    "meses_comparados": len(meses),
                    "pasajeros": a,
                    "pasajeros_anio_previo": p,
                    "crecimiento_ia_pct": ((a - p) / p * 100) if p else pd.NA,
                    "nota": (
                        "Comparación enero–marzo"
                        if len(meses) < 12
                        else "Comparación año completo"
                    ),
                }
            )
    return pd.DataFrame(filas)


def estacionalidad(etup: pd.DataFrame) -> pd.DataFrame:
    """Índice estacional: promedio del mes / promedio mensual del mismo año, años completos."""
    completos = etup[etup["ANIO"].isin([2022, 2023, 2024])].copy()
    mensual = (
        completos.groupby(["ANIO", "ID_MES", "sistema"], as_index=False)["VALOR"]
        .sum()
        .rename(columns={"VALOR": "pasajeros"})
    )
    media_anual = mensual.groupby(["ANIO", "sistema"])["pasajeros"].transform("mean")
    mensual["indice_estacional"] = mensual["pasajeros"] / media_anual
    resumen = (
        mensual.groupby(["sistema", "ID_MES"], as_index=False)["indice_estacional"]
        .mean()
        .rename(columns={"indice_estacional": "indice_estacional_promedio"})
    )
    total = (
        completos.groupby(["ANIO", "ID_MES"], as_index=False)["VALOR"]
        .sum()
        .rename(columns={"VALOR": "pasajeros"})
    )
    total["sistema"] = "Total CDMX"
    media_t = total.groupby("ANIO")["pasajeros"].transform("mean")
    total["indice_estacional"] = total["pasajeros"] / media_t
    resumen_t = (
        total.groupby(["sistema", "ID_MES"], as_index=False)["indice_estacional"]
        .mean()
        .rename(columns={"indice_estacional": "indice_estacional_promedio"})
    )
    return pd.concat([resumen, resumen_t], ignore_index=True)
