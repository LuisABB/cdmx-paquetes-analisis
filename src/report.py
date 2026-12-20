"""Generación del reporte en español a partir de las tablas calculadas."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from src.config import MIN_UNIDADES_COLONIA, REPORT_PATH


def _md_tabla(df: pd.DataFrame, columnas: list[str], n: int | None = None) -> str:
    vista = df[columnas].copy()
    if n is not None:
        vista = vista.head(n)
    for col in vista.columns:
        if pd.api.types.is_float_dtype(vista[col]):
            vista[col] = vista[col].map(lambda x: f"{x:,.2f}" if pd.notna(x) else "")
        elif pd.api.types.is_integer_dtype(vista[col]):
            nombre = col.lower()
            if (
                nombre in {"anio", "anio_inicio", "anio_fin", "id_mes", "meses", "meses_comparados"}
                or "rank" in nombre
                or nombre.startswith("cluster")
            ):
                vista[col] = vista[col].map(lambda x: f"{int(x)}" if pd.notna(x) else "")
            else:
                vista[col] = vista[col].map(lambda x: f"{int(x):,}" if pd.notna(x) else "")
    encabezado = "| " + " | ".join(columnas) + " |"
    sep = "| " + " | ".join(["---"] * len(columnas)) + " |"
    filas = [
        "| " + " | ".join(str(v) for v in fila) + " |"
        for fila in vista.itertuples(index=False, name=None)
    ]
    return "\n".join([encabezado, sep, *filas])


def generar_reporte(contexto: dict) -> Path:
    """Escribe outputs/REPORTE_CDMX_PAQUETES.md con cifras del pipeline."""
    ranking = contexto["ranking_alcaldias"]
    sens = contexto["sensibilidad_alcaldias"]
    top_colonias = contexto["top_colonias"]
    calidad = contexto["chequeos"]
    outliers = contexto["outliers"]
    cluster = contexto["cluster"]
    censo = contexto["censo"]
    conapo = contexto["conapo_serie"]
    cambio = contexto["conapo_cambio"]
    etup_crec = contexto["etup_crecimiento_anual"]
    etup_part = contexto["etup_participacion"]
    extras = contexto["extras"]
    n_asent_crudo = contexto["n_asent_crudo"]
    n_asent_limpio = contexto["n_asent_limpio"]
    n_cp_problemas = contexto["n_cp_problemas"]
    indicadores = contexto["indicadores"]

    top_bal = ranking.sort_values("rank_balanceado").iloc[0]
    top_com = ranking.sort_values("rank_comercio_digital").iloc[0]
    top_den = ranking.sort_values("rank_densidad_poblacion").iloc[0]
    col_bal = top_colonias[top_colonias["escenario"] == "Balanceado"].nsmallest(1, "rank_escenario").iloc[0]

    pob_2020 = int(censo["poblacion_censo_2020"].sum())
    pob_2010 = int(censo["poblacion_censo_2010"].sum())
    conapo_2026 = conapo.loc[conapo["ANIO"] == 2026, "pob_mitad_anio"]
    conapo_2030 = conapo.loc[conapo["ANIO"] == 2030, "pob_mitad_anio"]
    diario_ultimo = cambio.iloc[-1]

    metro_2024 = etup_part[(etup_part["ANIO"] == 2024) & (etup_part["sistema"] == "Metro")]
    part_metro = float(metro_2024["participacion_pct"].iloc[0]) if not metro_2024.empty else float("nan")

    hogares_2025 = indicadores.loc[
        indicadores["indicador"].str.contains("Hogares con internet", na=False)
        & (indicadores["periodo_referencia"].astype(str) == "2025"),
        "valor",
    ]
    pct_hogares = float(hogares_2025.iloc[0]) if not hogares_2025.empty else None

    lineas = []
    lineas.append("# Reporte: ubicación de un local de recepción y entrega de paquetes en CDMX")
    lineas.append("")
    lineas.append(f"Generado automáticamente el {datetime.now().strftime('%Y-%m-%d %H:%M')} (hora local del equipo).")
    lineas.append("")
    lineas.append("Este reporte usa **únicamente** fuentes oficiales incluidas en `data/` (INEGI DENUE 11_2026, Censos 2010 y 2020, Marco Geoestadístico 2020, CONAPO e INEGI ETUP). No se imputan ni inventan cifras.")
    lineas.append("")
    lineas.append("## 1. Pregunta de análisis")
    lineas.append("")
    lineas.append("¿En qué alcaldías y colonias conviene evaluar un punto de recepción/entrega de paquetes, combinando demanda comercial, presencia digital aproximada, densidad y crecimiento poblacional, y competencia de mensajería/paquetería?")
    lineas.append("")
    lineas.append("## 2. Calidad de datos")
    lineas.append("")
    lineas.append(f"- Filas DENUE por asentamiento/CP (crudas): **{n_asent_crudo:,}**.")
    lineas.append(f"- Filas después de normalizar CP a 5 dígitos y agrupar duplicados: **{n_asent_limpio:,}**.")
    lineas.append(f"- Filas con CP no normalizable o fuera del rango 01000–16999: **{n_cp_problemas:,}** (se conservan en la auditoría; las no normalizables salen del ranking).")
    lineas.append(f"- Observaciones marcadas como outlier (IQR o |Z|>3): **{len(outliers):,}**. En alcaldías (n=16) el Z-score es descriptivo.")
    lineas.append("")
    lineas.append(_md_tabla(calidad, ["chequeo", "ok", "detalle"]))
    lineas.append("")
    lineas.append("## 3. Contexto oficial a nivel CDMX")
    lineas.append("")
    if pct_hogares is not None:
        lineas.append(f"- ENDUTIH 2025: **{pct_hogares:.1f}%** de hogares de CDMX con internet (INEGI, cifra publicada).")
    lineas.append(f"- Censo 2020: **{pob_2020:,}** habitantes en las 16 alcaldías (suma ITER). En 2010 eran **{pob_2010:,}**.")
    if not conapo_2026.empty:
        lineas.append(f"- CONAPO, población a mitad de 2026: **{int(conapo_2026.iloc[0]):,}**.")
    if not conapo_2030.empty:
        lineas.append(f"- CONAPO, población a mitad de 2030: **{int(conapo_2030.iloc[0]):,}**.")
    lineas.append(
        f"- Entre {diario_ultimo['periodo']}, el cambio promedio diario proyectado es **{diario_ultimo['cambio_promedio_diario']:.1f}** personas (CONAPO no publica conteos diarios; es el cambio anual dividido entre los días del intervalo)."
    )
    lineas.append("")
    lineas.append("Limitación: no existe un padrón público de tiendas 100% en línea por colonia. El campo WWW de DENUE (sitio web) es solo un proxy de presencia digital, y en este repositorio está disponible a nivel alcaldía.")
    lineas.append("")
    lineas.append("## 4. Índice Compuesto de Oportunidad — alcaldías")
    lineas.append("")
    lineas.append("Cada variable se escala Min-Max a [0, 1]. La competencia de paqueterías entra con signo negativo (más competencia, menos oportunidad). El índice se reporta en escala 0–100.")
    lineas.append("")
    lineas.append("Escenarios:")
    lineas.append("")
    lineas.append("- **Balanceado**: comercio, digital, densidad, población, crecimiento y competencia.")
    lineas.append("- **Enfoque Comercio/Digital**: peso alto en densidad comercial, comercio menor y % con sitio web.")
    lineas.append("- **Enfoque Densidad/Población**: peso alto en densidad, población y crecimiento 2010–2020.")
    lineas.append("")
    lineas.append(
        f"En el escenario balanceado lidera **{top_bal['alcaldia']}** (índice {top_bal['score_balanceado']:.2f}). "
        f"Con enfoque comercio/digital lidera **{top_com['alcaldia']}**. "
        f"Con enfoque densidad/población lidera **{top_den['alcaldia']}**."
    )
    lineas.append("")
    lineas.append(_md_tabla(
        ranking.sort_values("rank_balanceado"),
        [
            "rank_balanceado",
            "alcaldia",
            "score_balanceado",
            "rank_comercio_digital",
            "score_comercio_digital",
            "rank_densidad_poblacion",
            "score_densidad_poblacion",
            "pct_con_sitio_web",
            "paqueterias_por_10k_hab",
        ],
    ))
    lineas.append("")
    lineas.append("Sensibilidad (amplitud = diferencia entre el mejor y el peor lugar en los tres escenarios):")
    lineas.append("")
    lineas.append(_md_tabla(
        sens.sort_values("rank_balanceado"),
        ["alcaldia", "rank_balanceado", "rank_comercio_digital", "rank_densidad_poblacion", "amplitud_rank"],
    ))
    lineas.append("")
    lineas.append("![Ranking alcaldías](charts/01_ranking_alcaldias_balanceado.png)")
    lineas.append("")
    lineas.append("![Sensibilidad](charts/02_sensibilidad_ranking_alcaldias.png)")
    lineas.append("")
    lineas.append("![Comercio vs densidad](charts/13_comercio_vs_densidad.png)")
    lineas.append("")
    lineas.append("## 5. Top 30 colonias / asentamientos + código postal")
    lineas.append("")
    lineas.append(
        f"El ranking de colonias usa DENUE por asentamiento y CP. Entran unidades con al menos **{MIN_UNIDADES_COLONIA}** establecimientos. "
        "La presencia digital y la densidad son las de la alcaldía, porque el extracto por asentamiento no trae sitio web ni población de colonia."
    )
    lineas.append("")
    lineas.append(
        f"Primera colonia del escenario balanceado: **{col_bal['asentamiento']}**, CP **{col_bal['codigo_postal']}**, {col_bal['alcaldia']} "
        f"(índice {col_bal['score_escenario']:.2f}; {int(col_bal['unidades_total']):,} unidades DENUE)."
    )
    lineas.append("")
    top_bal_30 = top_colonias[top_colonias["escenario"] == "Balanceado"].sort_values("rank_escenario")
    lineas.append(_md_tabla(
        top_bal_30,
        [
            "rank_escenario",
            "asentamiento",
            "codigo_postal",
            "alcaldia",
            "unidades_total",
            "comercio_menor_46",
            "mensajeria_paqueteria_492",
            "score_escenario",
        ],
        n=30,
    ))
    lineas.append("")
    lineas.append("Los Top 30 de los otros dos escenarios están en `outputs/tables/top30_colonias_por_escenario.csv`.")
    lineas.append("")
    lineas.append("![Top colonias](charts/12_top_colonias_balanceado.png)")
    lineas.append("")
    lineas.append("## 6. Segmentación: K-Means, clustering jerárquico y PCA")
    lineas.append("")
    lineas.append(
        f"K-Means eligió **k = {cluster['k']}** por Silhouette Score (**{cluster['silhouette']:.3f}**), con variables estandarizadas (Z-score) y semilla 42."
    )
    lineas.append("")
    asig = cluster["asignacion"].sort_values(["cluster_kmeans", "alcaldia"])
    lineas.append(_md_tabla(asig, ["alcaldia", "cluster_kmeans", "cluster_jerarquico", "pca_1", "pca_2"]))
    lineas.append("")
    lineas.append("![Silhouette](charts/05_silhouette_kmeans.png)")
    lineas.append("")
    lineas.append("![PCA](charts/03_pca_clusters_alcaldias.png)")
    lineas.append("")
    lineas.append("![Dendrograma](charts/04_dendrograma_alcaldias.png)")
    lineas.append("")
    lineas.append("## 7. Transporte público — INEGI ETUP 2022–2025")
    lineas.append("")
    lineas.append(
        f"En 2024 el Metro concentró **{part_metro:.1f}%** de los pasajeros ETUP de los seis sistemas de CDMX. "
        "La serie mensual llega a marzo de 2025; ese año se compara solo enero–marzo contra el mismo trimestre de 2024."
    )
    lineas.append("")
    crec_total = etup_crec[etup_crec["sistema"] == "Total CDMX"]
    lineas.append(_md_tabla(
        crec_total,
        ["anio", "meses_comparados", "pasajeros", "pasajeros_anio_previo", "crecimiento_ia_pct", "nota"],
    ))
    lineas.append("")
    lineas.append("![ETUP mensual](charts/06_etup_pasajeros_mensuales.png)")
    lineas.append("")
    lineas.append("![Participación](charts/07_etup_participacion_anual.png)")
    lineas.append("")
    lineas.append("![Estacionalidad](charts/08_etup_estacionalidad.png)")
    lineas.append("")
    lineas.append("La ETUP no desagrega por estación. Si descargas la afluencia diaria de Metro y Metrobús, el pipeline agrega estaciones y líneas en la sección 9.")
    lineas.append("")
    lineas.append("## 8. Evolución poblacional")
    lineas.append("")
    lineas.append("Censo 2010–2020 por alcaldía (población, densidad y crecimiento):")
    lineas.append("")
    lineas.append(_md_tabla(
        censo,
        [
            "alcaldia",
            "poblacion_censo_2010",
            "poblacion_censo_2020",
            "densidad_2020_hab_km2",
            "cambio_pct_2010_2020",
            "tasa_crec_anual_pct_2010_2020",
        ],
    ))
    lineas.append("")
    lineas.append("CONAPO, entidad CDMX, cambio anual y diario promedio:")
    lineas.append("")
    lineas.append(_md_tabla(
        cambio,
        ["periodo", "pob_mitad_anio_inicio", "pob_mitad_anio_fin", "cambio_anual", "cambio_promedio_diario"],
    ))
    lineas.append("")
    lineas.append("![Cambio alcaldías](charts/09_poblacion_cambio_alcaldias.png)")
    lineas.append("")
    lineas.append("![CONAPO entidad](charts/10_conapo_poblacion_y_cambio_diario.png)")
    lineas.append("")
    lineas.append("![Pirámide](charts/11_piramide_conapo_2026.png)")
    lineas.append("")
    lineas.append("Las proyecciones CONAPO por edad y sexo incluidas en `data/raw/` cubren 2020–2026. Los indicadores demográficos sí llegan a 2030. La población por alcaldía 2021–2030 requiere el archivo municipal opcional.")
    lineas.append("")
    lineas.append("## 9. Datos extra opcionales")
    lineas.append("")
    for aviso in extras.get("avisos", []):
        lineas.append(f"- {aviso}")
    if extras.get("metro_disponible"):
        top_est = extras["tablas"]["metro_top_estaciones"]
        lineas.append("")
        lineas.append("Estaciones de Metro con mayor afluencia acumulada en el archivo descargado:")
        lineas.append("")
        lineas.append(_md_tabla(top_est, ["linea", "estacion", "afluencia"], n=15))
    if extras.get("metrobus_disponible"):
        lineas.append("")
        lineas.append("Afluencia acumulada por línea de Metrobús:")
        lineas.append("")
        lineas.append(_md_tabla(extras["tablas"]["metrobus_por_linea"], ["linea", "afluencia"]))
    if extras.get("conapo_municipal_disponible"):
        snap = extras["tablas"]["conapo_municipal_cdmx_ultimo_anio"].sort_values("poblacion", ascending=False)
        lineas.append("")
        lineas.append("Población CONAPO municipal, último año disponible:")
        lineas.append("")
        cols = [c for c in ["cve_alcaldia", "alcaldia", "anio", "poblacion"] if c in snap.columns]
        lineas.append(_md_tabla(snap, cols))
    lineas.append("")
    lineas.append("## 10. Cómo leer estos resultados")
    lineas.append("")
    lineas.append("- El índice ordena evidencia pública; no sustituye renta, seguridad, accesibilidad peatonal ni negociación del local.")
    lineas.append("- DENUE 11_2026 cuenta establecimientos, no ventas ni volumen de paquetes.")
    lineas.append("- El Censo 2020 es el último conteo; para años posteriores a nivel entidad se usa CONAPO.")
    lineas.append("- Un CP puede repetirse en varias colonias; el ranking conserva asentamiento + CP + alcaldía, sumando los tipos DENUE (colonia, barrio, pueblo, etc.).")
    lineas.append("")
    lineas.append("Tablas completas: `outputs/tables/`. Gráficas: `outputs/charts/`. Fuentes: `data/raw/SOURCES.md` y `data/raw/sources.json`.")
    lineas.append("")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lineas), encoding="utf-8")
    return REPORT_PATH
