"""Pruebas sin red del parser y del score de locales Tecnocasa."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "refresh_tecnocasa.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _mod():
    spec = importlib.util.spec_from_file_location("refresh_tecnocasa", SCRIPT)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_parse_tarjeta_y_detalle_fixture():
    mod = _mod()
    html_tarjeta = (FIXTURES / "tecnocasa_tarjeta.html").read_text(encoding="utf-8")
    tarjetas = mod.parse_tarjetas(html_tarjeta, "venta")
    assert len(tarjetas) == 1
    tarjeta = tarjetas[0]
    assert tarjeta["id"] == "11111tc"
    assert tarjeta["alcaldia"] == "Cuauhtémoc"
    assert tarjeta["colonia"] == "Centro"
    assert tarjeta["precio_mxn"] == 1250000.0
    assert tarjeta["superficie_m2"] == 80.0
    assert tarjeta["url"].endswith("venta-local-comercial-centro-11111tc")

    detalle = mod.parse_detalle((FIXTURES / "tecnocasa_detalle.html").read_text(encoding="utf-8"))
    assert detalle["referencia_tecnocasa"] == "T-DF0001-0001"
    assert detalle["latitud"] == 19.4326
    assert detalle["longitud"] == -99.1332
    assert detalle["superficie_m2"] == 80.0
    assert "pie de calle" in detalle["descripcion_corta"]
    assert detalle["direccion"].startswith("CALLE DEMO")


def test_score_local_reescala_sin_superficie():
    mod = _mod()
    locales = [
        {
            "id": "a",
            "operacion": "venta",
            "comp_zona": 80.0,
            "comp_transporte": 100.0,
            "competencia_500m": 0,
            "competencia_1km": 1,
            "rapiboy_1km": 0,
            "ampm_1km": 0,
            "precio_m2": 10000.0,
        },
        {
            "id": "b",
            "operacion": "venta",
            "comp_zona": 40.0,
            "comp_transporte": 0.0,
            "competencia_500m": 4,
            "competencia_1km": 8,
            "rapiboy_1km": 1,
            "ampm_1km": 1,
            "precio_m2": None,
        },
    ]
    mod.calcular_scores(locales)
    con_m2 = next(fila for fila in locales if fila["id"] == "a")
    sin_m2 = next(fila for fila in locales if fila["id"] == "b")
    assert con_m2["rank_local"] == 1
    assert sin_m2["comp_precio_m2"] is None
    assert "omitido" in sin_m2["pesos_aplicados"]
    assert 0 <= con_m2["score_local"] <= 100
    assert 0 <= sin_m2["score_local"] <= 100


def test_fallback_conserva_json(tmp_path, monkeypatch, capsys):
    mod = _mod()
    destino = tmp_path / "tecnocasa_locales_cdmx.json"
    destino.write_text('{"ok": true}', encoding="utf-8")
    monkeypatch.setattr(mod, "JSON_DERIVED", destino)
    monkeypatch.setattr(mod, "JSON_DASHBOARD", tmp_path / "dash.json")
    monkeypatch.setattr(mod, "CSV_DERIVED", tmp_path / "out.csv")

    def boom():
        raise RuntimeError("sin internet")

    monkeypatch.setattr(mod, "refrescar", boom)
    codigo = mod.main(["--allow-fallback"])
    assert codigo == 0
    assert destino.read_text(encoding="utf-8") == '{"ok": true}'
    salida = capsys.readouterr().out
    assert "AVISO" in salida
    assert "conserva intacto" in salida
