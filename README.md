# Análisis de ubicación para un punto de paquetes en CDMX

Pipeline en Python, modular y reproducible, para tratar datos oficiales y comparar alcaldías y colonias de la Ciudad de México donde evaluar un local de recepción y entrega de paquetes.

Este repositorio es de ciencia de datos para correr **en tu computadora**. El dashboard Angular también se usa en local; no se publica como aplicación web.

Todo el análisis usa **solo** los archivos oficiales copiados en `data/`. No se inventan cifras.

## Qué hace el pipeline

1. Limpia y valida tipos, nulos, códigos postales (5 dígitos) y duplicados como `6000` / `06000`.
2. Audita calidad: nulos, cruces DENUE y outliers por IQR y Z-score.
3. Construye variables: densidad comercial, presencia digital (sitio web DENUE), competencia de paqueterías, densidad y crecimiento poblacional, logs y escalados Min-Max / Z-score / robusto.
4. Calcula un **Índice Compuesto de Oportunidad** y el ranking de las 16 alcaldías y el Top 30 de colonias/asentamientos + CP bajo tres escenarios de pesos: Balanceado, Comercio/Digital y Densidad/Población.
5. Segmenta alcaldías con K-Means (Silhouette), clustering jerárquico y PCA 2D.
6. Resume tendencias de transporte INEGI ETUP 2022–2025 (mensual, anual, participación, crecimiento interanual y estacionalidad).
7. Arma el reporte de población: Censo 2010–2020 por alcaldía y CONAPO 2020–2030 (cambio anual y diario promedio).
8. Genera `outputs/charts/*.png`, `outputs/tables/*.csv`, `outputs/REPORTE_CDMX_PAQUETES.md` y `dashboard/public/data/dashboard_data.json`.
9. Copia las capas del mapa (`data/geo/`) a `dashboard/public/data/geo/` y cruza coordenadas reales DENUE con las colonias del ranking.

Si existen archivos en `data/extra/` (afluencia diaria de Metro y Metrobús, o proyecciones municipales CONAPO), el pipeline los integra solo.

## Requisitos

- Python 3.10 o superior
- Node.js 20 o superior (solo para el dashboard Angular)
- Conexión a internet **solo** para instalar dependencias (y, si quieres, para el script opcional de datos extra)

## Instalación

En Windows (PowerShell):

```powershell
git clone https://github.com/LuisABB/cdmx-paquetes-analisis.git
cd cdmx-paquetes-analisis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

En macOS o Linux:

```bash
git clone https://github.com/LuisABB/cdmx-paquetes-analisis.git
cd cdmx-paquetes-analisis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Si clonaste una rama de trabajo, cámbiate a ella antes de instalar, por ejemplo:

```bash
git checkout cursor/pipeline-cdmx-paquetes-0258
```

## Ejecutar el análisis

Con el entorno activado:

```bash
python run_pipeline.py
```

Al terminar revisa:

- `outputs/REPORTE_CDMX_PAQUETES.md`
- `outputs/tables/`
- `outputs/charts/`
- `dashboard/public/data/dashboard_data.json`
- `dashboard/public/data/tecnocasa_locales_cdmx.json` (si existe `data/derived/tecnocasa_locales_cdmx.json`)
- `dashboard/public/data/geo/` (alcaldías, Metro y Metrobús)

El pipeline no necesita internet: lee `data/raw/` y `data/derived/`.

## Dashboard interactivo en Angular

El tablero lee **solo** el JSON generado por el pipeline. El archivo ya viene en el repositorio para que puedas abrir el dashboard aunque todavía no hayas vuelto a correr Python.

```bash
python run_pipeline.py
cd dashboard
npm install
npm start
```

`npm start` vuelve a consultar tecnocasa.mx (`python3 scripts/refresh_tecnocasa.py --allow-fallback`) y después levanta el tablero. Si no hay internet o Tecnocasa falla, se conserva el JSON anterior y el arranque sigue. Para abrir el tablero sin esperar el scraping: `npm run start:fast`. Un refresco manual: `npm run refresh:locales`.

