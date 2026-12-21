#!/usr/bin/env python3
"""Actualiza los locales comerciales de Tecnocasa CDMX.

Solo usa la librería estándar de Python 3. Pensado para correr con:

    python3 scripts/refresh_tecnocasa.py --allow-fallback
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)
TIMEOUT_S = 15
MAX_WORKERS = 10

URL_VENTA = (
    "https://tecnocasa.mx/busca-tu-casa/Edo-CDMX-Mcpio-ninguno-Colonia-ninguno-"
    "Motivo-VENTA-Tipo-LOCAL_COMERCIAL-minimo-ninguno-maximo-ninguno"
)
URL_RENTA = (
    "https://tecnocasa.mx/busca-tu-casa/Edo-CDMX-Mcpio-ninguno-Colonia-ninguno-"
    "Motivo-RENTA-Tipo-LOCAL_COMERCIAL-minimo-ninguno-maximo-ninguno"
)
BASE = "https://tecnocasa.mx/"

JSON_DERIVED = ROOT / "data" / "derived" / "tecnocasa_locales_cdmx.json"
CSV_DERIVED = ROOT / "data" / "derived" / "tecnocasa_locales_cdmx.csv"
JSON_DASHBOARD = ROOT / "dashboard" / "public" / "data" / "tecnocasa_locales_cdmx.json"

ALCALDIAS_OFICIALES = {
    "AZCAPOTZALCO": "Azcapotzalco",
    "COYOACAN": "Coyoacán",
    "CUAJIMALPA DE MORELOS": "Cuajimalpa de Morelos",
    "GUSTAVO A MADERO": "Gustavo A. Madero",
    "GUSTAVO A. MADERO": "Gustavo A. Madero",
    "IZTACALCO": "Iztacalco",
    "IZTAPALAPA": "Iztapalapa",
    "LA MAGDALENA CONTRERAS": "La Magdalena Contreras",
    "MAGDALENA CONTRERAS": "La Magdalena Contreras",
    "MILPA ALTA": "Milpa Alta",
    "ALVARO OBREGON": "Álvaro Obregón",
    "TLAHUAC": "Tláhuac",
    "TLALPAN": "Tlalpan",
    "XOCHIMILCO": "Xochimilco",
    "BENITO JUAREZ": "Benito Juárez",
    "CUAUHTEMOC": "Cuauhtémoc",
    "MIGUEL HIDALGO": "Miguel Hidalgo",
    "VENUSTIANO CARRANZA": "Venustiano Carranza",
}

ALCALDIAS_PRIORITARIAS = [
    "Iztapalapa",
    "Iztacalco",
    "Venustiano Carranza",
    "Álvaro Obregón",
    "Gustavo A. Madero",
    "Cuauhtémoc",
    "Benito Juárez",
]

RE_URL = re.compile(r'href="\.\./(detalle-inmueble/[^"]+)"')
RE_TIPO = re.compile(r'card-venta mb-0">([^<]*)')
RE_COLONIA = re.compile(r'<h4 class="card-title">([^<]*)</h4>')
RE_ALCALDIA = re.compile(r'<p class="card-subtitulo">([^<]*)</p>')
RE_PRECIO = re.compile(r'card-precio"[^>]*>([^<]*)')
RE_SUP_TARJETA = re.compile(
    r'escala\.svg[^>]*>\s*</picture>\s*<p class="ficha-card"[^>]*>([\d\.,]+)m'
)
RE_SETVIEW = re.compile(r"setView\(\[([-\d\.]+),\s*([-\d\.]+)\]")
RE_REF = re.compile(r"T-[A-Z]{2}\d+-\d+")
RE_SUBTITULO = re.compile(r'<h3 class="h5-verde"[^>]*>([^<]*)</h3>')
RE_SUP_DETALLE = re.compile(
    r'escala\.svg[^>]*>\s*</picture>\s*<p class="ficha-card-transparente[^"]*"[^>]*>\s*([\d\.,]+)m'
)
RE_ID = re.compile(r"(\d+tc)$", re.I)


def normalizar(texto: str) -> str:
    plano = unicodedata.normalize("NFKD", texto or "")
    plano = "".join(ch for ch in plano if not unicodedata.combining(ch))
    plano = plano.upper().replace(".", " ")
    return " ".join(plano.split())


def limpiar_texto(texto: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", texto or "")
    return " ".join(html.unescape(sin_tags).split())


def parse_numero(texto: str | None) -> float | None:
    if texto is None:
        return None
    limpio = html.unescape(texto).strip()
    limpio = limpio.replace("$", "").replace("MXN", "").replace(" ", "")
    if not limpio:
        return None
    if "," in limpio and "." in limpio:
        limpio = limpio.replace(",", "")
    elif "," in limpio:
        partes = limpio.split(",")
        limpio = "".join(partes) if all(len(p) == 3 for p in partes[1:]) else limpio.replace(",", ".")
    try:
        return float(limpio)
    except ValueError:
        return None


def alcaldia_oficial(nombre: str) -> str:
    clave = normalizar(nombre)
    return ALCALDIAS_OFICIALES.get(clave, html.unescape(nombre).strip().title())


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radio = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * radio * math.asin(min(1.0, math.sqrt(a)))


def percentil(valor: float, valores: list[float], mayor_es_mejor: bool) -> float:
    n = len(valores)
    if n <= 1:
        return 100.0
    if mayor_es_mejor:
        peores = sum(1 for item in valores if item < valor)
    else:
        peores = sum(1 for item in valores if item > valor)
    empates = sum(1 for item in valores if item == valor)
    return 100.0 * (peores + 0.5 * (empates - 1)) / (n - 1)


def descargar(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "es-MX,es;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        if getattr(resp, "status", 200) != 200:
            raise RuntimeError(f"HTTP {resp.status} en {url}")
        bruto = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
    return bruto.decode(charset, errors="replace")


def parse_tarjetas(html_text: str, operacion: str) -> list[dict]:
    tarjetas = []
    for bloque in html_text.split('<div class="col mb-4">')[1:]:
        url_m = RE_URL.search(bloque)
        tipo_m = RE_TIPO.search(bloque)
        col_m = RE_COLONIA.search(bloque)
        alc_m = RE_ALCALDIA.search(bloque)
        pre_m = RE_PRECIO.search(bloque)
        if not (url_m and tipo_m and col_m and alc_m and pre_m):
            continue
        tipo = limpiar_texto(tipo_m.group(1))
        if normalizar(tipo) != "LOCAL COMERCIAL":
            continue
        precio = parse_numero(pre_m.group(1))
        if precio is None:
            continue
        sup_m = RE_SUP_TARJETA.search(bloque)
        slug = url_m.group(1)
        id_m = RE_ID.search(slug)
        tarjetas.append(
            {
                "id": id_m.group(1) if id_m else slug.rsplit("-", 1)[-1],
                "operacion": operacion,
                "tipo_inmueble": tipo,
                "colonia": limpiar_texto(col_m.group(1)),
                "alcaldia": alcaldia_oficial(alc_m.group(1)),
                "precio_mxn": precio,
                "superficie_m2": parse_numero(sup_m.group(1)) if sup_m else None,
                "url": BASE + slug,
            }
        )
    return tarjetas


def parse_detalle(html_text: str) -> dict:
    coords = RE_SETVIEW.search(html_text)
    ref = RE_REF.search(html_text)
    sub = RE_SUBTITULO.search(html_text)
    titulo = limpiar_texto(sub.group(1)) if sub else ""
    direccion = titulo
    if " - " in titulo:
        direccion = titulo.split(" - ", 1)[1].strip()
    sup = RE_SUP_DETALLE.search(html_text)
    desc = ""
    i = html_text.find("Descripción del Inmueble")
    j = html_text.find("Características del Inmueble")
    if i >= 0 and j > i:
        desc = limpiar_texto(html_text[i + len("Descripción del Inmueble") : j])
    return {
        "referencia_tecnocasa": ref.group(0) if ref else "",
        "titulo": titulo,
        "direccion": direccion,
        "superficie_m2": parse_numero(sup.group(1)) if sup else None,
        "descripcion_corta": desc[:300],
        "latitud": float(coords.group(1)) if coords else None,
        "longitud": float(coords.group(2)) if coords else None,
        "precision_coords": "tecnocasa_aproximada_radio_100m" if coords else None,
    }


def _punto_en_anillo(lon: float, lat: float, anillo: list) -> bool:
    dentro = False
    j = len(anillo) - 1
    for i, punto in enumerate(anillo):
        xi, yi = float(punto[0]), float(punto[1])
        xj, yj = float(anillo[j][0]), float(anillo[j][1])
        cruza = ((yi > lat) != (yj > lat)) and (
            lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-15) + xi
        )
        if cruza:
            dentro = not dentro
        j = i
    return dentro


def punto_en_geometria(lon: float, lat: float, geometry: dict) -> bool:
    tipo = geometry.get("type")
    coords = geometry.get("coordinates") or []
    if tipo == "Polygon":
        if not coords or not _punto_en_anillo(lon, lat, coords[0]):
            return False
        return not any(_punto_en_anillo(lon, lat, hueco) for hueco in coords[1:])
    if tipo == "MultiPolygon":
        return any(
            punto_en_geometria(lon, lat, {"type": "Polygon", "coordinates": poly})
            for poly in coords
        )
    return False


def cargar_json(ruta: Path) -> dict | list:
    return json.loads(ruta.read_text(encoding="utf-8"))


def primera_existente(*rutas: Path) -> Path:
    for ruta in rutas:
        if ruta.exists():
            return ruta
    raise FileNotFoundError("No se encontró ninguno de: " + ", ".join(str(r) for r in rutas))


def cargar_estaciones(ruta: Path) -> list[dict]:
    data = cargar_json(ruta)
    filas = []
    for feat in data.get("features", []):
        lon, lat = feat["geometry"]["coordinates"][:2]
        props = feat.get("properties") or {}
        filas.append(
            {
                "nombre": props.get("nombre") or "",
                "linea": props.get("linea") or "",
                "lat": float(lat),
                "lon": float(lon),
            }
        )
    return filas


def cargar_competencia(ruta: Path) -> list[dict]:
    data = cargar_json(ruta)
    filas = []
    for feat in data.get("features", []):
        lon, lat = feat["geometry"]["coordinates"][:2]
        props = feat.get("properties") or {}
        filas.append(
            {
                "red": props.get("red") or "",
                "lat": float(lat),
                "lon": float(lon),
            }
        )
    return filas


def cargar_poligonos(ruta: Path) -> list[dict]:
    data = cargar_json(ruta)
    return [
        {"alcaldia": feat["properties"]["alcaldia"], "geometry": feat["geometry"]}
        for feat in data.get("features", [])
    ]


def cargar_rankings() -> tuple[dict[str, dict], list[dict]]:
    dash = ROOT / "dashboard" / "public" / "data" / "dashboard_data.json"
    if dash.exists():
        payload = cargar_json(dash)
        alcaldias = {
            normalizar(fila["alcaldia"]): fila for fila in payload.get("alcaldias", [])
        }
        colonias = list(payload.get("colonias", {}).get("ranking", []))
        return alcaldias, colonias
    alcaldias = {}
    ruta_alc = ROOT / "outputs" / "tables" / "ranking_alcaldias_escenarios.csv"
    if ruta_alc.exists():
        with ruta_alc.open(encoding="utf-8", newline="") as fh:
            for fila in csv.DictReader(fh):
                alcaldias[normalizar(fila["alcaldia"])] = {
                    "alcaldia": fila["alcaldia"],
                    "rank_balanceado": int(float(fila["rank_balanceado"])),
                    "score_balanceado": float(fila["score_balanceado"]),
                }
    colonias = []
    ruta_col = ROOT / "outputs" / "tables" / "ranking_colonias_completo.csv"
    coords = cargar_coords_denue()
    if ruta_col.exists():
        with ruta_col.open(encoding="utf-8", newline="") as fh:
            for fila in csv.DictReader(fh):
                clave = (
                    normalizar(fila["alcaldia"]),
                    normalizar(fila["asentamiento"]),
                    str(fila["codigo_postal"]).zfill(5),
                )
                punto = coords.get(clave)
                colonias.append(
                    {
                        "alcaldia": fila["alcaldia"],
                        "asentamiento": fila["asentamiento"],
                        "codigo_postal": str(fila["codigo_postal"]).zfill(5),
                        "rank_balanceado": int(float(fila["rank_balanceado"])),
                        "score_balanceado": float(fila["score_balanceado"]),
                        "latitud": punto[0] if punto else None,
                        "longitud": punto[1] if punto else None,
                    }
                )
    return alcaldias, colonias


def cargar_coords_denue() -> dict[tuple[str, str, str], tuple[float, float]]:
    ruta = ROOT / "data" / "geo" / "denue_asentamientos_coords.csv"
    indice: dict[tuple[str, str, str], tuple[float, float]] = {}
    if not ruta.exists():
        return indice
    with ruta.open(encoding="utf-8", newline="") as fh:
        for fila in csv.DictReader(fh):
            try:
                lat = float(fila["latitud"])
                lon = float(fila["longitud"])
            except (TypeError, ValueError, KeyError):
                continue
            clave = (
                normalizar(fila.get("alcaldia", "")),
                normalizar(fila.get("asentamiento", "")),
                str(fila.get("codigo_postal", "")).zfill(5),
            )
            indice[clave] = (lat, lon)
    return indice


def coords_colonia_denue(alcaldia: str, colonia: str) -> tuple[float, float] | None:
    alcaldia_n = normalizar(alcaldia)
    colonia_n = normalizar(colonia)
    mejor = None
    mejor_n = -1
    ruta = ROOT / "data" / "geo" / "denue_asentamientos_coords.csv"
    if not ruta.exists():
        return None
    with ruta.open(encoding="utf-8", newline="") as fh:
        for fila in csv.DictReader(fh):
            if normalizar(fila.get("alcaldia", "")) != alcaldia_n:
                continue
            if normalizar(fila.get("asentamiento", "")) != colonia_n:
                continue
            try:
                lat = float(fila["latitud"])
                lon = float(fila["longitud"])
                n = int(float(fila.get("establecimientos_con_coords") or 0))
            except (TypeError, ValueError, KeyError):
                continue
            if n > mejor_n:
                mejor = (lat, lon)
                mejor_n = n
    return mejor


def estacion_mas_cercana(lat: float, lon: float, estaciones: list[dict]) -> tuple[dict, int]:
    mejor = None
    mejor_d = None
    for est in estaciones:
        dist = haversine_m(lat, lon, est["lat"], est["lon"])
        if mejor_d is None or dist < mejor_d:
            mejor = est
            mejor_d = dist
    assert mejor is not None and mejor_d is not None
    return mejor, int(round(mejor_d))


def etiqueta_estacion(est: dict) -> str:
    if est["linea"]:
        return f"{est['nombre']} ({est['linea']})"
    return est["nombre"]


def contar_competencia(lat: float, lon: float, puntos: list[dict]) -> dict[str, int]:
    conteo = {
        "competencia_500m": 0,
        "competencia_1km": 0,
        "ml_1km": 0,
        "ampm_1km": 0,
        "rapiboy_1km": 0,
        "puntopost_1km": 0,
        "pickit_1km": 0,
    }
    claves = {
        "Mercado Libre": "ml_1km",
        "AMPM": "ampm_1km",
        "Rapiboy": "rapiboy_1km",
        "PuntoPost": "puntopost_1km",
        "Pickit": "pickit_1km",
    }
    for punto in puntos:
        dist = haversine_m(lat, lon, punto["lat"], punto["lon"])
        if dist <= 1000:
            conteo["competencia_1km"] += 1
            clave = claves.get(punto["red"])
            if clave:
                conteo[clave] += 1
        if dist <= 500:
            conteo["competencia_500m"] += 1
    return conteo


def alcaldia_poligono(lat: float, lon: float, poligonos: list[dict]) -> str:
    for poly in poligonos:
        if punto_en_geometria(lon, lat, poly["geometry"]):
            return poly["alcaldia"]
    return ""


def emparejar_colonia(
    alcaldia: str,
    colonia: str,
    lat: float,
    lon: float,
    ranking: list[dict],
) -> dict:
    alcaldia_n = normalizar(alcaldia)
    colonia_n = normalizar(colonia)
    candidatos = [
        fila
        for fila in ranking
        if normalizar(str(fila.get("alcaldia", ""))) == alcaldia_n
        and normalizar(str(fila.get("asentamiento", ""))) == colonia_n
    ]
    if not candidatos:
        return {
            "colonia_ranking": None,
            "cp_ranking": None,
            "rank_colonia_balanceado": None,
            "score_colonia_balanceado": None,
            "metodo_ranking_colonia": None,
            "top50_colonia": False,
        }
    def dist_fila(fila: dict) -> float:
        if fila.get("latitud") is None or fila.get("longitud") is None:
            return 1e12
        return haversine_m(lat, lon, float(fila["latitud"]), float(fila["longitud"]))

    elegido = min(candidatos, key=dist_fila)
    dist = dist_fila(elegido)
    metodo = "nombre_exacto"
    if dist < 1e11:
        metodo += f"; cp mas cercano al punto ({int(round(dist))} m)"
    rank = elegido.get("rank_balanceado")
    return {
        "colonia_ranking": elegido.get("asentamiento"),
        "cp_ranking": str(elegido.get("codigo_postal") or "").zfill(5)
        if elegido.get("codigo_postal")
        else None,
        "rank_colonia_balanceado": int(rank) if rank is not None else None,
        "score_colonia_balanceado": float(elegido["score_balanceado"])
        if elegido.get("score_balanceado") is not None
        else None,
        "metodo_ranking_colonia": metodo,
        "top50_colonia": bool(rank is not None and int(rank) <= 50),
    }


def score_transporte(dist_m: float) -> float:
    if dist_m <= 300:
        return 100.0
    if dist_m >= 1500:
        return 0.0
    return 100.0 * (1500.0 - dist_m) / 1200.0


def enriquecer_local(
    base: dict,
    detalle: dict,
    metro: list[dict],
    metrobus: list[dict],
    competencia: list[dict],
    poligonos: list[dict],
    ranking_alc: dict[str, dict],
    ranking_col: list[dict],
    fecha: str,
) -> dict | None:
    lat = detalle.get("latitud")
    lon = detalle.get("longitud")
    precision = detalle.get("precision_coords")
    if lat is None or lon is None:
        respaldo = coords_colonia_denue(base["alcaldia"], base["colonia"])
        if respaldo is None:
            return None
        lat, lon = respaldo
        precision = "colonia"
    superficie = base.get("superficie_m2")
    if superficie is None:
        superficie = detalle.get("superficie_m2")
    precio_m2 = None
    if superficie not in (None, 0):
        precio_m2 = round(base["precio_mxn"] / float(superficie), 2)
    metro_est, dist_metro = estacion_mas_cercana(lat, lon, metro)
    mb_est, dist_mb = estacion_mas_cercana(lat, lon, metrobus)
    dist_trans = min(dist_metro, dist_mb)
    comps = contar_competencia(lat, lon, competencia)
    poly = alcaldia_poligono(lat, lon, poligonos)
    nota = ""
    if poly and poly != base["alcaldia"]:
        nota = f"El punto cae en {poly}"
    alc = ranking_alc.get(normalizar(base["alcaldia"]), {})
    col = emparejar_colonia(base["alcaldia"], base["colonia"], lat, lon, ranking_col)
    score_alc = alc.get("score_balanceado")
    score_col = col["score_colonia_balanceado"]
    if score_col is None:
        comp_zona = float(score_alc) if score_alc is not None else 0.0
    else:
        comp_zona = 0.7 * float(score_col) + 0.3 * float(score_alc or 0.0)
    return {
        "id": base["id"],
        "referencia_tecnocasa": detalle.get("referencia_tecnocasa") or "",
        "operacion": base["operacion"],
        "tipo_inmueble": base["tipo_inmueble"],
        "titulo": detalle.get("titulo")
        or f"{base['tipo_inmueble']} - {base['colonia']}",
        "precio_mxn": float(base["precio_mxn"]),
        "superficie_m2": float(superficie) if superficie is not None else None,
        "precio_m2": precio_m2,
        "alcaldia": base["alcaldia"],
        "colonia": base["colonia"],
        "codigo_postal": None,
        "direccion": detalle.get("direccion") or base["colonia"],
        "latitud": lat,
        "longitud": lon,
        "precision_coords": precision,
        "url": base["url"],
        "descripcion_corta": detalle.get("descripcion_corta") or "",
        "fecha_consulta": fecha,
        "alcaldia_poligono": poly or base["alcaldia"],
        "nota_alcaldia": nota,
        "metro_cercano": etiqueta_estacion(metro_est),
        "dist_metro_m": dist_metro,
        "metrobus_cercano": etiqueta_estacion(mb_est),
        "dist_metrobus_m": dist_mb,
        "dist_transporte_m": dist_trans,
        **comps,
        "alcaldia_prioritaria": base["alcaldia"] in ALCALDIAS_PRIORITARIAS,
        "rank_alcaldia_balanceado": int(alc["rank_balanceado"])
        if alc.get("rank_balanceado") is not None
        else None,
        "score_alcaldia_balanceado": float(score_alc) if score_alc is not None else None,
        **col,
        "comp_zona": round(comp_zona, 2),
        "comp_zona_pct": 0.0,
        "comp_transporte": round(score_transporte(dist_trans), 2),
        "comp_competencia": 0.0,
        "comp_precio_m2": None,
        "pesos_aplicados": "",
        "score_local": 0.0,
        "rank_local": 0,
    }


def calcular_scores(locales: list[dict]) -> None:
    for operacion in ("venta", "renta"):
        grupo = [fila for fila in locales if fila["operacion"] == operacion]
        if not grupo:
            continue
        zonas = [fila["comp_zona"] for fila in grupo]
        c500 = [fila["competencia_500m"] for fila in grupo]
        c1k = [fila["competencia_1km"] for fila in grupo]
        precios = [fila["precio_m2"] for fila in grupo if fila["precio_m2"] is not None]
        for fila in grupo:
            fila["comp_zona_pct"] = round(percentil(fila["comp_zona"], zonas, True), 2)
            baja = 0.5 * (
                percentil(fila["competencia_500m"], c500, False)
                + percentil(fila["competencia_1km"], c1k, False)
            )
            if fila["rapiboy_1km"] == 0 and fila["ampm_1km"] == 0:
                hueco = 100.0
            elif fila["rapiboy_1km"] == 0 or fila["ampm_1km"] == 0:
                hueco = 50.0
            else:
                hueco = 0.0
            fila["comp_competencia"] = round(0.7 * baja + 0.3 * hueco, 2)
            if fila["precio_m2"] is None or not precios:
                fila["comp_precio_m2"] = None
                fila["pesos_aplicados"] = (
                    "zona 43.75 / transporte 25 / competencia 31.25 / precio_m2 omitido"
                )
                score = (
                    0.4375 * fila["comp_zona_pct"]
                    + 0.25 * fila["comp_transporte"]
                    + 0.3125 * fila["comp_competencia"]
                )
            else:
                fila["comp_precio_m2"] = round(
                    percentil(fila["precio_m2"], precios, False), 2
                )
                fila["pesos_aplicados"] = (
                    "zona 35 / transporte 20 / competencia 25 / precio_m2 20"
                )
                score = (
                    0.35 * fila["comp_zona_pct"]
                    + 0.20 * fila["comp_transporte"]
                    + 0.25 * fila["comp_competencia"]
                    + 0.20 * fila["comp_precio_m2"]
                )
            fila["score_local"] = round(score, 2)
        orden = sorted(grupo, key=lambda item: (-item["score_local"], item["id"]))
        for i, fila in enumerate(orden, start=1):
            fila["rank_local"] = i


def totales_de(locales: list[dict]) -> dict:
    por_alcaldia: dict[str, dict[str, int]] = {}
    venta = sum(1 for fila in locales if fila["operacion"] == "venta")
    renta = sum(1 for fila in locales if fila["operacion"] == "renta")
    for fila in locales:
        cubeta = por_alcaldia.setdefault(fila["alcaldia"], {})
        cubeta[fila["operacion"]] = cubeta.get(fila["operacion"], 0) + 1
    return {
        "total": len(locales),
        "venta": venta,
        "renta": renta,
        "por_alcaldia": dict(sorted(por_alcaldia.items())),
    }


def construir_payload(locales: list[dict], fecha: str, n_detalle_ok: int) -> dict:
    return {
        "fuente": "https://tecnocasa.mx",
        "fecha_consulta": fecha,
        "consultas": {
            "venta": URL_VENTA,
            "renta": URL_RENTA,
            "detalle": (
                "https://tecnocasa.mx/detalle-inmueble/<slug> "
                f"({n_detalle_ok} páginas descargadas)"
            ),
        },
        "alcance": (
            "Solo tipo_inmueble = LOCAL COMERCIAL publicado por Tecnocasa en CDMX, "
            "venta y renta."
        ),
        "totales": totales_de(locales),
        "notas_datos": [
            "Precio, superficie, colonia, alcaldía, calle y descripción salen del anuncio publicado; precio_m2 = precio_mxn / superficie_m2 cuando hay superficie.",
            "Tecnocasa no publica código postal: codigo_postal queda null. cp_ranking es el CP del asentamiento DENUE/ranking emparejado por nombre de colonia y cercanía.",
            "Coordenadas: el mapa de cada anuncio de Tecnocasa usa un punto aproximado (~100 m). Si no hay setView, se usa la coordenada DENUE de la colonia.",
            "Si el anuncio no publica superficie, superficie_m2 y precio_m2 quedan null. No se infieren m² desde la descripción.",
            "Las distancias son Haversine en línea recta desde el punto del anuncio.",
            "competencia = puntos de Mercado Libre, AMPM, Rapiboy, PuntoPost y Pickit del GeoJSON del repositorio.",
        ],
        "score_local": {
            "rango": "0-100, calculado por separado dentro de venta y dentro de renta",
            "componentes": {
                "zona (35%)": "comp_zona = 0.7*score_colonia_balanceado + 0.3*score_alcaldia_balanceado. Si la colonia no está en el ranking se usa solo el score de la alcaldía. comp_zona_pct = percentil dentro de la misma operación.",
                "transporte (20%)": "dist = distancia a Metro o Metrobús más cercano; 100 si dist <= 300 m, 0 si dist >= 1500 m, lineal entre ambos.",
                "competencia (25%)": "0.7 * baja_saturacion + 0.3 * hueco; baja_saturacion = promedio de percentiles de baja competencia a 500 m y 1 km; hueco = 1 si no hay Rapiboy ni AMPM a 1 km, 0.5 si falta solo una, 0 si están ambas.",
                "precio_m2 (20%)": "Percentil invertido de precio_m2 dentro de la operación. Si no hay m2, se omite y se reescalan los otros pesos (zona 43.75%, transporte 25%, competencia 31.25%).",
            },
            "formula": "score_local = 0.35*comp_zona_pct + 0.20*comp_transporte + 0.25*comp_competencia + 0.20*comp_precio_m2",
            "percentil": "percentil = (valores peores + 0.5*(empates-1)) / (n-1)",
            "alcaldias_prioritarias": ALCALDIAS_PRIORITARIAS,
        },
        "fuentes_cruce": {
            "alcaldias": "dashboard/public/data/geo/cdmx_alcaldias.geojson",
            "colonias_denue": "data/geo/denue_asentamientos_coords.csv",
            "metro": "dashboard/public/data/geo/cdmx_metro_estaciones.geojson",
            "metrobus": "dashboard/public/data/geo/cdmx_metrobus_estaciones.geojson",
            "competencia": "dashboard/public/data/geo/cdmx_competencia_5_redes.geojson",
            "ranking_colonias": "dashboard/public/data/dashboard_data.json",
            "ranking_alcaldias": "dashboard/public/data/dashboard_data.json",
        },
        "locales": locales,
    }


def guardar_atomico(ruta: Path, contenido: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(contenido, encoding="utf-8")
    tmp.replace(ruta)


def guardar_salidas(payload: dict) -> None:
    texto = json.dumps(payload, ensure_ascii=False, indent=2)
    guardar_atomico(JSON_DERIVED, texto + "\n")
    guardar_atomico(JSON_DASHBOARD, texto + "\n")
    locales = payload["locales"]
    if not locales:
        return
    cols = list(locales[0].keys())
    tmp = CSV_DERIVED.with_name(CSV_DERIVED.name + ".tmp")
    CSV_DERIVED.parent.mkdir(parents=True, exist_ok=True)
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        for fila in locales:
            writer.writerow({k: ("" if fila[k] is None else fila[k]) for k in cols})
    tmp.replace(CSV_DERIVED)


def hay_respaldo() -> bool:
    return JSON_DERIVED.exists() or JSON_DASHBOARD.exists()


def fallback(mensaje: str, allow: bool) -> int:
    print(f"AVISO: {mensaje}")
    if hay_respaldo():
        print("Se conserva intacto el JSON existente de locales Tecnocasa.")
        return 0 if allow else 1
    print("No hay JSON previo de Tecnocasa para conservar.")
    return 0 if allow else 1


def descargar_detalles(tarjetas: list[dict]) -> dict[str, dict]:
    resultados: dict[str, dict] = {}

    def trabajo(tarjeta: dict) -> tuple[str, dict | None, str | None]:
        try:
            html_text = descargar(tarjeta["url"])
            return tarjeta["id"], parse_detalle(html_text), None
        except Exception as exc:  # noqa: BLE001
            return tarjeta["id"], None, str(exc)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futuros = [pool.submit(trabajo, tarjeta) for tarjeta in tarjetas]
        for fut in as_completed(futuros):
            id_, detalle, error = fut.result()
            if detalle is None:
                print(f"AVISO: no se pudo leer el detalle {id_}: {error}")
                continue
            resultados[id_] = detalle
    return resultados


def refrescar() -> dict:
    print("Consultando listados de Tecnocasa CDMX...")
    html_venta = descargar(URL_VENTA)
    html_renta = descargar(URL_RENTA)
    tarjetas = parse_tarjetas(html_venta, "venta") + parse_tarjetas(html_renta, "renta")
    if not tarjetas:
        raise RuntimeError("Tecnocasa devolvió 0 locales comerciales.")
    print(f"Tarjetas encontradas: {len(tarjetas)}")
    detalles = descargar_detalles(tarjetas)
    if not detalles:
        raise RuntimeError("No se pudo descargar ninguna página de detalle.")

    metro = cargar_estaciones(
        primera_existente(
            ROOT / "dashboard/public/data/geo/cdmx_metro_estaciones.geojson",
            ROOT / "data/geo/cdmx_metro_estaciones.geojson",
        )
    )
    metrobus = cargar_estaciones(
        primera_existente(
            ROOT / "dashboard/public/data/geo/cdmx_metrobus_estaciones.geojson",
            ROOT / "data/geo/cdmx_metrobus_estaciones.geojson",
        )
    )
    competencia = cargar_competencia(
        primera_existente(
            ROOT / "dashboard/public/data/geo/cdmx_competencia_5_redes.geojson",
            ROOT / "data/geo/cdmx_competencia_5_redes.geojson",
        )
    )
    poligonos = cargar_poligonos(
        primera_existente(
            ROOT / "dashboard/public/data/geo/cdmx_alcaldias.geojson",
            ROOT / "data/geo/cdmx_alcaldias.geojson",
        )
    )
    ranking_alc, ranking_col = cargar_rankings()
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    locales = []
    omitidos = 0
    vistos = set()
    for tarjeta in tarjetas:
        if tarjeta["id"] in vistos:
            continue
        detalle = detalles.get(tarjeta["id"])
        if detalle is None:
            omitidos += 1
            continue
        fila = enriquecer_local(
            tarjeta,
            detalle,
            metro,
            metrobus,
            competencia,
            poligonos,
            ranking_alc,
            ranking_col,
            fecha,
        )
        if fila is None:
            print(f"AVISO: sin coordenadas para {tarjeta['id']} ({tarjeta['colonia']}).")
            omitidos += 1
            continue
        vistos.add(tarjeta["id"])
        locales.append(fila)
    if not locales:
        raise RuntimeError("Ningún local quedó con datos suficientes.")
    calcular_scores(locales)
    locales.sort(key=lambda fila: (fila["operacion"], fila["rank_local"], fila["id"]))
    print(
        f"Locales listos: {len(locales)} "
        f"(venta {sum(1 for f in locales if f['operacion']=='venta')}, "
        f"renta {sum(1 for f in locales if f['operacion']=='renta')}, "
        f"omitidos {omitidos})"
    )
    return construir_payload(locales, fecha, len(detalles))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Refresca locales comerciales de Tecnocasa CDMX.")
    parser.add_argument(
        "--allow-fallback",
        action="store_true",
        help="Si Tecnocasa falla, conserva el JSON existente y sale con código 0.",
    )
    args = parser.parse_args(argv)
    try:
        payload = refrescar()
        guardar_salidas(payload)
        print(f"Guardado {JSON_DERIVED}")
        print(f"Guardado {CSV_DERIVED}")
        print(f"Guardado {JSON_DASHBOARD}")
        print(f"fecha_consulta: {payload['fecha_consulta']}")
        return 0
    except (urllib.error.URLError, TimeoutError, RuntimeError, OSError, ValueError) as exc:
        return fallback(f"No se pudo actualizar Tecnocasa ({exc}).", args.allow_fallback)


if __name__ == "__main__":
    raise SystemExit(main())
