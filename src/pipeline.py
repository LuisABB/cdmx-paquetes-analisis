"""Orquestación del pipeline completo."""

from __future__ import annotations

import pandas as pd

from src.charts import (
    grafica_comercio_vs_densidad,
    grafica_conapo_entidad,
    grafica_dendrograma,
    grafica_estacionalidad,
    grafica_participacion,
    grafica_pca,
    grafica_piramide,
    grafica_poblacion_alcaldias,
    grafica_ranking_alcaldias,
    grafica_sensibilidad_alcaldias,
    grafica_silhouette,
    grafica_top_colonias,
    grafica_transporte_mensual,
)
from src.cleaning import (
    limpiar_conapo_cambio,
    limpiar_conapo_edad_sexo,
    limpiar_conapo_indicadores,
    limpiar_denue_alcaldia,
    limpiar_denue_asentamiento,
    limpiar_etup_anual,
    limpiar_etup_mensual,
    limpiar_indicadores_publicados,
    limpiar_poblacion_alcaldia,
)
from src.clustering import segmentar_alcaldias
from src.config import DASHBOARD_TECNOCASA_JSON, FILES
from src.dashboard_export import exportar_dashboard
from src.extra import cargar_extras
from src.features import (
    agregar_colonia_cp,
    construir_features_alcaldia,
    construir_features_colonia,
)
from src.io_utils import asegurar_directorios, guardar_tabla, leer_csv, verificar_entradas
from src.opportunity import ranking_alcaldias, ranking_colonias
from src.population import piramide_grupos, resumen_censo_alcaldias, serie_conapo_entidad
from src.quality import (
    auditoria_cruzada_denue,
    chequeos_estructurales,
    resumen_nulos,
    tabla_outliers,
)
from src.report import generar_reporte
from src.transport import (
    crecimiento_anual_comparable,
    crecimiento_interanual,
    estacionalidad,
    evolucion_mensual,
    participacion_anual,
)