Luego abre [http://localhost:4200](http://localhost:4200).

Vistas incluidas:

- Resumen y simulador de escenarios, con sliders de pesos que recalculan el ranking de las 16 alcaldías y un mapa interactivo (coropleta, mejores zonas, Metro y Metrobús).
- Locales comerciales de Tecnocasa (venta y renta) con filtros, mapa y ranking por `score_local`.
- Alcaldías, colonias y códigos postales, clusters/PCA, transporte ETUP, evolución poblacional y fuentes.

Para recompilar:

```bash
cd dashboard
npm run build
```

## Pruebas

```bash
pytest
```

## Datos extra opcionales (desde México)

Tres fuentes oficiales respondieron HTTP 403 desde servidores en la nube. El análisis principal no depende de ellas. Para bajarlas en tu computadora:

```bash
python scripts/fetch_extra_cdmx_data.py
python run_pipeline.py
```

El script intenta guardar:

| Archivo | Contenido |
|---|---|
| `data/extra/afluencia_metro_simple.csv` | Afluencia diaria del Metro por estación |
| `data/extra/afluencia_metrobus_simple.csv` | Afluencia diaria de Metrobús por línea |
| `data/extra/pobproy_quinq1.csv` | CONAPO, población municipal 1990–2040 |

Si el portal bloquea la descarga automática, baja los CSV a mano desde:

- https://datos.cdmx.gob.mx/dataset/afluencia-diaria-del-metro-cdmx
- https://datos.cdmx.gob.mx/dataset/afluencia-diaria-de-metrobus-cdmx
- https://www.datos.gob.mx/dataset/proyecciones-de-poblacion

## Estructura

```
data/raw/          Fuentes y extractos oficiales
data/derived/      Resúmenes DENUE, población y ETUP ya agregados
data/geo/          Polígonos, coordenadas DENUE y líneas GTFS
data/extra/        Descargas opcionales (vacío al clonar)
scripts/           fetch_extra_cdmx_data.py
src/               Módulos del pipeline
tests/             Pruebas pytest
run_pipeline.py    Ejecuta todo el flujo
outputs/           Tablas, gráficas y reporte (se regeneran al correr)
dashboard/         Tablero Angular local; consume public/data/dashboard_data.json
```

Módulos principales:

| Módulo | Función |
|---|---|
| `src/cleaning.py` | Tipos, CP a 5 dígitos, agrupación de duplicados |
| `src/quality.py` | Nulos, outliers IQR/Z-score, chequeos de integridad |
| `src/features.py` | Densidades, competencia, logs y escalados |
| `src/opportunity.py` | Índice compuesto y sensibilidad |
| `src/clustering.py` | K-Means, jerárquico y PCA |
| `src/transport.py` | ETUP mensual/anual, estacionalidad |
| `src/population.py` | Censo y CONAPO |
| `src/extra.py` | Integración automática de `data/extra/` |
| `src/charts.py` | Gráficas PNG |
| `src/report.py` | Reporte en español |
| `src/dashboard_export.py` | JSON tipado para el dashboard Angular |
| `src/geo.py` | Cruce de coordenadas y copia de GeoJSON al tablero |
| `scripts/refresh_tecnocasa.py` | Refresco de locales Tecnocasa con la librería estándar |

## Fuentes y limitaciones

La documentación completa está en `data/raw/SOURCES.md` y `data/raw/sources.json`.

Puntos importantes:

- DENUE 11_2026: 463,740 establecimientos en CDMX. Comercio = SCIAN 43 y 46. Paquetería = SCIAN 492.
- El campo WWW de DENUE es un proxy de presencia digital, no un censo de tiendas 100% en línea.
- El resumen por asentamiento no trae sitio web ni población de colonia; el ranking de colonias usa el contexto de la alcaldía y lo declara en el reporte.
- Censo 2020 es el último conteo. CONAPO cubre la entidad; la proyección por alcaldía es opcional.
- ETUP llega a marzo de 2025 y no desagrega estaciones.
- La densidad calculada con el área del Marco Geoestadístico 2020 puede diferir un poco de la cifra publicada del Censo.
- El mapa usa polígonos INEGI MG 2020, medianas de coordenadas DENUE 11_2026 por asentamiento y CP, y líneas más estaciones GTFS SEMOVI de octubre 2022 (195 del Metro y 290 del Metrobús). Si una zona no tiene coordenada válida, no se dibuja.
- La capa de competencia (`data/geo/cdmx_competencia_5_redes.geojson`) reúne 1,379 puntos de Mercado Libre, AMPM, Rapiboy, PuntoPost y Pickit consultados el 2026-12-20. Rapiboy incluye 5 puntos en CDMX y 6 en Estado de México de la lista oficial del usuario. Pickit puede tener un tope de 600 puntos nacionales. Mercado Libre proviene del barrido oficial del flujo de entrega.

## Licencia de los datos

Los datos pertenecen a INEGI, CONAPO, SEMOVI/Datos Abiertos CDMX y demás instituciones citadas. Úsalos conforme a sus términos de datos abiertos. El código de este repositorio se entrega para reproducir el análisis en local.
