"""Exporta un JSON limpio para el dashboard Angular a partir de resultados reales."""

from __future__ import annotations

import json
import math
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    DASHBOARD_DATA_PATH,
    DASHBOARD_TECNOCASA_JSON,
    ESCENARIOS_ALCALDIA,
    ESCENARIOS_COLONIA,
    FILES,
    MIN_UNIDADES_COLONIA,
    N_ALCALDIAS,
    TECNOCASA_LOCALES_JSON,
    VARS_CLUSTER,
)
from src.geo import (
    asignar_coords_colonia,
    cargar_coords_colonias,
    copiar_geojson_dashboard,
    indice_coords,
    resumen_geo,
)
ETIQUETAS_VARIABLE = {
    "densidad_comercial_km2": "Densidad comercial (unidades/km²)",
    "comercio_menor_46": "Comercio al por menor (SCIAN 46)",
    "pct_con_sitio_web": "% de unidades con sitio web",
    "densidad_2020_hab_km2": "Densidad poblacional 2020 (hab/km²)",
    "poblacion_censo_2020": "Población Censo 2020",
    "tasa_crec_anual_pct_2010_2020": "Tasa de crecimiento anual 2010–2020 (%)",
    "paqueterias_por_10k_hab": "Paqueterías por 10 mil habitantes",
    "paqueterias_por_1000_comercio_menor": "Paqueterías por mil comercios menores",
    "log_unidades_total": "Log de unidades DENUE",
    "log_comercio_menor_46": "Log de comercio menor",
    "pct_con_sitio_web_alcaldia": "% con sitio web (alcaldía)",
    "participacion_comercio_alcaldia": "Participación del comercio de la alcaldía",
}

MESES = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}


def _json_safe(valor: Any) -> Any:
    """Convierte tipos numpy/pandas a tipos nativos JSON; NaN pasa a null."""
    if valor is None or valor is pd.NA:
        return None
    if isinstance(valor, (np.bool_, bool)):
        return bool(valor)
    if isinstance(valor, (np.integer,)):
        return int(valor)
    if isinstance(valor, (np.floating, float)):
        numero = float(valor)
        if math.isnan(numero) or math.isinf(numero):
            return None
        return numero
    if isinstance(valor, (pd.Timestamp, datetime)):
        return valor.isoformat()
    if isinstance(valor, Path):
        return str(valor)
    return valor


def _registros(df: pd.DataFrame) -> list[dict[str, Any]]:
    """DataFrame a lista de dicts serializables."""
    filas: list[dict[str, Any]] = []
    for fila in df.to_dict(orient="records"):
        limpia: dict[str, Any] = {}
        for clave, valor in fila.items():
            if pd.isna(valor):
                limpia[str(clave)] = None
            else:
                limpia[str(clave)] = _json_safe(valor)
        filas.append(limpia)
    return filas


def _escenarios_serializados(escenarios: dict) -> list[dict[str, Any]]:
    salida = []
    for clave, cfg in escenarios.items():
        pesos = []
        for variable, (peso, signo) in cfg["pesos"].items():
            pesos.append(
                {
                    "variable": variable,
                    "etiqueta": ETIQUETAS_VARIABLE.get(variable, variable),
                    "peso": float(peso),
                    "signo": int(signo),
                    "sentido": "mayor es mejor" if signo > 0 else "menor es mejor (competencia)",
                }
            )
        salida.append(
            {
                "clave": clave,
                "etiqueta": cfg["etiqueta"],
                "pesos": pesos,
            }
        )
    return salida


def _variables_indice() -> list[dict[str, Any]]:
    """Unión de variables usadas en los tres escenarios de alcaldía, con signo."""
    vistas: dict[str, int] = {}
    for cfg in ESCENARIOS_ALCALDIA.values():
        for variable, (_peso, signo) in cfg["pesos"].items():
            vistas[variable] = int(signo)
    return [
        {
            "variable": variable,
            "etiqueta": ETIQUETAS_VARIABLE.get(variable, variable),
            "signo": signo,
            "sentido": "mayor es mejor" if signo > 0 else "menor es mejor (competencia)",
        }
        for variable, signo in vistas.items()
    ]


