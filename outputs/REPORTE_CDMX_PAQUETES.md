# Reporte: ubicación de un local de recepción y entrega de paquetes en CDMX

Generado automáticamente el 2026-12-20 16:35 (hora local del equipo).

Este reporte usa **únicamente** fuentes oficiales incluidas en `data/` (INEGI DENUE 11_2026, Censos 2010 y 2020, Marco Geoestadístico 2020, CONAPO e INEGI ETUP). No se imputan ni inventan cifras.

## 1. Pregunta de análisis

¿En qué alcaldías y colonias conviene evaluar un punto de recepción/entrega de paquetes, combinando demanda comercial, presencia digital aproximada, densidad y crecimiento poblacional, y competencia de mensajería/paquetería?

## 2. Calidad de datos

- Filas DENUE por asentamiento/CP (crudas): **11,992**.
- Filas después de normalizar CP a 5 dígitos y agrupar duplicados: **10,700**.
- Filas con CP no normalizable o fuera del rango 01000–16999: **110** (se conservan en la auditoría; las no normalizables salen del ranking).
- Observaciones marcadas como outlier (IQR o |Z|>3): **3,566**. En alcaldías (n=16) el Z-score es descriptivo.

| chequeo | ok | detalle |
| --- | --- | --- |
| 16 alcaldias DENUE | True | n=16 |
| 16 alcaldias poblacion | True | n=16 |
| DENUE total 463740 | True | suma=463740 |
| filas asentamiento crudas 11992 | True | n=11992 |
| suma asentamientos = total DENUE | True | suma_asent=463740, total=463740 |
| CP de 5 digitos | True | todos los CP agrupados tienen 5 caracteres |
| ETUP 6 sistemas | True | sistemas=['Cablebús', 'Metro', 'Metrobús', 'RTP', 'Tren Ligero', 'Trolebús'] |
| claves alcaldia coinciden DENUE-poblacion | True | interseccion de CVE |

## 3. Contexto oficial a nivel CDMX

- ENDUTIH 2025: **90.5%** de hogares de CDMX con internet (INEGI, cifra publicada).
- Censo 2020: **9,209,944** habitantes en las 16 alcaldías (suma ITER). En 2010 eran **8,851,080**.
- CONAPO, población a mitad de 2026: **9,159,966**.
- CONAPO, población a mitad de 2030: **9,032,705**.
- Entre 1 jul 2029 - 1 jul 2030, el cambio promedio diario proyectado es **-98.4** personas (CONAPO no publica conteos diarios; es el cambio anual dividido entre los días del intervalo).

Limitación: no existe un padrón público de tiendas 100% en línea por colonia. El campo WWW de DENUE (sitio web) es solo un proxy de presencia digital, y en este repositorio está disponible a nivel alcaldía.

## 4. Índice Compuesto de Oportunidad — alcaldías

Cada variable se escala Min-Max a [0, 1]. La competencia de paqueterías entra con signo negativo (más competencia, menos oportunidad). El índice se reporta en escala 0–100.

Escenarios:

- **Balanceado**: comercio, digital, densidad, población, crecimiento y competencia.
- **Enfoque Comercio/Digital**: peso alto en densidad comercial, comercio menor y % con sitio web.
- **Enfoque Densidad/Población**: peso alto en densidad, población y crecimiento 2010–2020.

En el escenario balanceado lidera **Iztapalapa** (índice 64.49). Con enfoque comercio/digital lidera **Cuauhtémoc**. Con enfoque densidad/población lidera **Iztapalapa**.

