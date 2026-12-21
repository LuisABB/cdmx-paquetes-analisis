"""Copia opcional de locales Tecnocasa hacia el dashboard Angular."""

import json
from pathlib import Path

from src.config import (
    DASHBOARD_TECNOCASA_JSON,
    TECNOCASA_LOCALES_CSV,
    TECNOCASA_LOCALES_JSON,
)
from src.dashboard_export import copiar_tecnocasa_dashboard


def test_copia_tecnocasa_si_existe(tmp_path: Path):
    origen = tmp_path / "origen.json"
    origen.write_text('{"locales":[{"id":"x","precio_mxn":1}]}', encoding="utf-8")
    destino = tmp_path / "salida" / "tecnocasa_locales_cdmx.json"
    copiado = copiar_tecnocasa_dashboard(origen=origen, destino=destino)
    assert copiado == destino
    assert destino.read_bytes() == origen.read_bytes()


def test_copia_tecnocasa_si_falta_no_rompe(tmp_path: Path):
    destino = tmp_path / "tecnocasa_locales_cdmx.json"
    assert copiar_tecnocasa_dashboard(origen=tmp_path / "no-existe.json", destino=destino) is None
    assert not destino.exists()


def test_json_tecnocasa_derivado_tiene_152_locales():
    assert TECNOCASA_LOCALES_JSON.exists()
    payload = json.loads(TECNOCASA_LOCALES_JSON.read_text(encoding="utf-8"))
    locales = payload["locales"]
    assert payload["totales"]["total"] == len(locales)
    assert payload["totales"]["venta"] + payload["totales"]["renta"] == len(locales)
    assert len(locales) >= 1
    assert {fila["operacion"] for fila in locales} == {"venta", "renta"}
    assert all(str(fila["url"]).startswith("https://tecnocasa.mx/") for fila in locales)
    assert TECNOCASA_LOCALES_CSV.exists()
    assert DASHBOARD_TECNOCASA_JSON.exists()
    assert DASHBOARD_TECNOCASA_JSON.read_bytes() == TECNOCASA_LOCALES_JSON.read_bytes()