def _describir_perfil(perfil: pd.Series, medias: pd.Series, miembros: list[str]) -> dict[str, Any]:
    """Arma un perfil estratégico a partir de las medias reales del cluster."""
    rasgos: list[str] = []
    dens_com = float(perfil["densidad_comercial_km2"])
    dens_pob = float(perfil["densidad_2020_hab_km2"])
    pob = float(perfil["poblacion_censo_2020"])
    web = float(perfil["pct_con_sitio_web"])
    comercio = float(perfil["comercio_menor_46"])
    crec = float(perfil["tasa_crec_anual_pct_2010_2020"])
    paq = float(perfil["paqueterias_por_10k_hab"])

    if dens_com >= float(medias["densidad_comercial_km2"]) * 1.4:
        rasgos.append("densidad comercial muy alta")
    elif dens_com <= float(medias["densidad_comercial_km2"]) * 0.6:
        rasgos.append("densidad comercial baja")
    if dens_pob >= float(medias["densidad_2020_hab_km2"]) * 1.15:
        rasgos.append("densidad poblacional alta")
    elif dens_pob <= float(medias["densidad_2020_hab_km2"]) * 0.7:
        rasgos.append("densidad poblacional baja")
    if pob >= float(medias["poblacion_censo_2020"]) * 1.4:
        rasgos.append("población muy grande")
    if web >= float(medias["pct_con_sitio_web"]) * 1.4:
        rasgos.append("alta presencia de sitio web")
    elif web <= float(medias["pct_con_sitio_web"]) * 0.7:
        rasgos.append("baja presencia de sitio web")
    if comercio >= float(medias["comercio_menor_46"]) * 1.4:
        rasgos.append("mucho comercio al por menor")
    if crec >= float(medias["tasa_crec_anual_pct_2010_2020"]) + 0.4:
        rasgos.append("crecimiento 2010–2020 por encima del promedio")
    elif crec < 0:
        rasgos.append("población 2010–2020 a la baja")
    if paq >= float(medias["paqueterias_por_10k_hab"]) * 1.4:
        rasgos.append("mayor competencia de paqueterías")
    elif paq <= float(medias["paqueterias_por_10k_hab"]) * 0.6:
        rasgos.append("poca competencia de paqueterías")

    if not rasgos:
        rasgos.append("perfil cercano al promedio de las 16 alcaldías")

    titulo = " · ".join(miembros) if len(miembros) <= 3 else f"{len(miembros)} alcaldías"
    descripcion = (
        f"Cluster {int(perfil['cluster_kmeans'])}: {', '.join(miembros)}. "
        f"Medias del grupo: densidad comercial {dens_com:,.1f} u/km², "
        f"densidad poblacional {dens_pob:,.1f} hab/km², "
        f"{int(round(pob)):,} habitantes, {web:.2f}% con sitio web, "
        f"{int(round(comercio)):,} comercios menores y "
        f"{paq:.2f} paqueterías por 10 mil habitantes. "
        f"Rasgos frente al promedio de CDMX: {', '.join(rasgos)}."
    )
    return {
        "cluster_kmeans": int(perfil["cluster_kmeans"]),
        "n_alcaldias": int(perfil["n_alcaldias"]),
        "alcaldias": miembros,
        "titulo": titulo,
        "descripcion": descripcion,
        "rasgos": rasgos,
        "medias": {
            col: _json_safe(perfil[col])
            for col in VARS_CLUSTER
        },
    }