| rank_balanceado | alcaldia | score_balanceado | rank_comercio_digital | score_comercio_digital | rank_densidad_poblacion | score_densidad_poblacion | pct_con_sitio_web | paqueterias_por_10k_hab |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Iztapalapa | 64.49 | 2 | 59.04 | 1 | 73.11 | 4.75 | 0.40 |
| 2 | Cuauhtémoc | 58.45 | 1 | 74.62 | 5 | 52.81 | 14.43 | 2.95 |
| 3 | Benito Juárez | 50.11 | 3 | 46.90 | 2 | 56.36 | 27.17 | 1.70 |
| 4 | Gustavo A. Madero | 46.74 | 4 | 42.21 | 4 | 53.65 | 7.10 | 0.63 |
| 5 | Iztacalco | 43.31 | 7 | 35.62 | 3 | 55.36 | 7.54 | 0.84 |
| 6 | Venustiano Carranza | 41.87 | 6 | 41.06 | 6 | 45.20 | 6.14 | 1.24 |
| 7 | Miguel Hidalgo | 41.86 | 5 | 41.34 | 10 | 38.90 | 27.24 | 1.79 |
| 8 | Álvaro Obregón | 40.02 | 10 | 33.80 | 8 | 41.08 | 14.40 | 0.49 |
| 9 | Azcapotzalco | 39.54 | 9 | 34.32 | 7 | 45.19 | 11.76 | 0.86 |
| 10 | Coyoacán | 37.49 | 8 | 34.75 | 9 | 40.60 | 12.57 | 0.73 |
| 11 | Cuajimalpa de Morelos | 35.67 | 11 | 26.18 | 12 | 32.58 | 15.93 | 0.69 |
| 12 | Tlalpan | 34.41 | 12 | 25.94 | 13 | 32.40 | 8.92 | 0.33 |
| 13 | Tláhuac | 33.76 | 14 | 23.42 | 11 | 34.83 | 3.53 | 0.15 |
| 14 | Xochimilco | 32.90 | 13 | 24.45 | 14 | 32.03 | 3.71 | 0.18 |
| 15 | Milpa Alta | 30.10 | 16 | 15.16 | 15 | 30.00 | 1.73 | 0.00 |
| 16 | La Magdalena Contreras | 28.83 | 15 | 22.07 | 16 | 26.64 | 6.60 | 0.12 |

Sensibilidad (amplitud = diferencia entre el mejor y el peor lugar en los tres escenarios):

| alcaldia | rank_balanceado | rank_comercio_digital | rank_densidad_poblacion | amplitud_rank |
| --- | --- | --- | --- | --- |
| Iztapalapa | 1 | 2 | 1 | 1 |
| Cuauhtémoc | 2 | 1 | 5 | 4 |
| Benito Juárez | 3 | 3 | 2 | 1 |
| Gustavo A. Madero | 4 | 4 | 4 | 0 |
| Iztacalco | 5 | 7 | 3 | 4 |
| Venustiano Carranza | 6 | 6 | 6 | 0 |
| Miguel Hidalgo | 7 | 5 | 10 | 5 |
| Álvaro Obregón | 8 | 10 | 8 | 2 |
| Azcapotzalco | 9 | 9 | 7 | 2 |
| Coyoacán | 10 | 8 | 9 | 2 |
| Cuajimalpa de Morelos | 11 | 11 | 12 | 1 |
| Tlalpan | 12 | 12 | 13 | 1 |
| Tláhuac | 13 | 14 | 11 | 3 |
| Xochimilco | 14 | 13 | 14 | 1 |
| Milpa Alta | 15 | 16 | 15 | 1 |
| La Magdalena Contreras | 16 | 15 | 16 | 1 |

![Ranking alcaldías](charts/01_ranking_alcaldias_balanceado.png)

![Sensibilidad](charts/02_sensibilidad_ranking_alcaldias.png)

![Comercio vs densidad](charts/13_comercio_vs_densidad.png)

## 5. Top 30 colonias / asentamientos + código postal

El ranking de colonias usa DENUE por asentamiento y CP. Entran unidades con al menos **30** establecimientos. La presencia digital y la densidad son las de la alcaldía, porque el extracto por asentamiento no trae sitio web ni población de colonia.

Primera colonia del escenario balanceado: **CENTRO**, CP **06000**, Cuauhtémoc (índice 82.51; 10,341 unidades DENUE).

