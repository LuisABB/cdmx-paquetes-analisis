# Dashboard Angular — CDMX paquetes

Tablero local en español. Lee únicamente `public/data/dashboard_data.json`, generado por `python run_pipeline.py` en la raíz del repositorio.

## Requisitos

- Node.js 20 o superior
- El JSON del pipeline (ya viene incluido; se regenera al correr el análisis)

## Cómo correrlo

Desde la raíz del repositorio:

```bash
python run_pipeline.py
cd dashboard
npm install
npm start
```

Abre `http://localhost:4200`.

Para una compilación de producción:

```bash
cd dashboard
npm run build
```

No publiques este tablero: está pensado para usarse en tu computadora.