def _fuentes_resumen() -> dict[str, Any]:
    bruto = json.loads(Path(FILES["sources_json"]).read_text(encoding="utf-8"))
    fuentes = []
    for item in bruto.get("fuentes", []):
        fuentes.append(
            {
                "id": item.get("id"),
                "tema": item.get("tema"),
                "fuente": item.get("fuente"),
                "portal": item.get("portal"),
                "url_descarga": item.get("url_descarga"),
                "fecha_dato": item.get("fecha_dato"),
                "nivel": item.get("nivel"),
                "estado_http": item.get("estado_http"),
                "notas": item.get("notas"),
                "descargado": item.get("descargado"),
            }
        )
    return {
        "generado_fuentes": bruto.get("generado"),
        "fuentes": fuentes,
        "derivados": bruto.get("derivados", []),
    }


def _kpis(
    features_alc: pd.DataFrame,
    ranking_alc: pd.DataFrame,
    censo: pd.DataFrame,
    serie: pd.DataFrame,
    cambio: pd.DataFrame,
    participacion: pd.DataFrame,
    indicadores: pd.DataFrame,
) -> dict[str, Any]:
    lider = ranking_alc.sort_values("rank_balanceado").iloc[0]
    metro_2024 = participacion[
        (participacion["ANIO"] == 2024) & (participacion["sistema"] == "Metro")
    ]
    hogares = indicadores.loc[
        indicadores["indicador"].str.contains("Hogares con internet", na=False)
        & (indicadores["periodo_referencia"].astype(str) == "2025"),
        "valor",
    ]
    conapo_2026 = serie.loc[serie["ANIO"] == 2026, "pob_mitad_anio"]
    conapo_2030 = serie.loc[serie["ANIO"] == 2030, "pob_mitad_anio"]
    return {
        "n_alcaldias": int(len(features_alc)),
        "establecimientos_denue": int(features_alc["unidades_economicas_total"].sum()),
        "comercio_menor_46": int(features_alc["comercio_menor_46"].sum()),
        "comercio_mayor_43": int(features_alc["comercio_mayor_43"].sum()),
        "mensajeria_paqueteria_492": int(features_alc["mensajeria_paqueteria_492"].sum()),
        "pct_con_sitio_web_cdmx": round(
            float(features_alc["unidades_con_sitio_web"].sum())
            / float(features_alc["unidades_economicas_total"].sum())
            * 100,
            2,
        ),
        "poblacion_censo_2010": int(censo["poblacion_censo_2010"].sum()),
        "poblacion_censo_2020": int(censo["poblacion_censo_2020"].sum()),
        "area_km2": round(float(censo["area_km2"].sum()), 3),
        "densidad_censo_2020_hab_km2": round(
            float(censo["poblacion_censo_2020"].sum()) / float(censo["area_km2"].sum()),
            1,
        ),
        "conapo_poblacion_2026": int(conapo_2026.iloc[0]) if not conapo_2026.empty else None,
        "conapo_poblacion_2030": int(conapo_2030.iloc[0]) if not conapo_2030.empty else None,
        "cambio_diario_ultimo_periodo": _json_safe(cambio.iloc[-1]["cambio_promedio_diario"]),
        "periodo_cambio_diario": str(cambio.iloc[-1]["periodo"]),
        "participacion_metro_2024_pct": (
            round(float(metro_2024["participacion_pct"].iloc[0]), 2)
            if not metro_2024.empty
            else None
        ),
        "hogares_con_internet_2025_pct": (
            float(hogares.iloc[0]) if not hogares.empty else None
        ),
        "lider_balanceado": str(lider["alcaldia"]),
        "score_lider_balanceado": float(lider["score_balanceado"]),
        "lider_comercio_digital": str(
            ranking_alc.sort_values("rank_comercio_digital").iloc[0]["alcaldia"]
        ),
        "lider_densidad_poblacion": str(
            ranking_alc.sort_values("rank_densidad_poblacion").iloc[0]["alcaldia"]
        ),
    }


