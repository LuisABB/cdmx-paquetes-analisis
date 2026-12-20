# Fuentes públicas y gratuitas — datos CDMX para punto de paquetes

Generado: 19 dic 2026 (hora CDMX). Cada URL se probó en esta fecha; el estado HTTP está anotado. El detalle por dataset (archivos, esquema, codificación, sha256) está en `raw/sources.json`.

## Datos crudos descargados (`raw/`)

| Tema | Fuente | Año del dato | URL exacta | Archivos | Nivel |
|---|---|---|---|---|---|
| Negocios / comercio | INEGI DENUE 11_2026 CDMX | nov 2026 (metadatos 2026-11-25) | https://www.inegi.org.mx/contenidos/masiva/denue/denue_09_csv.zip | `raw/denue/` | Establecimiento, con alcaldía, asentamiento, CP, AGEB y coordenadas (463,740 registros; latin1) |
| Negocios / internet | INEGI Censos Económicos 2024, definitivos CDMX (comunicado 88/25) | 2023–2024 | https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/ce/CE_2024_Def_CdMx.pdf | `raw/censos_economicos_2024/` | CDMX (PDF) |
| Población | INEGI Censo 2020 ITER CDMX | 2020 | https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_09_cpv2020_csv.zip | `raw/poblacion/iter_09/` | Alcaldía y localidad |
| Población histórica | INEGI Censo 2010 ITER DF | 2010 | https://www.inegi.org.mx/contenidos/programas/ccpv/2010/datosabiertos/iter_09_2010_csv.zip | `raw/poblacion/iter_09_2010/` | Alcaldía y localidad |
| Superficie | INEGI Marco Geoestadístico 2020 integrado | 2020 | https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/889463807469/mg_2020_integrado.zip | `raw/poblacion/marco_geoestadistico_2020/` | Polígonos de alcaldías |
| Evolución de población | CONAPO conciliación 1950–2019 y proyecciones 2020–2070 | 2023–2030+ | https://conapo.segob.gob.mx/work/models/CONAPO/pry23/DB/ConDem50a19_ProyPob20a70.zip | `raw/poblacion/conapo_estatal/` + extractos CDMX en `raw/poblacion/conapo_*_cdmx_*.csv` | Entidad (no alcaldía); incluye nacimientos, defunciones y tasas de crecimiento |
| Comercio electrónico | INEGI ENDUTIH 2024 y 2025 | 2024, 2025 | https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/ENDUTIH/ENDUTIH_24.pdf · https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/ENDUTIH/ENDUTIH_25.pdf | `raw/endutih/` | Nacional y entidad (PDF) |
| Afluencia transporte | INEGI ETUP mensual 1986–2025 | 2022–mar 2025 | https://www.inegi.org.mx/contenidos/programas/transporteurbano/datosabiertos/etup_mensual_csv.zip | `raw/afluencia/etup/` | Por sistema (Metro, Metrobús, etc.), no por estación |
| Cifras publicadas | Boletines CE, ENDUTIH, Censo 2020, ETUP | varios | ver `raw/sources.json` | `raw/indicadores_nivel_cdmx_publicados.csv` | CDMX |

## No descargados (y por qué)

- **Afluencia por estación del Metro** — https://datos.cdmx.gob.mx/dataset/afluencia-diaria-del-metro-cdmx → **403** desde este servidor. La copia archivada del portal (8 oct 2025) está en `raw/afluencia/datos_abiertos_cdmx_portal/`. Lista `afluenciastc_simple_08_2025.csv` y `afluenciastc_desglosado_08_2025.csv`.
- **Afluencia de Metrobús** — https://datos.cdmx.gob.mx/dataset/afluencia-diaria-de-metrobus-cdmx → **403**. Copia archivada en la misma carpeta. Lista `afluenciamb_simple_10_2025.csv` y `afluenciamb_desglosado_10_2025.csv`.
- **CONAPO proyecciones por municipio/alcaldía 1990–2040** — https://www.datos.gob.mx/dataset/proyecciones-de-poblacion (archivo `pobproy_quinq1.csv` en repodatos.atdt.gob.mx) → **403**. Se puede bajar a mano desde una computadora normal.
- **AMVO Estudio de Venta Online 2026** — https://amvo.org.mx/descarga-evo-2026 → pide un formulario con datos de contacto; no lo envié. Es nacional.
- **CE 2024 por alcaldía** — está en el SAIC / Conjunto de Datos Abiertos (https://www.inegi.org.mx/app/saic/), que es consulta en línea; no encontré un zip directo. Mientras tanto, DENUE da el conteo por alcaldía.

## Derivados (`derived/`) — calculados a partir de los crudos

- `denue_2026_11_resumen_por_alcaldia.csv`: unidades económicas, comercio al por mayor/menor, mensajería y paquetería, servicios postales, unidades con sitio web.
- `denue_2026_11_resumen_por_asentamiento_cp.csv`: lo mismo por asentamiento y código postal.
- `poblacion_densidad_por_alcaldia_censo2010_2020.csv`: población 2010 y 2020, área km² (MG 2020), densidad 2020, cambio y tasa anual 2010–2020.
- `conapo_cdmx_entidad_cambio_anual_y_diario_promedio_2020_2030.csv`: cambio anual y cambio diario promedio de la población de CDMX (entidad) según CONAPO.
- `inegi_etup_cdmx_pasajeros_anual_por_sistema_2022_2025.csv`: pasajeros anuales por sistema.

## Limitaciones

- No existe una fuente pública abierta de "tiendas 100% en línea por colonia". Lo más cercano: DENUE por alcaldía/asentamiento, el campo WWW de DENUE (sitio web) y el dato CE 2024 de uso de internet/tiendas en línea a nivel CDMX.
- La densidad calculada con el área del MG 2020 difiere un poco de la publicada en el comunicado del Censo 2020 (CDMX: 6,197 vs 6,163.3 hab/km²).
- El Censo 2020 es de 2020, anterior a la ventana 2023–2026, pero es el último censo. Para 2023–2026 solo hay proyecciones CONAPO, y a nivel entidad.
