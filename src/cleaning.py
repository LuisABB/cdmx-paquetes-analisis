"""Limpieza y normalización de los datasets oficiales."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.config import CP_CDMX_MAX, CP_CDMX_MIN, SISTEMA_CORTO


def normalizar_codigo_postal(valor) -> str | pd.NA:
    """Convierte un CP a texto de 5 dígitos con ceros a la izquierda.

    Acepta enteros, flotantes tipo 6000.0 y textos. Devuelve NA si no hay dígitos.
    """
    if pd.isna(valor):
        return pd.NA
    texto = str(valor).strip()
    if texto.endswith(".0"):
        texto = texto[:-2]
    digitos = re.sub(r"\D", "", texto)
    if not digitos:
        return pd.NA
    if len(digitos) > 5:
        return pd.NA
    return digitos.zfill(5)


def cp_en_rango_cdmx(cp5: str | pd.NA) -> bool:
    """Indica si el CP normalizado cae en el rango habitual de CDMX."""
    if pd.isna(cp5):
        return False
    try:
        n = int(cp5)
    except (TypeError, ValueError):
        return False
    return CP_CDMX_MIN <= n <= CP_CDMX_MAX


def _a_numerico(serie: pd.Series) -> pd.Series:
    """Convierte a número; 'ND' y vacíos quedan como NA."""
    limpia = serie.replace({"ND": np.nan, "nd": np.nan, "": np.nan, "NA": np.nan})
    return pd.to_numeric(limpia, errors="coerce")


def limpiar_denue_alcaldia(df: pd.DataFrame) -> pd.DataFrame:
    """Tipos y claves de alcaldía del resumen DENUE."""
    out = df.copy()
    out["cve_alcaldia"] = out["cve_alcaldia"].astype(str).str.zfill(3)
    out["alcaldia"] = out["alcaldia"].astype(str).str.strip()
    numericas = [
        "unidades_economicas_total",
        "unidades_fijas",
        "comercio_total_43_46",
        "comercio_mayor_43",
        "comercio_menor_46",
        "comercio_menor_46_fijo",
        "mensajeria_paqueteria_492",
        "servicios_postales_491110",
        "unidades_con_sitio_web",
        "comercio_menor_46_con_sitio_web",
        "pct_con_sitio_web",
    ]
    for col in numericas:
        out[col] = _a_numerico(out[col])
    return out.sort_values("cve_alcaldia").reset_index(drop=True)


def limpiar_denue_asentamiento(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normaliza CP, agrupa duplicados (p. ej. 6000 y 06000) y audita CP raros.

    Devuelve (tabla agrupada, bitácora de CP problemáticos).
    """
    out = df.copy()
    out["cve_alcaldia"] = out["cve_alcaldia"].astype(str).str.zfill(3)
    out["alcaldia"] = out["alcaldia"].astype(str).str.strip()
    out["tipo_asentamiento"] = out["tipo_asentamiento"].astype(str).str.strip()
    out["asentamiento"] = out["asentamiento"].astype(str).str.strip()
    out["codigo_postal_original"] = out["codigo_postal"].astype(str).str.strip()
    out["codigo_postal"] = out["codigo_postal_original"].map(normalizar_codigo_postal)

    for col in [
        "unidades_total",
        "comercio_menor_46",
        "comercio_mayor_43",
        "mensajeria_paqueteria_492",
    ]:
        out[col] = _a_numerico(out[col]).fillna(0).astype(int)

    problemas = out.loc[
        out["codigo_postal"].isna() | ~out["codigo_postal"].map(cp_en_rango_cdmx)
    ].copy()
    problemas["motivo"] = np.where(
        problemas["codigo_postal"].isna(),
        "CP no normalizable",
        "CP fuera del rango 01000-16999 de CDMX",
    )

    claves = [
        "cve_alcaldia",
        "alcaldia",
        "tipo_asentamiento",
        "asentamiento",
        "codigo_postal",
    ]
    agrupado = (
        out.dropna(subset=["codigo_postal"])
        .groupby(claves, as_index=False, dropna=False)
        .agg(
            unidades_total=("unidades_total", "sum"),
            comercio_menor_46=("comercio_menor_46", "sum"),
            comercio_mayor_43=("comercio_mayor_43", "sum"),
            mensajeria_paqueteria_492=("mensajeria_paqueteria_492", "sum"),
            filas_origen=("unidades_total", "size"),
            cp_originales=("codigo_postal_original", lambda s: "|".join(sorted(set(s)))),
        )
    )
    agrupado["cp_en_rango_cdmx"] = agrupado["codigo_postal"].map(cp_en_rango_cdmx)
    return agrupado.reset_index(drop=True), problemas.reset_index(drop=True)