def _alcaldias(
    features_alc: pd.DataFrame,
    ranking_alc: pd.DataFrame,
    asignacion: pd.DataFrame,
) -> list[dict[str, Any]]:
    ranking_idx = ranking_alc.set_index("cve_alcaldia")
    cluster_idx = asignacion.set_index("cve_alcaldia")
    filas = []
    for _, feat in features_alc.sort_values("cve_alcaldia").iterrows():
        cve = str(feat["cve_alcaldia"])
        rank = ranking_idx.loc[cve]
        clus = cluster_idx.loc[cve]
        minmax = {
            col: _json_safe(feat[f"{col}_minmax"])
            for col in [
                "densidad_comercial_km2",
                "comercio_menor_46",
                "pct_con_sitio_web",
                "densidad_2020_hab_km2",
                "poblacion_censo_2020",
                "tasa_crec_anual_pct_2010_2020",
                "paqueterias_por_10k_hab",
                "paqueterias_por_1000_comercio_menor",
            ]
        }
        filas.append(
            {
                "cve_alcaldia": cve,
                "alcaldia": str(feat["alcaldia"]),
                "poblacion_censo_2010": int(feat["poblacion_censo_2010"]),
                "poblacion_censo_2020": int(feat["poblacion_censo_2020"]),
                "mujeres_2020": int(feat["mujeres_2020"]),
                "hombres_2020": int(feat["hombres_2020"]),
                "area_km2": _json_safe(feat["area_km2"]),
                "densidad_2020_hab_km2": _json_safe(feat["densidad_2020_hab_km2"]),
                "cambio_2010_2020": int(feat["cambio_2010_2020"]),
                "cambio_pct_2010_2020": _json_safe(feat["cambio_pct_2010_2020"]),
                "tasa_crec_anual_pct_2010_2020": _json_safe(
                    feat["tasa_crec_anual_pct_2010_2020"]
                ),
                "unidades_economicas_total": int(feat["unidades_economicas_total"]),
                "comercio_mayor_43": int(feat["comercio_mayor_43"]),
                "comercio_menor_46": int(feat["comercio_menor_46"]),
                "comercio_total_43_46": int(feat["comercio_total_43_46"]),
                "mensajeria_paqueteria_492": int(feat["mensajeria_paqueteria_492"]),
                "servicios_postales_491110": int(feat["servicios_postales_491110"]),
                "unidades_con_sitio_web": int(feat["unidades_con_sitio_web"]),
                "pct_con_sitio_web": _json_safe(feat["pct_con_sitio_web"]),
                "densidad_comercial_km2": _json_safe(feat["densidad_comercial_km2"]),
                "comercio_menor_por_km2": _json_safe(feat["comercio_menor_por_km2"]),
                "comercio_menor_por_10k_hab": _json_safe(feat["comercio_menor_por_10k_hab"]),
                "paqueterias_por_10k_hab": _json_safe(feat["paqueterias_por_10k_hab"]),
                "paqueterias_por_1000_comercio_menor": _json_safe(
                    feat["paqueterias_por_1000_comercio_menor"]
                ),
                "pct_comercio_menor_con_web": _json_safe(feat["pct_comercio_menor_con_web"]),
                "score_balanceado": _json_safe(rank["score_balanceado"]),
                "rank_balanceado": int(rank["rank_balanceado"]),
                "score_comercio_digital": _json_safe(rank["score_comercio_digital"]),
                "rank_comercio_digital": int(rank["rank_comercio_digital"]),
                "score_densidad_poblacion": _json_safe(rank["score_densidad_poblacion"]),
                "rank_densidad_poblacion": int(rank["rank_densidad_poblacion"]),
                "cluster_kmeans": int(clus["cluster_kmeans"]),
                "cluster_jerarquico": int(clus["cluster_jerarquico"]),
                "pca_1": _json_safe(clus["pca_1"]),
                "pca_2": _json_safe(clus["pca_2"]),
                "variables_minmax": minmax,
            }
        )
    return filas


