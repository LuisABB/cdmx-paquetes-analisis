# Dashboard Angular — CDMX paquetes

Tablero local en español. Lee `public/data/dashboard_data.json` y las capas de `public/data/geo/`, generadas por `python run_pipeline.py` en la raíz del repositorio. El mapa de `/resumen` usa polígonos de alcaldías, coordenadas DENUE de colonias y líneas GTFS de Metro y Metrobús. La pestaña `/locales` lee `public/data/tecnocasa_locales_cdmx.json` con los 152 locales comerciales de Tecnocasa.

## Requisitos

- Node.js 20 o superior
- Python 3 (solo librería estándar) para refrescar los locales de Tecnocasa
- El JSON del pipeline (ya viene incluido; se regenera al correr el análisis)

## Cómo correrlo

Desde la raíz del repositorio:

```bash
python run_pipeline.py
cd dashboard
npm install
npm start
```

`npm start` ejecuta primero `python3 ../scripts/refresh_tecnocasa.py --allow-fallback` para actualizar los locales de Tecnocasa. Si la consulta falla, se conserva el JSON existente. `npm run start:fast` omite el scraping. `npm run refresh:locales` actualiza los datos a mano.

Abre `http://localhost:4200`.

Para una compilación de producción:

```bash
cd dashboard
npm run build
```

No publiques este tablero: está pensado para usarse en tu computadora.
