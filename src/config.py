"""Rutas, constantes y escenarios de pesos del índice de oportunidad."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DERIVED_DIR = DATA_DIR / "derived"
EXTRA_DIR = DATA_DIR / "extra"
GEO_DIR = DATA_DIR / "geo"
OUTPUT_DIR = ROOT / "outputs"
CHARTS_DIR = OUTPUT_DIR / "charts"
TABLES_DIR = OUTPUT_DIR / "tables"
REPORT_PATH = OUTPUT_DIR / "REPORTE_CDMX_PAQUETES.md"
DASHBOARD_DIR = ROOT / "dashboard"
DASHBOARD_DATA_PATH = DASHBOARD_DIR / "public" / "data" / "dashboard_data.json"
DASHBOARD_GEO_DIR = DASHBOARD_DIR / "public" / "data" / "geo"
TECNOCASA_LOCALES_JSON = DERIVED_DIR / "tecnocasa_locales_cdmx.json"
TECNOCASA_LOCALES_CSV = DERIVED_DIR / "tecnocasa_locales_cdmx.csv"
DASHBOARD_TECNOCASA_JSON = DASHBOARD_DIR / "public" / "data" / "tecnocasa_locales_cdmx.json"

# Archivos de entrada verificados (copias locales de fuentes oficiales).
FILES = {
    "denue_alcaldia": DERIVED_DIR / "denue_2026_11_resumen_por_alcaldia.csv",
    "denue_asentamiento": DERIVED_DIR / "denue_2026_11_resumen_por_asentamiento_cp.csv",
    "poblacion_alcaldia": DERIVED_DIR / "poblacion_densidad_por_alcaldia_censo2010_2020.csv",
    "conapo_cambio": DERIVED_DIR / "conapo_cdmx_entidad_cambio_anual_y_diario_promedio_2020_2030.csv",
    "etup_anual": DERIVED_DIR / "inegi_etup_cdmx_pasajeros_anual_por_sistema_2022_2025.csv",
    "etup_mensual": RAW_DIR / "inegi_etup_cdmx_pasajeros_transportados_mensual_2022_2025.csv",
    "conapo_indicadores": RAW_DIR / "conapo_indicadores_demograficos_cdmx_entidad_2010_2030.csv",
    "conapo_edad_sexo": RAW_DIR / "conapo_proyecciones_cdmx_entidad_mitad_anio_por_edad_sexo.csv",
    "indicadores_publicados": RAW_DIR / "indicadores_nivel_cdmx_publicados.csv",
    "sources_json": RAW_DIR / "sources.json",
    "sources_md": RAW_DIR / "SOURCES.md",
    "geo_alcaldias": GEO_DIR / "cdmx_alcaldias.geojson",
    "geo_coords_colonias": GEO_DIR / "denue_asentamientos_coords.csv",
    "geo_metro": GEO_DIR / "cdmx_metro_lineas.geojson",
    "geo_metrobus": GEO_DIR / "cdmx_metrobus_lineas.geojson",
    "geo_metro_estaciones": GEO_DIR / "cdmx_metro_estaciones.geojson",
    "geo_metrobus_estaciones": GEO_DIR / "cdmx_metrobus_estaciones.geojson",
    "geo_competencia": GEO_DIR / "cdmx_competencia_5_redes.geojson",
    "geo_sources": GEO_DIR / "geo_sources.json",
}

GEOJSON_DASHBOARD = (
    "cdmx_alcaldias.geojson",
    "cdmx_metro_lineas.geojson",
    "cdmx_metrobus_lineas.geojson",
    "cdmx_metro_estaciones.geojson",
    "cdmx_metrobus_estaciones.geojson",
    "cdmx_competencia_5_redes.geojson",
)

# Caja de validación WGS84 documentada en data/geo/geo_sources.json.
GEO_LAT_MIN = 19.0
GEO_LAT_MAX = 19.65
GEO_LON_MIN = -99.45
GEO_LON_MAX = -98.9

# Totales de control documentados en SOURCES.md / sources.json.
DENUE_TOTAL_ESPERADO = 463_740
N_ALCALDIAS = 16
N_FILAS_ASENTAMIENTO_CRUDAS = 11_992

# Códigos postales de CDMX: 01000–16999. Se aceptan ceros a la izquierda.
CP_CDMX_MIN = 1000
CP_CDMX_MAX = 16999

# Semilla fija para K-Means y cualquier muestreo.
RANDOM_STATE = 42

# Umbral mínimo de unidades DENUE para entrar al ranking de colonias.
MIN_UNIDADES_COLONIA = 30

# Nombres cortos de sistemas ETUP.
SISTEMA_CORTO = {
    "Sistema de Transporte Colectivo Metro": "Metro",
    "Metrobús": "Metrobús",
    "Cablebús": "Cablebús",
    "Trolebús": "Trolebús",
    "Red de Transporte de Pasajeros": "RTP",
    "Tren Ligero": "Tren Ligero",
}

# Pesos del Índice Compuesto de Oportunidad (suman 1 en cada escenario).
# Signo: +1 favorece valores altos; -1 favorece valores bajos (competencia).
ESCENARIOS_ALCALDIA = {
    "balanceado": {
        "etiqueta": "Balanceado",
        "pesos": {
            "densidad_comercial_km2": (0.15, 1),
            "comercio_menor_46": (0.15, 1),
            "pct_con_sitio_web": (0.15, 1),
            "densidad_2020_hab_km2": (0.15, 1),
            "poblacion_censo_2020": (0.10, 1),
            "tasa_crec_anual_pct_2010_2020": (0.10, 1),
            "paqueterias_por_10k_hab": (0.10, -1),
            "paqueterias_por_1000_comercio_menor": (0.10, -1),
        },
    },
    "comercio_digital": {
        "etiqueta": "Enfoque Comercio/Digital",
        "pesos": {
            "densidad_comercial_km2": (0.25, 1),
            "comercio_menor_46": (0.25, 1),
            "pct_con_sitio_web": (0.25, 1),
            "paqueterias_por_1000_comercio_menor": (0.15, -1),
            "densidad_2020_hab_km2": (0.10, 1),
        },
    },
    "densidad_poblacion": {
        "etiqueta": "Enfoque Densidad/Población",
        "pesos": {
            "densidad_2020_hab_km2": (0.30, 1),
            "poblacion_censo_2020": (0.25, 1),
            "tasa_crec_anual_pct_2010_2020": (0.15, 1),
            "densidad_comercial_km2": (0.15, 1),
            "paqueterias_por_10k_hab": (0.15, -1),
        },
    },
}

ESCENARIOS_COLONIA = {
    "balanceado": {
        "etiqueta": "Balanceado",
        "pesos": {
            "log_unidades_total": (0.20, 1),
            "log_comercio_menor_46": (0.20, 1),
            "pct_con_sitio_web_alcaldia": (0.15, 1),
            "densidad_2020_hab_km2": (0.15, 1),
            "tasa_crec_anual_pct_2010_2020": (0.10, 1),
            "paqueterias_por_1000_comercio_menor": (0.10, -1),
            "participacion_comercio_alcaldia": (0.10, 1),
        },
    },
    "comercio_digital": {
        "etiqueta": "Enfoque Comercio/Digital",
        "pesos": {
            "log_comercio_menor_46": (0.30, 1),
            "log_unidades_total": (0.20, 1),
            "pct_con_sitio_web_alcaldia": (0.25, 1),
            "paqueterias_por_1000_comercio_menor": (0.15, -1),
            "participacion_comercio_alcaldia": (0.10, 1),
        },
    },
    "densidad_poblacion": {
        "etiqueta": "Enfoque Densidad/Población",
        "pesos": {
            "densidad_2020_hab_km2": (0.30, 1),
            "poblacion_censo_2020": (0.20, 1),
            "tasa_crec_anual_pct_2010_2020": (0.15, 1),
            "log_unidades_total": (0.15, 1),
            "log_comercio_menor_46": (0.10, 1),
            "paqueterias_por_1000_comercio_menor": (0.10, -1),
        },
    },
}

# Variables usadas en clustering / PCA de alcaldías.
VARS_CLUSTER = [
    "densidad_comercial_km2",
    "comercio_menor_46",
    "pct_con_sitio_web",
    "densidad_2020_hab_km2",
    "poblacion_censo_2020",
    "tasa_crec_anual_pct_2010_2020",
    "paqueterias_por_10k_hab",
    "paqueterias_por_1000_comercio_menor",
]