def _colonias(ranking_col: pd.DataFrame) -> dict[str, Any]:
    ordenado = ranking_col.sort_values("rank_balanceado").reset_index(drop=True)
    registros = _registros(ordenado)
    indice = indice_coords(cargar_coords_colonias())
    n_con_coords = 0
    for fila in registros:
        if fila.get("codigo_postal") is not None:
            fila["codigo_postal"] = str(fila["codigo_postal"]).zfill(5)
        if fila.get("cve_alcaldia") is not None:
            fila["cve_alcaldia"] = str(fila["cve_alcaldia"]).zfill(3)
        asignar_coords_colonia(fila, indice)
        if fila.get("tiene_coordenadas"):
            n_con_coords += 1
    return {
        "min_unidades": MIN_UNIDADES_COLONIA,
        "n_ranking": len(registros),
        "n_con_coordenadas": n_con_coords,
        "nota": (
            "El ranking de colonias usa DENUE por asentamiento y CP. "
            "Entran zonas con al menos "
            f"{MIN_UNIDADES_COLONIA} establecimientos. "
            "La presencia digital y la densidad son las de la alcaldía, "
            "porque el extracto por asentamiento no trae sitio web ni población de colonia. "
            "Las coordenadas del mapa son la mediana DENUE del mismo cruce "
            "alcaldía + asentamiento + CP; si no hay coordenada válida, el punto se omite."
        ),
        "ranking": registros,
        "top_100_balanceado": registros[:100],
    }


def _extras_serializados(extras: dict) -> dict[str, Any]:
    tablas = {}
    for nombre, tabla in extras.get("tablas", {}).items():
        if isinstance(tabla, pd.DataFrame):
            tablas[nombre] = _registros(tabla)
    return {
        "metro_disponible": bool(extras.get("metro_disponible")),
        "metrobus_disponible": bool(extras.get("metrobus_disponible")),
        "conapo_municipal_disponible": bool(extras.get("conapo_municipal_disponible")),
        "integrados": bool(
            extras.get("metro_disponible")
            or extras.get("metrobus_disponible")
            or extras.get("conapo_municipal_disponible")
        ),
        "avisos": list(extras.get("avisos", [])),
        "tablas": tablas,
    }


