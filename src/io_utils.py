"""Lectura y escritura de tablas, con validación de archivos de entrada."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import (
    CHARTS_DIR,
    DASHBOARD_DATA_PATH,
    DASHBOARD_GEO_DIR,
    FILES,
    OUTPUT_DIR,
    TABLES_DIR,
)


def asegurar_directorios() -> None:
    """Crea las carpetas de salida si no existen."""
    for ruta in (
        OUTPUT_DIR,
        CHARTS_DIR,
        TABLES_DIR,
        DASHBOARD_DATA_PATH.parent,
        DASHBOARD_GEO_DIR,
    ):
        ruta.mkdir(parents=True, exist_ok=True)


def verificar_entradas() -> None:
    """Falla si falta algún archivo obligatorio del repositorio."""
    faltantes = [str(p) for p in FILES.values() if not Path(p).exists()]
    if faltantes:
        raise FileNotFoundError(
            "Faltan archivos de entrada:\n- " + "\n- ".join(faltantes)
        )


def leer_csv(ruta: Path, **kwargs) -> pd.DataFrame:
    """Lee un CSV en UTF-8; prueba latin-1 si UTF-8 falla."""
    try:
        return pd.read_csv(ruta, encoding="utf-8", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(ruta, encoding="latin-1", **kwargs)


def guardar_tabla(df: pd.DataFrame, nombre: str) -> Path:
    """Guarda un CSV en outputs/tables/ y devuelve la ruta."""
    asegurar_directorios()
    destino = TABLES_DIR / nombre
    df.to_csv(destino, index=False, encoding="utf-8")
    return destino
