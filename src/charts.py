"""Generación de gráficas PNG para el reporte."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.cluster.hierarchy import dendrogram

from src.config import CHARTS_DIR

sns.set_theme(style="whitegrid", context="talk")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120


def _guardar(fig: plt.Figure, nombre: str) -> Path:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    destino = CHARTS_DIR / nombre
    fig.tight_layout()
    fig.savefig(destino, bbox_inches="tight")
    plt.close(fig)
    return destino


def grafica_ranking_alcaldias(ranking: pd.DataFrame) -> Path:
    orden = ranking.sort_values("score_balanceado", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.barh(orden["alcaldia"], orden["score_balanceado"], color="#1f4e79")
    ax.set_xlabel("Índice de oportunidad (0–100)")
    ax.set_title("Ranking de alcaldías — escenario Balanceado")
    return _guardar(fig, "01_ranking_alcaldias_balanceado.png")


def grafica_sensibilidad_alcaldias(sens: pd.DataFrame) -> Path:
    plot = sens.melt(
        id_vars=["alcaldia"],
        value_vars=["rank_balanceado", "rank_comercio_digital", "rank_densidad_poblacion"],
        var_name="escenario",
        value_name="rank",
    )
    plot["escenario"] = plot["escenario"].map(
        {
            "rank_balanceado": "Balanceado",
            "rank_comercio_digital": "Comercio/Digital",
            "rank_densidad_poblacion": "Densidad/Población",
        }
    )
    fig, ax = plt.subplots(figsize=(12, 8))
    sns.lineplot(data=plot, x="escenario", y="rank", hue="alcaldia", marker="o", ax=ax, legend=True)
    ax.invert_yaxis()
    ax.set_ylabel("Lugar (1 = mayor oportunidad)")
    ax.set_xlabel("")
    ax.set_title("Sensibilidad del ranking de alcaldías")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    return _guardar(fig, "02_sensibilidad_ranking_alcaldias.png")


def grafica_pca(asignacion: pd.DataFrame, varianza: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.scatterplot(
        data=asignacion,
        x="pca_1",
        y="pca_2",
        hue="cluster_kmeans",
        palette="tab10",
        s=120,
        ax=ax,
    )
    for _, fila in asignacion.iterrows():
        ax.annotate(fila["alcaldia"], (fila["pca_1"], fila["pca_2"]), fontsize=8, xytext=(4, 4), textcoords="offset points")
    v1 = float(varianza.loc[varianza["componente"] == "pca_1", "varianza_explicada"].iloc[0]) * 100
    v2 = float(varianza.loc[varianza["componente"] == "pca_2", "varianza_explicada"].iloc[0]) * 100
    ax.set_xlabel(f"PCA 1 ({v1:.1f}% var.)")
    ax.set_ylabel(f"PCA 2 ({v2:.1f}% var.)")
    ax.set_title("Alcaldías en el plano PCA (K-Means)")
    return _guardar(fig, "03_pca_clusters_alcaldias.png")


def grafica_dendrograma(linkage_matrix: np.ndarray, etiquetas: list[str]) -> Path:
    fig, ax = plt.subplots(figsize=(12, 7))
    dendrogram(linkage_matrix, labels=etiquetas, leaf_rotation=75, ax=ax)
    ax.set_title("Clustering jerárquico de alcaldías (Ward)")
    ax.set_ylabel("Distancia")
    return _guardar(fig, "04_dendrograma_alcaldias.png")


def grafica_silhouette(tabla: pd.DataFrame, k_elegido: int) -> Path:
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(tabla["k"], tabla["silhouette"], marker="o", color="#1f4e79")
    ax.axvline(k_elegido, color="#c0392b", linestyle="--", label=f"k elegido = {k_elegido}")
    ax.set_xlabel("Número de clusters k")
    ax.set_ylabel("Silhouette Score")
    ax.set_title("Selección de k para K-Means")
    ax.legend()
    return _guardar(fig, "05_silhouette_kmeans.png")


def grafica_transporte_mensual(mensual: pd.DataFrame) -> Path:
    datos = mensual[mensual["sistema"] != "Total CDMX"]
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.lineplot(data=datos, x="fecha", y="pasajeros", hue="sistema", ax=ax)
    ax.set_title("Pasajeros mensuales por sistema — INEGI ETUP")
    ax.set_xlabel("Mes")
    ax.set_ylabel("Pasajeros transportados")
    ax.legend(title="Sistema", fontsize=9)
    return _guardar(fig, "06_etup_pasajeros_mensuales.png")


def grafica_participacion(anual: pd.DataFrame) -> Path:
    datos = anual[anual["meses"] == 12]
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=datos, x="ANIO", y="participacion_pct", hue="sistema", ax=ax)
    ax.set_title("Participación anual por sistema (años completos)")
    ax.set_xlabel("Año")
    ax.set_ylabel("% del total de pasajeros")
    ax.legend(title="Sistema", fontsize=9)
    return _guardar(fig, "07_etup_participacion_anual.png")


def grafica_estacionalidad(estac: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.lineplot(
        data=estac,
        x="ID_MES",
        y="indice_estacional_promedio",
        hue="sistema",
        marker="o",
        ax=ax,
    )
    ax.axhline(1.0, color="gray", linestyle="--", linewidth=1)
    ax.set_xticks(range(1, 13))
    ax.set_title("Estacionalidad promedio 2022–2024 (1 = mes típico)")
    ax.set_xlabel("Mes")
    ax.set_ylabel("Índice estacional")
    ax.legend(title="Sistema", fontsize=8)
    return _guardar(fig, "08_etup_estacionalidad.png")


def grafica_poblacion_alcaldias(censo: pd.DataFrame) -> Path:
    orden = censo.sort_values("cambio_pct_2010_2020")
    fig, ax = plt.subplots(figsize=(11, 8))
    colores = ["#c0392b" if v < 0 else "#1f4e79" for v in orden["cambio_pct_2010_2020"]]
    ax.barh(orden["alcaldia"], orden["cambio_pct_2010_2020"], color=colores)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Cambio porcentual 2010–2020")
    ax.set_title("Crecimiento poblacional por alcaldía — Censos INEGI")
    return _guardar(fig, "09_poblacion_cambio_alcaldias.png")


def grafica_conapo_entidad(cambio: pd.DataFrame) -> Path:
    fig, ax1 = plt.subplots(figsize=(11, 6))
    ax1.plot(cambio["anio_fin"], cambio["pob_mitad_anio_fin"], marker="o", color="#1f4e79")
    ax1.set_ylabel("Población a mitad de año")
    ax1.set_xlabel("Año")
    ax2 = ax1.twinx()
    ax2.bar(cambio["anio_fin"], cambio["cambio_promedio_diario"], alpha=0.35, color="#c0392b")
    ax2.set_ylabel("Cambio promedio diario")
    ax1.set_title("CDMX: población CONAPO y cambio diario promedio 2020–2030")
    return _guardar(fig, "10_conapo_poblacion_y_cambio_diario.png")


def grafica_piramide(piramide: pd.DataFrame, anio: int) -> Path:
    fig, ax = plt.subplots(figsize=(9, 8))
    y = np.arange(len(piramide))
    hombres = piramide["Hombres"].to_numpy() if "Hombres" in piramide.columns else np.zeros(len(piramide))
    mujeres = piramide["Mujeres"].to_numpy() if "Mujeres" in piramide.columns else np.zeros(len(piramide))
    ax.barh(y, -hombres, color="#1f4e79", label="Hombres")
    ax.barh(y, mujeres, color="#c0392b", label="Mujeres")
    ax.set_yticks(y)
    ax.set_yticklabels(piramide["grupo"].astype(str))
    ax.set_xlabel("Población")
    ax.set_title(f"Estructura por edad y sexo — CONAPO {anio}")
    ax.legend()
    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(lambda v, _pos: f"{abs(int(v)):,}")
    )
    return _guardar(fig, f"11_piramide_conapo_{anio}.png")


def grafica_top_colonias(top: pd.DataFrame) -> Path:
    datos = top[top["escenario"] == "Balanceado"].nsmallest(15, "rank_escenario")
    datos = datos.sort_values("score_escenario")
    fig, ax = plt.subplots(figsize=(12, 8))
    etiquetas = datos["asentamiento"] + " · CP " + datos["codigo_postal"].astype(str)
    ax.barh(etiquetas, datos["score_escenario"], color="#1f4e79")
    ax.set_xlabel("Índice de oportunidad (0–100)")
    ax.set_title("Top 15 colonias/asentamientos — escenario Balanceado")
    return _guardar(fig, "12_top_colonias_balanceado.png")


def grafica_comercio_vs_densidad(features: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.scatterplot(
        data=features,
        x="densidad_2020_hab_km2",
        y="densidad_comercial_km2",
        size="poblacion_censo_2020",
        hue="pct_con_sitio_web",
        palette="viridis",
        sizes=(80, 400),
        ax=ax,
    )
    for _, fila in features.iterrows():
        ax.annotate(fila["alcaldia"], (fila["densidad_2020_hab_km2"], fila["densidad_comercial_km2"]), fontsize=7)
    ax.set_xlabel("Densidad poblacional 2020 (hab/km²)")
    ax.set_ylabel("Densidad comercial (establecimientos/km²)")
    ax.set_title("Comercio, densidad y presencia web por alcaldía")
    return _guardar(fig, "13_comercio_vs_densidad.png")