def limpiar_poblacion_alcaldia(df: pd.DataFrame) -> pd.DataFrame:
    """Tipos del cruce Censo 2010/2020 + área MG 2020."""
    out = df.copy()
    out["cve_alcaldia"] = out["cve_alcaldia"].astype(str).str.zfill(3)
    out["alcaldia"] = out["alcaldia"].astype(str).str.strip()
    for col in out.columns:
        if col not in {"cve_alcaldia", "alcaldia"}:
            out[col] = _a_numerico(out[col])
    return out.sort_values("cve_alcaldia").reset_index(drop=True)


def limpiar_conapo_indicadores(df: pd.DataFrame) -> pd.DataFrame:
    """Indicadores demográficos CONAPO; 'ND' pasa a nulo."""
    out = df.copy()
    out.columns = ["ANIO" if c in {"AÑO", "ANO"} else c for c in out.columns]
    out["ANIO"] = _a_numerico(out["ANIO"]).astype("Int64")
    for col in out.columns:
        if col not in {"ENTIDAD", "ANIO"}:
            if col in {"RENGLON", "CVE_GEO"}:
                out[col] = _a_numerico(out[col])
            else:
                out[col] = _a_numerico(out[col])
    return out.sort_values("ANIO").reset_index(drop=True)


def limpiar_conapo_edad_sexo(df: pd.DataFrame) -> pd.DataFrame:
    """Proyecciones CONAPO por edad y sexo."""
    out = df.copy()
    out.columns = ["ANIO" if c in {"AÑO", "ANO"} else c for c in out.columns]
    out["ANIO"] = _a_numerico(out["ANIO"]).astype(int)
    out["EDAD"] = _a_numerico(out["EDAD"]).astype(int)
    out["POBLACION"] = _a_numerico(out["POBLACION"])
    out["SEXO"] = out["SEXO"].astype(str).str.strip()
    return out


def limpiar_conapo_cambio(df: pd.DataFrame) -> pd.DataFrame:
    """Cambio anual y diario promedio CONAPO 2020–2030."""
    out = df.copy()
    for col in [
        "pob_mitad_anio_inicio",
        "pob_mitad_anio_fin",
        "cambio_anual",
        "dias",
        "cambio_promedio_diario",
    ]:
        out[col] = _a_numerico(out[col])
    out["anio_inicio"] = out["periodo"].str.extract(r"(20\d{2})").astype(int)
    out["anio_fin"] = out["periodo"].str.extract(r"20\d{2}.*? (20\d{2})").astype(int)
    return out


def limpiar_etup_mensual(df: pd.DataFrame) -> pd.DataFrame:
    """Serie mensual ETUP: recorta espacios y arma fecha."""
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].astype(str).str.strip()
    out["ANIO"] = _a_numerico(out["ANIO"]).astype(int)
    out["ID_MES"] = _a_numerico(out["ID_MES"]).astype(int)
    out["VALOR"] = _a_numerico(out["VALOR"])
    out["sistema"] = out["TRANSPORTE"].map(SISTEMA_CORTO).fillna(out["TRANSPORTE"])
    out["fecha"] = pd.to_datetime(
        dict(year=out["ANIO"], month=out["ID_MES"], day=1)
    )
    return out.sort_values(["fecha", "sistema"]).reset_index(drop=True)


def limpiar_etup_anual(df: pd.DataFrame) -> pd.DataFrame:
    """Pasajeros anuales ETUP por sistema."""
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].astype(str).str.strip()
    out["ANIO"] = _a_numerico(out["ANIO"]).astype(int)
    out["meses"] = _a_numerico(out["meses"]).astype(int)
    out["pasajeros_transportados"] = _a_numerico(out["pasajeros_transportados"])
    out["sistema"] = out["TRANSPORTE"].map(SISTEMA_CORTO).fillna(out["TRANSPORTE"])
    return out.sort_values(["ANIO", "sistema"]).reset_index(drop=True)


def limpiar_indicadores_publicados(df: pd.DataFrame) -> pd.DataFrame:
    """Cifras transcritas de boletines oficiales."""
    out = df.copy()
    out["valor"] = _a_numerico(out["valor"])
    return out
