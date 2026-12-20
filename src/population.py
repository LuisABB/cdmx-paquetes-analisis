"""Evolución poblacional: Censo 2010–2020 por alcaldía y CONAPO 2010–2030."""

from __future__ import annotations

import pandas as pd


def resumen_censo_alcaldias(poblacion: pd.DataFrame) -> pd.DataFrame:
    """Tabla ordenada de población, densidad y crecimiento 2010–2020."""
    cols = [
        "cve_alcaldia",
        "alcaldia",
        "poblacion_censo_2010",
        "poblacion_censo_2020",
        "area_km2",
        "densidad_2020_hab_km2",
        "cambio_2010_2020",
        "cambio_pct_2010_2020",
        "tasa_crec_anual_pct_2010_2020",
        "mujeres_2020",
        "hombres_2020",
    ]
    out = poblacion[cols].copy()
    out["pct_mujeres_2020"] = out["mujeres_2020"] / out["poblacion_censo_2020"] * 100
    return out.sort_values("poblacion_censo_2020", ascending=False).reset_index(drop=True)


def serie_conapo_entidad(indicadores: pd.DataFrame) -> pd.DataFrame:
    """Serie anual CONAPO de población e indicadores clave de CDMX."""
    cols = [
        "ANIO",
        "POB_MIT_AÑO",
        "NAC",
        "DEF",
        "CRE_NAT",
        "CRE_SOC",
        "CRE_TOT",
        "MIG_NET_EST",
        "MIG_NET_INT",
        "T_CRE_NAT",
        "T_CRE_SOC",
        "T_CRE_TOT",
        "EDAD_MED",
        "TGF",
        "POB_65_MAS",
        "RAZ_DEP",
    ]
    presentes = [c for c in cols if c in indicadores.columns]
    out = indicadores[presentes].copy()
    out = out.rename(columns={"POB_MIT_AÑO": "pob_mitad_anio"})
    return out.sort_values("ANIO").reset_index(drop=True)


def piramide_grupos(edad_sexo: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Agrega la proyección por edad simple a grupos quinquenales."""
    corte = edad_sexo.loc[edad_sexo["ANIO"] == anio].copy()
    if corte.empty:
        raise ValueError(f"No hay proyección CONAPO para {anio}.")
    corte["grupo"] = pd.cut(
        corte["EDAD"],
        bins=list(range(0, 90, 5)) + [200],
        right=False,
        labels=[f"{i:02d}-{i+4:02d}" for i in range(0, 85, 5)] + ["85+"],
    )
    tabla = (
        corte.pivot_table(
            index="grupo",
            columns="SEXO",
            values="POBLACION",
            aggfunc="sum",
            observed=False,
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )
    tabla["total"] = tabla.get("Hombres", 0) + tabla.get("Mujeres", 0)
    tabla["anio"] = anio
    return tabla


def integrar_proyeccion_municipal(df_mun: pd.DataFrame) -> pd.DataFrame:
    """Filtra CONAPO municipal a las 16 alcaldías de CDMX y suma sexo/edad."""
    out = df_mun.copy()
    out.columns = [c.strip().lower() for c in out.columns]
    if "cvegeo" in out.columns:
        out["cvegeo"] = out["cvegeo"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(5)
        cdmx = out[out["cvegeo"].str.startswith("09")].copy()
        cdmx["cve_alcaldia"] = cdmx["cvegeo"].str[-3:]
    elif {"cve_ent", "cve_mun"}.issubset(out.columns):
        out["cve_ent"] = out["cve_ent"].astype(str).str.zfill(2)
        out["cve_mun"] = out["cve_mun"].astype(str).str.zfill(3)
        cdmx = out[out["cve_ent"] == "09"].copy()
        cdmx["cve_alcaldia"] = cdmx["cve_mun"]
    else:
        raise ValueError(
            "El archivo municipal CONAPO no trae cvegeo ni cve_ent/cve_mun."
        )

    col_anio = "ano" if "ano" in cdmx.columns else "anio"
    col_pob = "pob_total" if "pob_total" in cdmx.columns else None
    if col_pob is None:
        raise ValueError("El archivo municipal CONAPO no trae pob_total.")
    cdmx[col_anio] = pd.to_numeric(cdmx[col_anio], errors="coerce")
    cdmx[col_pob] = pd.to_numeric(cdmx[col_pob], errors="coerce")
    nombre = "nom_mun" if "nom_mun" in cdmx.columns else None
    agg = (
        cdmx.groupby(["cve_alcaldia", col_anio], as_index=False)[col_pob]
        .sum()
        .rename(columns={col_anio: "anio", col_pob: "poblacion"})
    )
    if nombre:
        nombres = (
            cdmx.groupby("cve_alcaldia", as_index=False)[nombre]
            .first()
            .rename(columns={nombre: "alcaldia"})
        )
        agg = agg.merge(nombres, on="cve_alcaldia", how="left")
    return agg.sort_values(["cve_alcaldia", "anio"]).reset_index(drop=True)
