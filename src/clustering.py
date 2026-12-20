"""Segmentación de alcaldías: K-Means, clustering jerárquico y PCA 2D."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score

from src.config import RANDOM_STATE, VARS_CLUSTER
from src.features import matriz_escalada


def elegir_k_silhouette(
    X: np.ndarray, k_min: int = 2, k_max: int = 6
) -> tuple[int, pd.DataFrame]:
    """Prueba k y elige el de mayor Silhouette Score."""
    filas = []
    mejor_k, mejor_s = k_min, -1.0
    n = X.shape[0]
    k_max = min(k_max, n - 1)
    for k in range(k_min, k_max + 1):
        modelo = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE)
        etiquetas = modelo.fit_predict(X)
        sil = float(silhouette_score(X, etiquetas))
        filas.append({"k": k, "silhouette": round(sil, 6), "inercia": float(modelo.inertia_)})
        if sil > mejor_s:
            mejor_k, mejor_s = k, sil
    return mejor_k, pd.DataFrame(filas)


def segmentar_alcaldias(features: pd.DataFrame) -> dict[str, pd.DataFrame | int | float]:
    """K-Means con k elegido por silhouette, jerárquico Ward y PCA 2D."""
    X = matriz_escalada(features, VARS_CLUSTER, metodo="z")
    k, tabla_sil = elegir_k_silhouette(X)
    kmeans = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE)
    etiquetas_km = kmeans.fit_predict(X)
    sil_final = float(silhouette_score(X, etiquetas_km))

    Z = linkage(X, method="ward")
    etiquetas_jer = fcluster(Z, t=k, criterion="maxclust")

    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(X)

    asignacion = features[["cve_alcaldia", "alcaldia"]].copy()
    asignacion["cluster_kmeans"] = etiquetas_km + 1
    asignacion["cluster_jerarquico"] = etiquetas_jer
    asignacion["pca_1"] = coords[:, 0]
    asignacion["pca_2"] = coords[:, 1]
    for col in VARS_CLUSTER:
        asignacion[col] = features[col].to_numpy()

    cargas = pd.DataFrame(
        pca.components_.T,
        index=VARS_CLUSTER,
        columns=["pca_1", "pca_2"],
    ).reset_index(names="variable")

    perfil = (
        asignacion.groupby("cluster_kmeans", as_index=False)[VARS_CLUSTER]
        .mean()
        .round(4)
    )
    perfil["n_alcaldias"] = asignacion.groupby("cluster_kmeans").size().to_numpy()

    return {
        "k": k,
        "silhouette": sil_final,
        "silhouette_por_k": tabla_sil,
        "asignacion": asignacion,
        "pca_cargas": cargas,
        "pca_varianza": pd.DataFrame(
            {
                "componente": ["pca_1", "pca_2"],
                "varianza_explicada": pca.explained_variance_ratio_,
            }
        ),
        "perfil_clusters": perfil,
        "linkage": Z,
        "X": X,
    }
