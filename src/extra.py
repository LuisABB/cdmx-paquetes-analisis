"""Integración opcional de afluencia Metro/Metrobús y CONAPO municipal."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import EXTRA_DIR
from src.io_utils import leer_csv
from src.population import integrar_proyeccion_municipal


def _primer_existente(candidatos: list[Path]) -> Path | None:
    for ruta in candidatos:
        if ruta.exists() and ruta.stat().st_size > 0:
            return ruta
    return None


def localizar_metro() -> Path | None:
    fijos = [
        EXTRA_DIR / "afluencia_metro_simple.csv",
        EXTRA_DIR / "afluenciastc_simple.csv",
    ]
    hallado = _primer_existente(fijos)
    if hallado:
        return hallado
    matches = sorted(EXTRA_DIR.glob("afluenciastc_simple*.csv"))
    return matches[-1] if matches else None


def localizar_metrobus() -> Path | None:
    fijos = [
        EXTRA_DIR / "afluencia_metrobus_simple.csv",
        EXTRA_DIR / "afluenciamb_simple.csv",
    ]
    hallado = _primer_existente(fijos)
    if hallado:
        return hallado
    matches = sorted(EXTRA_DIR.glob("afluenciamb_simple*.csv"))
    return matches[-1] if matches else None


def localizar_conapo_municipal() -> Path | None:
    return _primer_existente(
        [
            EXTRA_DIR / "pobproy_quinq1.csv",
            EXTRA_DIR / "conapo_proyecciones_municipales.csv",
        ]
    )


def _normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower() for c in out.columns]
    return out


def resumir_afluencia_metro(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Agrega afluencia diaria del Metro por estación, línea, mes y año."""
    datos = _normalizar_columnas(df)
    requeridas = {"fecha", "linea", "estacion", "afluencia"}
    if not requeridas.issubset(datos.columns):
        raise ValueError(
            f"Afluencia Metro: se esperaban columnas {sorted(requeridas)}; "
            f"llegaron {list(datos.columns)}"
        )
    datos["fecha"] = pd.to_datetime(datos["fecha"], errors="coerce")
    datos["afluencia"] = pd.to_numeric(datos["afluencia"], errors="coerce")
    datos = datos.dropna(subset=["fecha", "afluencia"])
    datos["anio"] = datos["fecha"].dt.year
    datos["mes"] = datos["fecha"].dt.month

    por_estacion = (
        datos.groupby(["linea", "estacion"], as_index=False)["afluencia"]
        .sum()
        .sort_values("afluencia", ascending=False)
    )
    por_linea_mes = (
        datos.groupby(["anio", "mes", "linea"], as_index=False)["afluencia"].sum()
    )
    por_anio = datos.groupby("anio", as_index=False)["afluencia"].sum()
    top_estaciones = por_estacion.head(30).reset_index(drop=True)
    return {
        "metro_por_estacion": por_estacion.reset_index(drop=True),
        "metro_top_estaciones": top_estaciones,
        "metro_por_linea_mes": por_linea_mes,
        "metro_por_anio": por_anio,
    }


def resumir_afluencia_metrobus(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Agrega afluencia diaria de Metrobús por línea, mes y año."""
    datos = _normalizar_columnas(df)
    col_afluencia = "afluencia" if "afluencia" in datos.columns else "afluencia_total"
    requeridas = {"fecha", "linea", col_afluencia}
    if not requeridas.issubset(datos.columns):
        raise ValueError(
            f"Afluencia Metrobús: se esperaban columnas fecha, linea y afluencia; "
            f"llegaron {list(datos.columns)}"
        )
    datos["fecha"] = pd.to_datetime(datos["fecha"], errors="coerce")
    datos[col_afluencia] = pd.to_numeric(datos[col_afluencia], errors="coerce")
    datos = datos.dropna(subset=["fecha", col_afluencia])
    datos["anio"] = datos["fecha"].dt.year
    datos["mes"] = datos["fecha"].dt.month
    por_linea = (
        datos.groupby("linea", as_index=False)[col_afluencia]
        .sum()
        .rename(columns={col_afluencia: "afluencia"})
        .sort_values("afluencia", ascending=False)
    )
    por_linea_mes = (
        datos.groupby(["anio", "mes", "linea"], as_index=False)[col_afluencia]
        .sum()
        .rename(columns={col_afluencia: "afluencia"})
    )
    por_anio = (
        datos.groupby("anio", as_index=False)[col_afluencia]
        .sum()
        .rename(columns={col_afluencia: "afluencia"})
    )
    return {
        "metrobus_por_linea": por_linea.reset_index(drop=True),
        "metrobus_por_linea_mes": por_linea_mes,
        "metrobus_por_anio": por_anio,
    }


def cargar_extras() -> dict:
    """Carga e integra los extras si el usuario ya los descargó."""
    resultado: dict = {
        "metro_disponible": False,
        "metrobus_disponible": False,
        "conapo_municipal_disponible": False,
        "tablas": {},
        "avisos": [],
    }

    ruta_metro = localizar_metro()
    if ruta_metro:
        try:
            tablas = resumir_afluencia_metro(leer_csv(ruta_metro))
            resultado["tablas"].update(tablas)
            resultado["metro_disponible"] = True
            resultado["avisos"].append(f"Metro integrado desde {ruta_metro.name}")
        except Exception as exc:  # noqa: BLE001 — el extra no debe tumbar el pipeline
            resultado["avisos"].append(f"No se pudo integrar Metro ({ruta_metro.name}): {exc}")

    ruta_mb = localizar_metrobus()
    if ruta_mb:
        try:
            tablas = resumir_afluencia_metrobus(leer_csv(ruta_mb))
            resultado["tablas"].update(tablas)
            resultado["metrobus_disponible"] = True
            resultado["avisos"].append(f"Metrobús integrado desde {ruta_mb.name}")
        except Exception as exc:  # noqa: BLE001
            resultado["avisos"].append(
                f"No se pudo integrar Metrobús ({ruta_mb.name}): {exc}"
            )

    ruta_mun = localizar_conapo_municipal()
    if ruta_mun:
        try:
            municipal = integrar_proyeccion_municipal(leer_csv(ruta_mun))
            resultado["tablas"]["conapo_municipal_cdmx"] = municipal
            reciente = municipal["anio"].max()
            snap = municipal.loc[municipal["anio"] == reciente].copy()
            resultado["tablas"]["conapo_municipal_cdmx_ultimo_anio"] = snap
            resultado["conapo_municipal_disponible"] = True
            resultado["avisos"].append(
                f"CONAPO municipal integrado desde {ruta_mun.name} (último año {int(reciente)})"
            )
        except Exception as exc:  # noqa: BLE001
            resultado["avisos"].append(
                f"No se pudo integrar CONAPO municipal ({ruta_mun.name}): {exc}"
            )

    if not any(
        [
            resultado["metro_disponible"],
            resultado["metrobus_disponible"],
            resultado["conapo_municipal_disponible"],
        ]
    ):
        resultado["avisos"].append(
            "No hay archivos extra en data/extra/. El pipeline corre solo con los datos incluidos."
        )
    return resultado