| rank_escenario | asentamiento | codigo_postal | alcaldia | unidades_total | comercio_menor_46 | mensajeria_paqueteria_492 | score_escenario |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | CENTRO | 06000 | Cuauhtémoc | 10,341 | 7,279 | 19 | 82.51 |
| 2 | NARVARTE PONIENTE | 03020 | Benito Juárez | 1,561 | 488 | 9 | 76.65 |
| 3 | AGRÍCOLA ORIENTAL | 08500 | Iztacalco | 4,378 | 1,889 | 5 | 76.10 |
| 4 | ALAMOS | 03400 | Benito Juárez | 1,069 | 365 | 2 | 74.11 |
| 5 | CENTRO | 06010 | Cuauhtémoc | 4,926 | 3,122 | 8 | 73.18 |
| 6 | DEL VALLE NORTE | 03103 | Benito Juárez | 962 | 284 | 2 | 72.70 |
| 7 | SAN PEDRO DE LOS PINOS | 03800 | Benito Juárez | 822 | 280 | 3 | 72.07 |
| 8 | CENTRO | 06020 | Cuauhtémoc | 3,735 | 3,040 | 17 | 72.04 |
| 9 | TACUBA | 11410 | Miguel Hidalgo | 1,520 | 826 | 1 | 71.92 |
| 10 | MIXCOAC | 03910 | Benito Juárez | 637 | 304 | 1 | 71.59 |
| 11 | MORELOS | 06200 | Cuauhtémoc | 3,665 | 2,811 | 0 | 71.59 |
| 12 | DEL VALLE CENTRO | 03100 | Benito Juárez | 1,021 | 194 | 1 | 71.55 |
| 13 | PORTALES NORTE | 03300 | Benito Juárez | 689 | 239 | 0 | 70.98 |
| 14 | NÁPOLES | 03810 | Benito Juárez | 1,146 | 151 | 4 | 70.93 |
| 15 | SAN SIMÓN TICUMAC | 03660 | Benito Juárez | 573 | 279 | 2 | 70.85 |
| 16 | NARVARTE ORIENTE | 03023 | Benito Juárez | 758 | 207 | 5 | 70.56 |
| 17 | SAN SIMÓN TICUMAC | 03300 | Benito Juárez | 410 | 325 | 0 | 70.38 |
| 18 | DEL VALLE SUR | 03100 | Benito Juárez | 821 | 158 | 2 | 70.06 |
| 19 | CENTRAL DE ABASTO | 09040 | Iztapalapa | 7,666 | 5,276 | 3 | 70.02 |
| 20 | SANTA CRUZ ATOYAC | 03310 | Benito Juárez | 591 | 199 | 1 | 69.76 |
| 21 | NATIVITAS | 03500 | Benito Juárez | 547 | 202 | 2 | 69.50 |
| 22 | TACUBAYA | 11870 | Miguel Hidalgo | 1,168 | 611 | 0 | 69.29 |
| 23 | AGRÍCOLA PANTITLAN | 08100 | Iztacalco | 2,569 | 1,155 | 3 | 69.28 |
| 24 | MODERNA | 03510 | Benito Juárez | 549 | 182 | 0 | 69.26 |
| 25 | ZONA CENTRO | 15810 | Venustiano Carranza | 4,070 | 3,333 | 0 | 69.05 |
| 26 | PORTALES SUR | 03300 | Benito Juárez | 492 | 165 | 1 | 68.50 |
| 27 | XOCO | 03330 | Benito Juárez | 587 | 123 | 0 | 68.27 |
| 28 | CENTRO | 06060 | Cuauhtémoc | 2,377 | 1,919 | 7 | 68.15 |
| 29 | INDEPENDENCIA | 03630 | Benito Juárez | 386 | 187 | 1 | 68.09 |
| 30 | DOCTORES | 06720 | Cuauhtémoc | 3,367 | 1,349 | 5 | 67.89 |

Los Top 30 de los otros dos escenarios están en `outputs/tables/top30_colonias_por_escenario.csv`.

