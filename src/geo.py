"""Capas geográficas oficiales para el mapa del dashboard."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import (
    DASHBOARD_GEO_DIR,
    FILES,
    GEO_LAT_MAX,
    GEO_LAT_MIN,
    GEO_LON_MAX,
    GEO_LON_MIN,
    GEOJSON_DASHBOARD,
)
from src.io_utils import leer_csv


def _coord_valida(lat: Any, lon: Any) -> bool:
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return False
    if pd.isna(lat_f) or pd.isna(lon_f):
        return False
    return GEO_LAT_MIN <= lat_f <= GEO_LAT_MAX and GEO_LON_MIN <= lon_f <= GEO_LON_MAX


def cargar_coords_colonias() -> pd.DataFrame:
    """Lee medianas DENUE por alcaldía + asentamiento + CP."""
    df = leer_csv(
        FILES["geo_coords_colonias"],
        dtype={"cve_alcaldia": str, "codigo_postal": str, "asentamiento": str},
    )
    df["cve_alcaldia"] = df["cve_alcaldia"].astype(str).str.zfill(3)
    df["asentamiento"] = df["asentamiento"].astype(str).str.strip()
    df["codigo_postal"] = df["codigo_postal"].fillna("").astype(str).str.strip()
    df["codigo_postal"] = df["codigo_postal"].map(
        lambda v: v.zfill(5) if v and v.lower() != "nan" else ""
    )
    df["latitud"] = pd.to_numeric(df["latitud"], errors="coerce")
    df["longitud"] = pd.to_numeric(df["longitud"], errors="coerce")
    return df


def indice_coords(coords: pd.DataFrame) -> dict[tuple[str, str, str], tuple[float, float]]:
    """Índice (cve, asentamiento, cp) -> (lat, lon) solo con coordenadas válidas."""
    indice: dict[tuple[str, str, str], tuple[float, float]] = {}
    for fila in coords.itertuples(index=False):
        if not fila.codigo_postal:
            continue
        if not _coord_valida(fila.latitud, fila.longitud):
            continue
        clave = (str(fila.cve_alcaldia), str(fila.asentamiento), str(fila.codigo_postal))
        indice[clave] = (float(fila.latitud), float(fila.longitud))
    return indice


def asignar_coords_colonia(
    fila: dict[str, Any], indice: dict[tuple[str, str, str], tuple[float, float]]
) -> dict[str, Any]:
    """Agrega latitud/longitud reales; si no hay cruce válido, deja null."""
    clave = (
        str(fila.get("cve_alcaldia", "")).zfill(3),
        str(fila.get("asentamiento", "")).strip(),
        str(fila.get("codigo_postal", "")).zfill(5),
    )
    punto = indice.get(clave)
    if punto is None:
        fila["latitud"] = None
        fila["longitud"] = None
        fila["tiene_coordenadas"] = False
        return fila
    fila["latitud"] = punto[0]
    fila["longitud"] = punto[1]
    fila["tiene_coordenadas"] = True
    return fila


def copiar_geojson_dashboard(destino: Path | None = None) -> Path:
    """Copia los GeoJSON de alcaldías, Metro y Metrobús al tablero."""
    carpeta = Path(destino) if destino is not None else DASHBOARD_GEO_DIR
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre in GEOJSON_DASHBOARD:
        origen = FILES[
            {
                "cdmx_alcaldias.geojson": "geo_alcaldias",
                "cdmx_metro_lineas.geojson": "geo_metro",
                "cdmx_metrobus_lineas.geojson": "geo_metrobus",
                "cdmx_metro_estaciones.geojson": "geo_metro_estaciones",
                "cdmx_metrobus_estaciones.geojson": "geo_metrobus_estaciones",
                "cdmx_competencia_5_redes.geojson": "geo_competencia",
            }[nombre]
        ]
        shutil.copy2(origen, carpeta / nombre)
    fuentes = FILES["geo_sources"]
    if fuentes.exists():
        shutil.copy2(fuentes, carpeta / "geo_sources.json")
    return carpeta


def resumen_geo() -> dict[str, Any]:
    """Metadatos geográficos para el JSON del dashboard."""
    fuentes = json.loads(Path(FILES["geo_sources"]).read_text(encoding="utf-8"))
    alcaldias = json.loads(Path(FILES["geo_alcaldias"]).read_text(encoding="utf-8"))
    metro = json.loads(Path(FILES["geo_metro"]).read_text(encoding="utf-8"))
    metrobus = json.loads(Path(FILES["geo_metrobus"]).read_text(encoding="utf-8"))
    metro_est = json.loads(Path(FILES["geo_metro_estaciones"]).read_text(encoding="utf-8"))
    metrobus_est = json.loads(
        Path(FILES["geo_metrobus_estaciones"]).read_text(encoding="utf-8")
    )
    competencia = json.loads(Path(FILES["geo_competencia"]).read_text(encoding="utf-8"))
    conteos: dict[str, int] = {}
    for feat in competencia.get("features", []):
        red = str(feat.get("properties", {}).get("red", ""))
        if red:
            conteos[red] = conteos.get(red, 0) + 1
    archivos = []
    for item in fuentes.get("archivos", []):
        archivos.append(
            {
                "archivo": Path(str(item.get("archivo", ""))).name,
                "contenido": item.get("contenido"),
                "fuente": item.get("fuente"),
                "url_origen": item.get("url_origen"),
                "features": item.get("features") or item.get("filas"),
            }
        )
    return {
        "crs": fuentes.get("crs"),
        "n_alcaldias": len(alcaldias.get("features", [])),
        "n_lineas_metro": len(metro.get("features", [])),
        "n_lineas_metrobus": len(metrobus.get("features", [])),
        "n_estaciones_metro": len(metro_est.get("features", [])),
        "n_estaciones_metrobus": len(metrobus_est.get("features", [])),
        "n_competencia": len(competencia.get("features", [])),
        "conteos_competencia": conteos,
        "archivos_tablero": [
            "data/geo/cdmx_alcaldias.geojson",
            "data/geo/cdmx_metro_lineas.geojson",
            "data/geo/cdmx_metrobus_lineas.geojson",
            "data/geo/cdmx_metro_estaciones.geojson",
            "data/geo/cdmx_metrobus_estaciones.geojson",
            "data/geo/cdmx_competencia_5_redes.geojson",
        ],
        "fuentes": archivos,
        "nota": (
            "Los polígonos de alcaldías vienen del Marco Geoestadístico 2020. "
            "Las coordenadas de colonias son la mediana real de latitud y longitud "
            "DENUE 11_2026 por asentamiento y CP. Las líneas y estaciones de Metro "
            "y Metrobús salen del GTFS oficial de SEMOVI (octubre 2022): "
            "195 estaciones del Metro y 290 del Metrobús. "
            "La competencia directa incluye Mercado Libre, AMPM, Rapiboy, "
            "PuntoPost y Pickit, consultadas el 2026-12-20. "
            "Si una zona no tiene coordenadas válidas, no se dibuja el punto."
        ),
    }
