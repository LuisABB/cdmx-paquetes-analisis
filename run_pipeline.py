#!/usr/bin/env python3
"""Punto de entrada: ejecuta el pipeline completo de análisis CDMX."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.pipeline import ejecutar  # noqa: E402


def main() -> int:
    print("Iniciando pipeline CDMX paquetes...")
    resumen = ejecutar()
    print("Pipeline terminado.")
    print(f"  Reporte: {resumen['reporte']}")
    print(f"  Dashboard JSON: {resumen['dashboard_json']}")
    if resumen.get("tecnocasa_json"):
        print(f"  Locales Tecnocasa: {resumen['tecnocasa_json']}")
    print(f"  Alcaldía líder (balanceado): {resumen['lider_balanceado']}")
    print(f"  Clusters K-Means: k={resumen['k_clusters']}  silhouette={resumen['silhouette']:.3f}")
    print(f"  Chequeos de calidad: {'OK' if resumen['chequeos_ok'] else 'FALLA'}")
    for aviso in resumen["extras"]:
        print(f"  Extra: {aviso}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