![Top colonias](charts/12_top_colonias_balanceado.png)

## 6. Segmentación: K-Means, clustering jerárquico y PCA

K-Means eligió **k = 5** por Silhouette Score (**0.373**), con variables estandarizadas (Z-score) y semilla 42.

| alcaldia | cluster_kmeans | cluster_jerarquico | pca_1 | pca_2 |
| --- | --- | --- | --- | --- |
| Gustavo A. Madero | 1 | 3 | 1.01 | -2.03 |
| Iztapalapa | 1 | 4 | 1.92 | -3.84 |
| Cuajimalpa de Morelos | 2 | 1 | -1.70 | 1.94 |
| La Magdalena Contreras | 2 | 1 | -2.06 | -0.35 |
| Milpa Alta | 2 | 1 | -3.36 | 0.34 |
| Tlalpan | 2 | 1 | -1.60 | -0.40 |
| Tláhuac | 2 | 1 | -2.04 | -0.47 |
| Xochimilco | 2 | 1 | -1.89 | -0.77 |
| Azcapotzalco | 3 | 3 | 0.33 | 0.40 |
| Coyoacán | 3 | 3 | 0.44 | -0.30 |
| Iztacalco | 3 | 3 | 0.64 | 0.14 |
| Venustiano Carranza | 3 | 3 | 0.87 | -0.52 |
| Álvaro Obregón | 3 | 3 | -0.38 | -0.12 |
| Benito Juárez | 4 | 2 | 2.25 | 3.15 |
| Miguel Hidalgo | 4 | 2 | 1.26 | 2.91 |
| Cuauhtémoc | 5 | 5 | 4.31 | -0.08 |

![Silhouette](charts/05_silhouette_kmeans.png)

![PCA](charts/03_pca_clusters_alcaldias.png)

![Dendrograma](charts/04_dendrograma_alcaldias.png)

## 7. Transporte público — INEGI ETUP 2022–2025

En 2024 el Metro concentró **61.8%** de los pasajeros ETUP de los seis sistemas de CDMX. La serie mensual llega a marzo de 2025; ese año se compara solo enero–marzo contra el mismo trimestre de 2024.

| anio | meses_comparados | pasajeros | pasajeros_anio_previo | crecimiento_ia_pct | nota |
| --- | --- | --- | --- | --- | --- |
| 2023 | 12 | 1,828,805,929 | 1,668,349,575 | 9.62 | Comparación año completo |
| 2024 | 12 | 1,877,490,893 | 1,828,805,929 | 2.66 | Comparación año completo |
| 2025 | 3 | 463,592,477 | 448,525,341 | 3.36 | Comparación enero–marzo |

![ETUP mensual](charts/06_etup_pasajeros_mensuales.png)

![Participación](charts/07_etup_participacion_anual.png)

![Estacionalidad](charts/08_etup_estacionalidad.png)

La ETUP no desagrega por estación. Si descargas la afluencia diaria de Metro y Metrobús, el pipeline agrega estaciones y líneas en la sección 9.

## 8. Evolución poblacional

Censo 2010–2020 por alcaldía (población, densidad y crecimiento):