def construir_payload(contexto: dict) -> dict[str, Any]:
    """Arma el diccionario completo del dashboard a partir del pipeline."""
    features_alc = contexto["features_alcaldia"]
    ranking_alc = contexto["ranking_alcaldias"]
    ranking_col = contexto["ranking_colonias"]
    cluster = contexto["cluster"]
    mensual = contexto["etup_mensual"]
    participacion = contexto["etup_participacion"]
    estac = contexto["etup_estacionalidad"]
    crec_anual = contexto["etup_crecimiento_anual"]
    crec_mensual = contexto["etup_crecimiento_mensual"]
    censo = contexto["censo"]
    serie = contexto["conapo_serie"]
    cambio = contexto["conapo_cambio"]
    piramide = contexto["piramide"]
    indicadores = contexto["indicadores"]
    extras = contexto["extras"]
    sensibilidad = contexto["sensibilidad_alcaldias"]

    asignacion = cluster["asignacion"]
    medias = features_alc[VARS_CLUSTER].mean()
    perfiles = []
    for _, perfil in cluster["perfil_clusters"].iterrows():
        miembros = (
            asignacion.loc[
                asignacion["cluster_kmeans"] == perfil["cluster_kmeans"], "alcaldia"
            ]
            .astype(str)
            .tolist()
        )
        perfiles.append(_describir_perfil(perfil, medias, miembros))

    mensual_out = mensual.copy()
    if "fecha" in mensual_out.columns:
        mensual_out["fecha"] = pd.to_datetime(mensual_out["fecha"]).dt.strftime("%Y-%m-%d")

    estac_out = estac.copy()
    estac_out["mes"] = estac_out["ID_MES"].map(MESES)

    generado = datetime.now().strftime("%Y-%m-%d %H:%M")
    extras_json = _extras_serializados(extras)

    return {
        "metadata": {
            "generado": generado,
            "zona_horaria_nota": "Hora local del equipo que ejecutó run_pipeline.py",
            "titulo": "Dashboard de ubicación para un punto de paquetes en CDMX",
            "n_alcaldias": N_ALCALDIAS,
            "fuentes_principales": [
                "INEGI DENUE 11_2026",
                "INEGI Censo de Población y Vivienda 2010 y 2020",
                "INEGI Marco Geoestadístico 2020",
                "CONAPO conciliación y proyecciones 2010–2030 (entidad)",
                "INEGI ETUP 2022–marzo 2025",
                "INEGI Marco Geoestadístico 2020 (polígonos de alcaldías)",
                "INEGI DENUE 11_2026 (medianas de coordenadas por asentamiento y CP)",
                "SEMOVI GTFS octubre 2022 (líneas de Metro y Metrobús)",
            ],
            "extras_integrados": extras_json["integrados"],
            "aviso_datos": (
                "Todas las cifras provienen de las bases oficiales del repositorio "
                "y de los cálculos de run_pipeline.py. No se imputan ni inventan valores."
            ),
            "min_unidades_colonia": MIN_UNIDADES_COLONIA,
        },
        "kpis": _kpis(
            features_alc, ranking_alc, censo, serie, cambio, participacion, indicadores
        ),
        "escenarios_alcaldia": _escenarios_serializados(ESCENARIOS_ALCALDIA),
        "escenarios_colonia": _escenarios_serializados(ESCENARIOS_COLONIA),
        "variables_indice_alcaldia": _variables_indice(),
        "alcaldias": _alcaldias(features_alc, ranking_alc, asignacion),
        "sensibilidad_alcaldias": _registros(sensibilidad),
        "colonias": _colonias(ranking_col),
        "geo": resumen_geo(),
        "clustering": {
            "k": int(cluster["k"]),
            "silhouette": float(cluster["silhouette"]),
            "silhouette_por_k": _registros(cluster["silhouette_por_k"]),
            "asignacion": _registros(asignacion),
            "pca_cargas": _registros(cluster["pca_cargas"]),
            "pca_varianza": _registros(cluster["pca_varianza"]),
            "perfiles": perfiles,
            "variables": [
                {
                    "variable": col,
                    "etiqueta": ETIQUETAS_VARIABLE.get(col, col),
                }
                for col in VARS_CLUSTER
            ],
            "metodo": (
                "K-Means con variables estandarizadas (Z-score), k elegido por "
                "Silhouette Score, semilla 42. PCA 2D sobre la misma matriz."
            ),
        },
        "transporte": {
            "mensual": _registros(mensual_out),
            "anual": _registros(participacion),
            "participacion_anual": _registros(participacion),
            "crecimiento_anual_comparable": _registros(crec_anual),
            "crecimiento_interanual_mensual": _registros(crec_mensual),
            "estacionalidad": _registros(estac_out),
            "sistemas": [
                "Metro",
                "Metrobús",
                "Cablebús",
                "Trolebús",
                "RTP",
                "Tren Ligero",
            ],
            "nota": (
                "INEGI ETUP, pasajeros transportados. La serie mensual llega a marzo "
                "de 2025; ese año se compara solo enero–marzo. No hay desglose por estación."
            ),
        },
        "poblacion": {
            "censo_alcaldias": _registros(censo),
            "conapo_entidad": _registros(serie),
            "conapo_cambio_2020_2030": _registros(cambio),
            "piramide": _registros(piramide),
            "anio_piramide": int(contexto["anio_piramide"]),
            "nota_conapo": (
                "CONAPO cubre la entidad CDMX, no las alcaldías. El cambio diario "
                "promedio es el cambio anual dividido entre los días del intervalo; "
                "CONAPO no publica conteos diarios."
            ),
        },
        "indicadores_publicados": _registros(indicadores),
        "fuentes": {
            **_fuentes_resumen(),
            "geograficas": resumen_geo()["fuentes"],
        },
        "metodologia": {
            "indice": (
                "Cada variable se escala Min-Max a [0, 1]. La competencia de "
                "paqueterías entra con signo negativo. El índice se reporta en escala 0–100. "
                "Los sliders del dashboard recalculan el mismo índice en el navegador "
                "usando las variables Min-Max exportadas."
            ),
            "colonias": (
                "El ranking de colonias exige al menos "
                f"{MIN_UNIDADES_COLONIA} unidades DENUE. Un CP puede repetirse en "
                "varias colonias; se conserva asentamiento + CP + alcaldía."
            ),
            "limitaciones": [
                "DENUE cuenta establecimientos, no ventas ni volumen de paquetes.",
                "El campo WWW de DENUE es un proxy de presencia digital, no un censo de tiendas 100% en línea.",
                "El Censo 2020 es el último conteo; para años posteriores a nivel entidad se usa CONAPO.",
                "La densidad calculada con el área del Marco Geoestadístico 2020 puede diferir un poco de la cifra publicada del Censo.",
                "ETUP no desagrega estaciones.",
            ],
            "datos_extra": {
                "instruccion": (
                    "Tres fuentes oficiales respondieron HTTP 403 desde servidores en la nube. "
                    "Desde una computadora en México ejecuta: python scripts/fetch_extra_cdmx_data.py "
                    "y después python run_pipeline.py."
                ),
                "archivos": [
                    {
                        "archivo": "data/extra/afluencia_metro_simple.csv",
                        "contenido": "Afluencia diaria del Metro por estación",
                        "url": "https://datos.cdmx.gob.mx/dataset/afluencia-diaria-del-metro-cdmx",
                    },
                    {
                        "archivo": "data/extra/afluencia_metrobus_simple.csv",
                        "contenido": "Afluencia diaria de Metrobús por línea",
                        "url": "https://datos.cdmx.gob.mx/dataset/afluencia-diaria-de-metrobus-cdmx",
                    },
                    {
                        "archivo": "data/extra/pobproy_quinq1.csv",
                        "contenido": "CONAPO, población municipal 1990–2040",
                        "url": "https://www.datos.gob.mx/dataset/proyecciones-de-poblacion",
                    },
                ],
            },
        },
        "extras": extras_json,
        "calidad": {
            "n_asentamientos_crudos": int(contexto["n_asent_crudo"]),
            "n_asentamientos_limpios": int(contexto["n_asent_limpio"]),
            "n_cp_problemas": int(contexto["n_cp_problemas"]),
            "chequeos_ok": bool(contexto["chequeos_ok"]),
        },
    }


def copiar_tecnocasa_dashboard(
    origen: Path | None = None,
    destino: Path | None = None,
) -> Path | None:
    """Copia el JSON de locales Tecnocasa al tablero si el archivo existe.

    Si falta, no falla: el resto del pipeline y el dashboard siguen funcionando.
    Copia bytes tal cual; no reescribe precios, m², coordenadas ni URLs.
    """
    fuente = Path(origen) if origen is not None else TECNOCASA_LOCALES_JSON
    if not fuente.exists():
        return None
    ruta = Path(destino) if destino is not None else DASHBOARD_TECNOCASA_JSON
    ruta.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(fuente, ruta)
    return ruta


def exportar_dashboard(contexto: dict, destino: Path | None = None) -> Path:
    """Escribe dashboard/public/data/dashboard_data.json y devuelve la ruta."""
    ruta = Path(destino) if destino is not None else DASHBOARD_DATA_PATH
    ruta.parent.mkdir(parents=True, exist_ok=True)
    payload = construir_payload(contexto)
    copiar_geojson_dashboard()
    copiar_tecnocasa_dashboard()
    ruta.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    return ruta
