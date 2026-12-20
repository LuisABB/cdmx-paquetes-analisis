# Datos extra opcionales

Esta carpeta recibe tres conjuntos que el portal oficial respondió con HTTP 403
desde servidores en la nube. El pipeline funciona sin ellos. Si existen, se
integran solos.

Desde una computadora en México:

```bash
python scripts/fetch_extra_cdmx_data.py
```

Archivos esperados:

| Archivo | Fuente |
|---|---|
| `afluencia_metro_simple.csv` | Datos Abiertos CDMX, afluencia diaria del Metro |
| `afluencia_metrobus_simple.csv` | Datos Abiertos CDMX, afluencia diaria de Metrobús |
| `pobproy_quinq1.csv` | CONAPO, población municipal a mitad de año 1990–2040 |

También se aceptan los nombres originales del portal (`afluenciastc_simple_*.csv`,
`afluenciamb_simple_*.csv`).