| alcaldia | poblacion_censo_2010 | poblacion_censo_2020 | densidad_2020_hab_km2 | cambio_pct_2010_2020 | tasa_crec_anual_pct_2010_2020 |
| --- | --- | --- | --- | --- | --- |
| Iztapalapa | 1,815,786 | 1,835,486 | 16,311.40 | 1.08 | 0.11 |
| Gustavo A. Madero | 1,185,772 | 1,173,351 | 13,428.40 | -1.05 | -0.10 |
| Álvaro Obregón | 727,034 | 759,137 | 7,960.90 | 4.42 | 0.43 |
| Tlalpan | 650,567 | 699,928 | 2,237.20 | 7.59 | 0.73 |
| Coyoacán | 620,416 | 614,447 | 11,458.90 | -0.96 | -0.10 |
| Cuauhtémoc | 531,831 | 545,884 | 16,882.10 | 2.64 | 0.26 |
| Venustiano Carranza | 430,978 | 443,704 | 13,179.60 | 2.95 | 0.29 |
| Xochimilco | 415,007 | 442,178 | 3,895.70 | 6.55 | 0.64 |
| Benito Juárez | 385,439 | 434,153 | 16,352.90 | 12.64 | 1.20 |
| Azcapotzalco | 414,711 | 432,205 | 12,970.20 | 4.22 | 0.41 |
| Miguel Hidalgo | 372,889 | 414,470 | 8,980.20 | 11.15 | 1.06 |
| Iztacalco | 384,326 | 404,695 | 17,623.80 | 5.30 | 0.52 |
| Tláhuac | 360,265 | 392,313 | 4,594.70 | 8.90 | 0.86 |
| La Magdalena Contreras | 239,086 | 247,622 | 3,925.80 | 3.57 | 0.35 |
| Cuajimalpa de Morelos | 186,391 | 217,686 | 3,076.30 | 16.79 | 1.56 |
| Milpa Alta | 130,582 | 152,685 | 514.60 | 16.93 | 1.58 |

CONAPO, entidad CDMX, cambio anual y diario promedio:

| periodo | pob_mitad_anio_inicio | pob_mitad_anio_fin | cambio_anual | cambio_promedio_diario |
| --- | --- | --- | --- | --- |
| 1 jul 2020 - 1 jul 2021 | 9,332,593 | 9,272,649 | -59,944 | -164.20 |
| 1 jul 2021 - 1 jul 2022 | 9,272,649 | 9,237,644 | -35,005 | -95.90 |
| 1 jul 2022 - 1 jul 2023 | 9,237,644 | 9,221,637 | -16,007 | -43.90 |
| 1 jul 2023 - 1 jul 2024 | 9,221,637 | 9,204,018 | -17,619 | -48.10 |
| 1 jul 2024 - 1 jul 2025 | 9,204,018 | 9,183,658 | -20,360 | -55.80 |
| 1 jul 2025 - 1 jul 2026 | 9,183,658 | 9,159,966 | -23,692 | -64.90 |
| 1 jul 2026 - 1 jul 2027 | 9,159,966 | 9,132,734 | -27,232 | -74.60 |
| 1 jul 2027 - 1 jul 2028 | 9,132,734 | 9,102,136 | -30,598 | -83.60 |
| 1 jul 2028 - 1 jul 2029 | 9,102,136 | 9,068,610 | -33,526 | -91.90 |
| 1 jul 2029 - 1 jul 2030 | 9,068,610 | 9,032,705 | -35,905 | -98.40 |

![Cambio alcaldías](charts/09_poblacion_cambio_alcaldias.png)

![CONAPO entidad](charts/10_conapo_poblacion_y_cambio_diario.png)

![Pirámide](charts/11_piramide_conapo_2026.png)

Las proyecciones CONAPO por edad y sexo incluidas en `data/raw/` cubren 2020–2026. Los indicadores demográficos sí llegan a 2030. La población por alcaldía 2021–2030 requiere el archivo municipal opcional.

## 9. Datos extra opcionales

- No hay archivos extra en data/extra/. El pipeline corre solo con los datos incluidos.

## 10. Cómo leer estos resultados

- El índice ordena evidencia pública; no sustituye renta, seguridad, accesibilidad peatonal ni negociación del local.
- DENUE 11_2026 cuenta establecimientos, no ventas ni volumen de paquetes.
- El Censo 2020 es el último conteo; para años posteriores a nivel entidad se usa CONAPO.
- Un CP puede repetirse en varias colonias; el ranking conserva asentamiento + CP + alcaldía, sumando los tipos DENUE (colonia, barrio, pueblo, etc.).

Tablas completas: `outputs/tables/`. Gráficas: `outputs/charts/`. Fuentes: `data/raw/SOURCES.md` y `data/raw/sources.json`.
