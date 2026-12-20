"""Pruebas del JSON que consume el dashboard Angular."""

import json

from src.config import (
    DASHBOARD_DATA_PATH,
    DASHBOARD_GEO_DIR,
    DENUE_TOTAL_ESPERADO,
    N_ALCALDIAS,
)
from src.pipeline import ejecutar


def test_pipeline_exporta_json_dashboard():
    resumen = ejecutar()
    assert resumen["chequeos_ok"] is True
    assert DASHBOARD_DATA_PATH.exists()
    payload = json.loads(DASHBOARD_DATA_PATH.read_text(encoding="utf-8"))

    assert payload["metadata"]["n_alcaldias"] == N_ALCALDIAS
    assert "generado" in payload["metadata"]
    assert payload["kpis"]["establecimientos_denue"] == DENUE_TOTAL_ESPERADO
    assert payload["kpis"]["n_alcaldias"] == N_ALCALDIAS

    alcaldias = payload["alcaldias"]
    assert len(alcaldias) == 16
    assert {a["rank_balanceado"] for a in alcaldias} == set(range(1, 17))
    primera = alcaldias[0]
    for campo in (
        "poblacion_censo_2020",
        "area_km2",
        "densidad_2020_hab_km2",
        "cambio_2010_2020",
        "unidades_economicas_total",
        "comercio_menor_46",
        "comercio_mayor_43",
        "pct_con_sitio_web",
        "mensajeria_paqueteria_492",
        "score_balanceado",
        "score_comercio_digital",
        "score_densidad_poblacion",
        "variables_minmax",
        "pca_1",
        "pca_2",
        "cluster_kmeans",
    ):
        assert campo in primera
    assert set(primera["variables_minmax"]) >= {
        "densidad_comercial_km2",
        "comercio_menor_46",
        "pct_con_sitio_web",
        "densidad_2020_hab_km2",
        "poblacion_censo_2020",
        "tasa_crec_anual_pct_2010_2020",
        "paqueterias_por_10k_hab",
        "paqueterias_por_1000_comercio_menor",
    }

    assert payload["colonias"]["n_ranking"] >= 100
    assert len(payload["colonias"]["top_100_balanceado"]) == 100
    colonia = payload["colonias"]["ranking"][0]
    assert len(str(colonia["codigo_postal"])) == 5
    assert "asentamiento" in colonia and "alcaldia" in colonia
    assert payload["colonias"]["n_con_coordenadas"] >= 50
    con_coords = [
        fila
        for fila in payload["colonias"]["top_100_balanceado"]
        if fila.get("tiene_coordenadas")
    ]
    assert len(con_coords) >= 40
    assert 19.0 <= con_coords[0]["latitud"] <= 19.65
    assert -99.45 <= con_coords[0]["longitud"] <= -98.9
    sin_inventar = [
        fila
        for fila in payload["colonias"]["ranking"]
        if not fila.get("tiene_coordenadas")
    ]
    assert all(fila.get("latitud") is None and fila.get("longitud") is None for fila in sin_inventar)

    assert (DASHBOARD_GEO_DIR / "cdmx_alcaldias.geojson").exists()
    assert (DASHBOARD_GEO_DIR / "cdmx_metro_lineas.geojson").exists()
    assert (DASHBOARD_GEO_DIR / "cdmx_metrobus_lineas.geojson").exists()
    assert (DASHBOARD_GEO_DIR / "cdmx_metro_estaciones.geojson").exists()
    assert (DASHBOARD_GEO_DIR / "cdmx_metrobus_estaciones.geojson").exists()
    assert (DASHBOARD_GEO_DIR / "cdmx_competencia_5_redes.geojson").exists()
    alcaldias_geo = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_alcaldias.geojson").read_text(encoding="utf-8")
    )
    metro_geo = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_metro_lineas.geojson").read_text(encoding="utf-8")
    )
    metrobus_geo = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_metrobus_lineas.geojson").read_text(encoding="utf-8")
    )
    metro_est = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_metro_estaciones.geojson").read_text(encoding="utf-8")
    )
    metrobus_est = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_metrobus_estaciones.geojson").read_text(encoding="utf-8")
    )
    assert len(alcaldias_geo["features"]) == 16
    assert len(metro_geo["features"]) == 12
    assert len(metrobus_geo["features"]) == 7
    assert len(metro_est["features"]) == 195
    assert len(metrobus_est["features"]) == 290
    assert payload["geo"]["n_alcaldias"] == 16
    assert payload["geo"]["n_lineas_metro"] == 12
    assert payload["geo"]["n_lineas_metrobus"] == 7
    assert payload["geo"]["n_estaciones_metro"] == 195
    assert payload["geo"]["n_estaciones_metrobus"] == 290
    competencia = json.loads(
        (DASHBOARD_GEO_DIR / "cdmx_competencia_5_redes.geojson").read_text(encoding="utf-8")
    )
    assert len(competencia["features"]) == 1379
    assert payload["geo"]["n_competencia"] == 1379
    assert payload["geo"]["conteos_competencia"] == {
        "Mercado Libre": 317,
        "AMPM": 46,
        "Rapiboy": 11,
        "PuntoPost": 704,
        "Pickit": 301,
    }
    assert payload["fuentes"]["geograficas"]

    clustering = payload["clustering"]
    assert clustering["k"] >= 2
    assert 0 < clustering["silhouette"] <= 1
    assert len(clustering["asignacion"]) == 16
    assert len(clustering["perfiles"]) == clustering["k"]
    assert all("pca_1" in fila and "pca_2" in fila for fila in clustering["asignacion"])

    transporte = payload["transporte"]
    sistemas = {fila["sistema"] for fila in transporte["mensual"]}
    assert {"Metro", "Metrobús", "Cablebús", "Trolebús", "RTP", "Tren Ligero"} <= sistemas
    assert len(transporte["estacionalidad"]) >= 12
    assert len(transporte["participacion_anual"]) >= 6

    poblacion = payload["poblacion"]
    assert len(poblacion["censo_alcaldias"]) == 16
    anios = [fila["ANIO"] for fila in poblacion["conapo_entidad"]]
    assert 2020 in anios and 2030 in anios
    assert len(poblacion["conapo_cambio_2020_2030"]) == 10
    assert "NAC" in poblacion["conapo_entidad"][0]
    assert "DEF" in poblacion["conapo_entidad"][0]
    assert "MIG_NET_EST" in poblacion["conapo_entidad"][-1]

    assert "fuentes" in payload and payload["fuentes"]["fuentes"]
    assert "metodologia" in payload
    assert payload["extras"]["integrados"] in {True, False}
    assert len(payload["escenarios_alcaldia"]) == 3
    assert len(payload["variables_indice_alcaldia"]) >= 8