def ejecutar() -> dict:
    """Corre limpieza, análisis, gráficas y reporte. Devuelve un resumen."""
    asegurar_directorios()
    verificar_entradas()

    denue_alc_raw = leer_csv(FILES["denue_alcaldia"], dtype={"cve_alcaldia": str})
    denue_asent_raw = leer_csv(
        FILES["denue_asentamiento"],
        dtype={"cve_alcaldia": str, "codigo_postal": str},
    )
    pob_raw = leer_csv(FILES["poblacion_alcaldia"], dtype={"cve_alcaldia": str})
    etup_m_raw = leer_csv(FILES["etup_mensual"])
    etup_a_raw = leer_csv(FILES["etup_anual"])
    conapo_ind_raw = leer_csv(FILES["conapo_indicadores"])
    conapo_edad_raw = leer_csv(FILES["conapo_edad_sexo"])
    conapo_cambio_raw = leer_csv(FILES["conapo_cambio"])
    indicadores_raw = leer_csv(FILES["indicadores_publicados"])

    denue_alc = limpiar_denue_alcaldia(denue_alc_raw)
    denue_asent, cp_problemas = limpiar_denue_asentamiento(denue_asent_raw)
    poblacion = limpiar_poblacion_alcaldia(pob_raw)
    etup_m = limpiar_etup_mensual(etup_m_raw)
    etup_a = limpiar_etup_anual(etup_a_raw)
    conapo_ind = limpiar_conapo_indicadores(conapo_ind_raw)
    conapo_edad = limpiar_conapo_edad_sexo(conapo_edad_raw)
    conapo_cambio = limpiar_conapo_cambio(conapo_cambio_raw)
    indicadores = limpiar_indicadores_publicados(indicadores_raw)

    nulos = [
        resumen_nulos(denue_alc, "denue_alcaldia"),
        resumen_nulos(denue_asent_raw, "denue_asentamiento_crudo"),
        resumen_nulos(poblacion, "poblacion_alcaldia"),
        resumen_nulos(etup_m, "etup_mensual"),
        resumen_nulos(conapo_ind, "conapo_indicadores"),
    ]
    guardar_tabla(pd.concat(nulos, ignore_index=True), "auditoria_nulos.csv")
    guardar_tabla(cp_problemas, "auditoria_codigos_postales.csv")
    guardar_tabla(denue_asent, "denue_asentamiento_cp_normalizado.csv")

    outliers = tabla_outliers(
        denue_alc,
        [
            "unidades_economicas_total",
            "comercio_menor_46",
            "mensajeria_paqueteria_492",
            "pct_con_sitio_web",
        ],
        ["cve_alcaldia", "alcaldia"],
        "denue_alcaldia",
    )
    outliers_pob = tabla_outliers(
        poblacion,
        ["poblacion_censo_2020", "densidad_2020_hab_km2", "tasa_crec_anual_pct_2010_2020"],
        ["cve_alcaldia", "alcaldia"],
        "poblacion_alcaldia",
    )
    outliers_asent = tabla_outliers(
        denue_asent,
        ["unidades_total", "comercio_menor_46", "mensajeria_paqueteria_492"],
        ["cve_alcaldia", "asentamiento", "codigo_postal"],
        "denue_asentamiento",
    )
    outliers_todo = pd.concat([outliers, outliers_pob, outliers_asent], ignore_index=True)
    guardar_tabla(outliers_todo, "auditoria_outliers.csv")

    cruce = auditoria_cruzada_denue(denue_alc, denue_asent)
    guardar_tabla(cruce, "auditoria_cruce_denue_alcaldia_asentamiento.csv")
    chequeos = chequeos_estructurales(
        denue_alc, denue_asent_raw, denue_asent, poblacion, etup_m
    )
    guardar_tabla(chequeos, "auditoria_chequeos.csv")
    if not bool(chequeos["ok"].all()):
        fallidos = chequeos.loc[~chequeos["ok"], "chequeo"].tolist()
        raise RuntimeError(f"Fallaron chequeos de calidad: {fallidos}")

    features_alc = construir_features_alcaldia(denue_alc, poblacion)
    colonias_cp = agregar_colonia_cp(denue_asent)
    guardar_tabla(colonias_cp, "denue_colonia_cp_agregado.csv")
    features_col = construir_features_colonia(colonias_cp, features_alc)
    guardar_tabla(features_alc, "features_alcaldia.csv")
    guardar_tabla(features_col, "features_colonia.csv")

    ranking_alc, sensibilidad = ranking_alcaldias(features_alc)
    ranking_col, top_colonias = ranking_colonias(features_col, top_n=30)
    guardar_tabla(ranking_alc, "ranking_alcaldias_escenarios.csv")
    guardar_tabla(sensibilidad, "sensibilidad_ranking_alcaldias.csv")
    guardar_tabla(ranking_col, "ranking_colonias_completo.csv")
    guardar_tabla(top_colonias, "top30_colonias_por_escenario.csv")

    cluster = segmentar_alcaldias(features_alc)
    guardar_tabla(cluster["silhouette_por_k"], "kmeans_silhouette_por_k.csv")
    guardar_tabla(cluster["asignacion"], "clusters_alcaldias.csv")
    guardar_tabla(cluster["pca_cargas"], "pca_cargas.csv")
    guardar_tabla(cluster["pca_varianza"], "pca_varianza.csv")
    guardar_tabla(cluster["perfil_clusters"], "perfil_clusters_kmeans.csv")

    mensual = evolucion_mensual(etup_m)
    participacion = participacion_anual(etup_a)
    crec_mensual = crecimiento_interanual(etup_m)
    crec_anual = crecimiento_anual_comparable(etup_m)
    estac = estacionalidad(etup_m)
    guardar_tabla(mensual, "etup_pasajeros_mensual.csv")
    guardar_tabla(participacion, "etup_participacion_anual.csv")
    guardar_tabla(crec_mensual, "etup_crecimiento_interanual_mensual.csv")
    guardar_tabla(crec_anual, "etup_crecimiento_anual_comparable.csv")
    guardar_tabla(estac, "etup_estacionalidad.csv")

    censo = resumen_censo_alcaldias(poblacion)
    serie = serie_conapo_entidad(conapo_ind)
    anio_piramide = int(conapo_edad["ANIO"].max())
    piramide = piramide_grupos(conapo_edad, anio_piramide)
    guardar_tabla(censo, "poblacion_censo_alcaldias_2010_2020.csv")
    guardar_tabla(serie, "conapo_indicadores_cdmx_2010_2030.csv")
    guardar_tabla(conapo_cambio, "conapo_cambio_anual_diario_2020_2030.csv")
    guardar_tabla(piramide, f"conapo_piramide_{anio_piramide}.csv")
    guardar_tabla(indicadores, "indicadores_nivel_cdmx_publicados.csv")

    extras = cargar_extras()
    for nombre, tabla in extras.get("tablas", {}).items():
        guardar_tabla(tabla, f"extra_{nombre}.csv")

    grafica_ranking_alcaldias(ranking_alc)
    grafica_sensibilidad_alcaldias(sensibilidad)
    grafica_pca(cluster["asignacion"], cluster["pca_varianza"])
    grafica_dendrograma(cluster["linkage"], features_alc["alcaldia"].tolist())
    grafica_silhouette(cluster["silhouette_por_k"], cluster["k"])
    grafica_transporte_mensual(mensual)
    grafica_participacion(participacion)
    grafica_estacionalidad(estac)
    grafica_poblacion_alcaldias(censo)
    grafica_conapo_entidad(conapo_cambio)
    grafica_piramide(piramide, anio_piramide)
    grafica_top_colonias(top_colonias)
    grafica_comercio_vs_densidad(features_alc)

    reporte = generar_reporte(
        {
            "ranking_alcaldias": ranking_alc,
            "sensibilidad_alcaldias": sensibilidad,
            "top_colonias": top_colonias,
            "chequeos": chequeos,
            "outliers": outliers_todo,
            "cluster": cluster,
            "censo": censo,
            "conapo_serie": serie,
            "conapo_cambio": conapo_cambio,
            "etup_crecimiento_anual": crec_anual,
            "etup_participacion": participacion,
            "extras": extras,
            "n_asent_crudo": len(denue_asent_raw),
            "n_asent_limpio": len(denue_asent),
            "n_cp_problemas": len(cp_problemas),
            "indicadores": indicadores,
        }
    )

    dashboard_json = exportar_dashboard(
        {
            "features_alcaldia": features_alc,
            "ranking_alcaldias": ranking_alc,
            "sensibilidad_alcaldias": sensibilidad,
            "ranking_colonias": ranking_col,
            "cluster": cluster,
            "etup_mensual": mensual,
            "etup_participacion": participacion,
            "etup_estacionalidad": estac,
            "etup_crecimiento_anual": crec_anual,
            "etup_crecimiento_mensual": crec_mensual,
            "censo": censo,
            "conapo_serie": serie,
            "conapo_cambio": conapo_cambio,
            "piramide": piramide,
            "anio_piramide": anio_piramide,
            "indicadores": indicadores,
            "extras": extras,
            "n_asent_crudo": len(denue_asent_raw),
            "n_asent_limpio": len(denue_asent),
            "n_cp_problemas": len(cp_problemas),
            "chequeos_ok": bool(chequeos["ok"].all()),
        }
    )

    return {
        "reporte": str(reporte),
        "dashboard_json": str(dashboard_json),
        "k_clusters": cluster["k"],
        "silhouette": cluster["silhouette"],
        "lider_balanceado": ranking_alc.sort_values("rank_balanceado").iloc[0]["alcaldia"],
        "extras": extras["avisos"],
        "chequeos_ok": bool(chequeos["ok"].all()),
        "tecnocasa_json": (
            str(DASHBOARD_TECNOCASA_JSON) if DASHBOARD_TECNOCASA_JSON.exists() else None
        ),
    }
