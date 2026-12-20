#!/usr/bin/env python3
"""Descarga opcional de datasets que suelen responder 403 desde la nube.

Ejecutar desde una computadora en México:

    python scripts/fetch_extra_cdmx_data.py

Guarda:
    data/extra/afluencia_metro_simple.csv
    data/extra/afluencia_metrobus_simple.csv
    data/extra/pobproy_quinq1.csv
"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = ROOT / "data" / "extra"
EXTRA.mkdir(parents=True, exist_ok=True)

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

CKAN_METRO = (
    "https://datos.cdmx.gob.mx/api/3/action/package_show"
    "?id=afluencia-diaria-del-metro-cdmx"
)
CKAN_METROBUS = (
    "https://datos.cdmx.gob.mx/api/3/action/package_show"
    "?id=afluencia-diaria-de-metrobus-cdmx"
)

# URLs de respaldo vistas en el portal (el mes del archivo cambia).
FALLBACK_METRO = [
    "https://datos.cdmx.gob.mx/dataset/f2046fd5-51b5-4876-b008-bd65d95f9a02/resource/0e8ffe58-28bb-4dde-afcd-e5f5b4de4ccb/download/afluenciastc_simple_10_2026.csv",
]
FALLBACK_METROBUS = [
    "https://datos.cdmx.gob.mx/dataset/f0ff3759-5c5d-41fb-80cc-2a3c8bbab278/resource/f7943c47-835d-4078-93ea-906f64b72f3b/download/afluenciamb_simple_10_2026.csv",
]
FALLBACK_CONAPO = [
    "https://repodatos.atdt.gob.mx/api_update/conapo/proyecciones-de-poblacion/pobproy_quinq1.csv",
    "https://www.datos.gob.mx/dataset/f2b9b220-3ef7-4e3a-bde6-87e1dac78c6a/resource/3c3092be-583e-4490-8c23-67ef9a64b198/download/pobproy_quinq1.csv",
]


def _abrir(url: str, timeout: int = 120):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    ctx = ssl.create_default_context()
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def descargar(url: str, destino: Path) -> None:
    print(f"  GET {url}")
    with _abrir(url) as resp:
        data = resp.read()
        content_type = resp.headers.get("Content-Type", "")
    if len(data) < 200:
        raise RuntimeError(f"Respuesta demasiado corta ({len(data)} bytes) desde {url}")
    if b"<html" in data[:200].lower() or "text/html" in content_type.lower():
        raise RuntimeError(f"El servidor devolvió HTML, no CSV: {url}")
    destino.write_bytes(data)
    print(f"  Guardado {destino} ({len(data):,} bytes)")


def urls_ckan(api_url: str, nombre_contiene: str) -> list[str]:
    """Lee el catálogo CKAN y devuelve URLs CSV cuyo nombre coincide."""
    try:
        with _abrir(api_url, timeout=45) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"  No se pudo leer CKAN ({api_url}): {exc}")
        return []
    recursos = payload.get("result", {}).get("resources", [])
    urls = []
    for rec in recursos:
        nombre = f"{rec.get('name', '')} {rec.get('url', '')}".lower()
        formato = str(rec.get("format", "")).lower()
        url = rec.get("url") or ""
        if not url:
            continue
        if "csv" in formato or url.lower().endswith(".csv"):
            if nombre_contiene in nombre:
                urls.append(url)
    return urls


def intentar(urls: list[str], destino: Path) -> bool:
    vistos = []
    for url in urls:
        if not url or url in vistos:
            continue
        vistos.append(url)
        try:
            descargar(url, destino)
            return True
        except urllib.error.HTTPError as exc:
            print(f"  HTTP {exc.code} en {url}")
        except Exception as exc:  # noqa: BLE001
            print(f"  Falló {url}: {exc}")
    return False


def main() -> int:
    print("Descarga opcional de datos extra CDMX")
    print(f"Destino: {EXTRA}")
    ok = 0

    print("\n1) Afluencia diaria del Metro (Datos Abiertos CDMX)")
    urls_metro = urls_ckan(CKAN_METRO, "simple") + FALLBACK_METRO
    if intentar(urls_metro, EXTRA / "afluencia_metro_simple.csv"):
        ok += 1
    else:
        print("  No se pudo descargar el Metro. Ábrelo en el navegador:")
        print("  https://datos.cdmx.gob.mx/dataset/afluencia-diaria-del-metro-cdmx")
        print("  Guarda el CSV simple como data/extra/afluencia_metro_simple.csv")

    print("\n2) Afluencia diaria de Metrobús (Datos Abiertos CDMX)")
    urls_mb = urls_ckan(CKAN_METROBUS, "simple") + FALLBACK_METROBUS
    if intentar(urls_mb, EXTRA / "afluencia_metrobus_simple.csv"):
        ok += 1
    else:
        print("  No se pudo descargar Metrobús. Ábrelo en el navegador:")
        print("  https://datos.cdmx.gob.mx/dataset/afluencia-diaria-de-metrobus-cdmx")
        print("  Guarda el CSV simple como data/extra/afluencia_metrobus_simple.csv")

    print("\n3) CONAPO proyecciones municipales pobproy_quinq1.csv")
    if intentar(FALLBACK_CONAPO, EXTRA / "pobproy_quinq1.csv"):
        ok += 1
    else:
        print("  No se pudo descargar CONAPO municipal. Ábrelo en el navegador:")
        print("  https://www.datos.gob.mx/dataset/proyecciones-de-poblacion")
        print("  Descarga 'Población a mitad de año por municipio...' y guárdalo como")
        print("  data/extra/pobproy_quinq1.csv")

    print(f"\nListo: {ok}/3 archivos descargados.")
    if ok:
        print("Vuelve a correr: python run_pipeline.py")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
