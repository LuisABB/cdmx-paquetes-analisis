import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  effect,
  input,
  signal,
  viewChild,
} from '@angular/core';
import * as L from 'leaflet';
import {
  AlcaldiaRankingVivo,
  Colonia,
} from '../modelos/dashboard.modelos';
import { fmt1, fmt2, fmtEntero, fmtPct } from '../utilidades/formato';

const CENTRO_CDMX: L.LatLngExpression = [19.32, -99.14];
const ZOOM_CDMX = 10;
const LIMITES_CDMX = L.latLngBounds([19.04, -99.37], [19.6, -98.94]);

interface LineaTransporte {
  type: string;
  properties: {
    sistema: string;
    linea: string;
    nombre: string;
    color: string;
    recorrido: string;
  };
  geometry: GeoJSON.Geometry;
}

interface ColeccionLineas {
  type: string;
  features: LineaTransporte[];
}

interface EstacionTransporte {
  type: string;
  properties: {
    sistema: string;
    linea: string;
    linea_corta: string;
    nombre: string;
    color: string;
    correspondencias: string[];
  };
  geometry: GeoJSON.Point;
}

interface ColeccionEstaciones {
  type: string;
  features: EstacionTransporte[];
}

interface ColeccionAlcaldias {
  type: string;
  features: Array<{
    type: string;
    properties: { cve_alcaldia: string; alcaldia: string };
    geometry: GeoJSON.Geometry;
  }>;
}

@Component({
  selector: 'app-mapa-cdmx',
  template: `
    <div class="mapa-bloque">
      <div class="controles-mapa">
        <label><input type="checkbox" [checked]="verAlcaldias()" (change)="toggle('alcaldias', $event)" /> Alcaldías</label>
        <label><input type="checkbox" [checked]="verZonas()" (change)="toggle('zonas', $event)" /> Mejores zonas</label>
        <label><input type="checkbox" [checked]="verMetro()" (change)="toggle('metro', $event)" /> Metro</label>
        <label><input type="checkbox" [checked]="verMetrobus()" (change)="toggle('metrobus', $event)" /> Metrobús</label>
        <label class="campo">
          Zonas visibles
          <select [value]="topN()" (change)="cambiarTop($event)">
            <option value="15">Top 15</option>
            <option value="30">Top 30</option>
            <option value="50">Top 50</option>
          </select>
        </label>
        <button type="button" class="boton" (click)="centrar()">Centrar CDMX</button>
      </div>
      <div #lienzo class="lienzo-mapa" role="img" aria-label="Mapa interactivo de la Ciudad de México"></div>
      <div class="leyenda">
        <div>
          <strong>Puntaje en vivo</strong>
          <div class="escala">
            <span>Bajo</span>
            <i class="barra"></i>
            <span>Alto</span>
          </div>
        </div>
        <div>
          <strong>Mejores zonas</strong>
          <p><i class="punto top"></i> Top 10 · <i class="punto"></i> resto del Top seleccionado</p>
        </div>
        <div>
          <strong>Transporte</strong>
          <p><i class="linea metro"></i> Metro (trazo sólido) · <i class="linea metrobus"></i> Metrobús (trazo discontinuo)</p>
          <p><i class="estacion"></i> Círculos blancos con borde de color: estaciones</p>
        </div>
      </div>
      @if (errorCarga()) {
        <p class="aviso">{{ errorCarga() }}</p>
      }
    </div>
  `,
  styles: `
    .mapa-bloque { display: grid; gap: 0.8rem; }
    .controles-mapa {
      display: flex;
      flex-wrap: wrap;
      gap: 0.7rem 1rem;
      align-items: center;
    }
    .controles-mapa label { display: flex; gap: 0.35rem; align-items: center; color: #1c2430; }
    .lienzo-mapa {
      width: 100%;
      height: 680px;
      border-radius: 14px;
      border: 1px solid #ddd4c4;
      background: #e7eef2;
      z-index: 0;
    }
    .leyenda {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 0.8rem;
      font-size: 0.92rem;
    }
    .leyenda p { margin: 0.25rem 0 0; }
    .escala { display: flex; align-items: center; gap: 0.45rem; margin-top: 0.3rem; }
    .barra {
      flex: 1;
      height: 10px;
      border-radius: 999px;
      background: linear-gradient(90deg, #ffecc4, #7eb8b0, #2a6f86, #16324f);
    }
    .punto, .linea { display: inline-block; vertical-align: middle; }
    .punto {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #c45c26;
      border: 1px solid #fff;
    }
    .punto.top { width: 14px; height: 14px; background: #16324f; }
    .linea { width: 28px; height: 0; border-top: 3px solid #e07a2f; }
    .linea.metrobus { border-top: 2px dashed #c0392b; }
    .estacion {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #ffffff;
      border: 2px solid #e07a2f;
      vertical-align: middle;
    }
    .boton {
      border: 0;
      background: #0f6e6b;
      color: white;
      border-radius: 10px;
      padding: 0.45rem 0.75rem;
      cursor: pointer;
    }
    @media (max-width: 900px) {
      .leyenda { grid-template-columns: 1fr; }
      .lienzo-mapa { height: 520px; }
    }
  `,
})
export class MapaCdmxComponent implements AfterViewInit, OnDestroy {
  readonly ranking = input.required<AlcaldiaRankingVivo[]>();
  readonly colonias = input.required<Colonia[]>();
  readonly escenario = input.required<string>();

  readonly verAlcaldias = signal(true);
  readonly verZonas = signal(true);
  readonly verMetro = signal(true);
  readonly verMetrobus = signal(true);
  readonly topN = signal(30);
  readonly errorCarga = signal<string | null>(null);

  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');
  private mapa: L.Map | null = null;
  private capaAlcaldias: L.GeoJSON | null = null;
  private capaZonas: L.LayerGroup | null = null;
  private capaMetro: L.GeoJSON | null = null;
  private capaMetrobus: L.GeoJSON | null = null;
  private capaEstacionesMetro: L.GeoJSON | null = null;
  private capaEstacionesMetrobus: L.GeoJSON | null = null;
  private alcaldiasGeo: ColeccionAlcaldias | null = null;
  private vistaLista = false;

  constructor() {
    effect(() => {
      this.ranking();
      this.colonias();
      this.escenario();
      this.verAlcaldias();
      this.verZonas();
      this.verMetro();
      this.verMetrobus();
      this.topN();
      if (this.vistaLista) {
        this.pintarCapas();
      }
    });
  }

  ngAfterViewInit(): void {
    this.mapa = L.map(this.lienzo().nativeElement, {
      center: CENTRO_CDMX,
      zoom: ZOOM_CDMX,
      zoomSnap: 0.25,
      scrollWheelZoom: true,
    });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap',
      maxZoom: 18,
    }).addTo(this.mapa);
    this.mapa.createPane('lineasTransporte');
    this.mapa.createPane('estacionesTransporte');
    this.mapa.createPane('zonasPrioritarias');
    const paneLineas = this.mapa.getPane('lineasTransporte');
    const paneEstaciones = this.mapa.getPane('estacionesTransporte');
    const paneZonas = this.mapa.getPane('zonasPrioritarias');
    if (paneLineas) paneLineas.style.zIndex = '410';
    if (paneEstaciones) paneEstaciones.style.zIndex = '450';
    if (paneZonas) paneZonas.style.zIndex = '650';
    this.mapa.on('zoomend', () => this.actualizarRadiosEstaciones());
    this.vistaLista = true;
    void this.cargarCapas();
    setTimeout(() => this.mapa?.invalidateSize(), 80);
  }

  ngOnDestroy(): void {
    this.mapa?.remove();
    this.mapa = null;
  }

  toggle(capa: 'alcaldias' | 'zonas' | 'metro' | 'metrobus', evento: Event): void {
    const activo = (evento.target as HTMLInputElement).checked;
    if (capa === 'alcaldias') this.verAlcaldias.set(activo);
    if (capa === 'zonas') this.verZonas.set(activo);
    if (capa === 'metro') this.verMetro.set(activo);
    if (capa === 'metrobus') this.verMetrobus.set(activo);
  }

  cambiarTop(evento: Event): void {
    this.topN.set(Number((evento.target as HTMLSelectElement).value));
  }

  centrar(): void {
    if (!this.mapa) {
      return;
    }
    if (this.capaAlcaldias) {
      this.mapa.fitBounds(this.capaAlcaldias.getBounds(), { padding: [12, 12] });
      return;
    }
    this.mapa.fitBounds(LIMITES_CDMX, { padding: [16, 16] });
  }

  private async cargarCapas(): Promise<void> {
    try {
      const [alcaldias, metro, metrobus, metroEst, metrobusEst] = await Promise.all([
        fetch('/data/geo/cdmx_alcaldias.geojson').then((r) => r.json() as Promise<ColeccionAlcaldias>),
        fetch('/data/geo/cdmx_metro_lineas.geojson').then((r) => r.json() as Promise<ColeccionLineas>),
        fetch('/data/geo/cdmx_metrobus_lineas.geojson').then((r) => r.json() as Promise<ColeccionLineas>),
        fetch('/data/geo/cdmx_metro_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
        fetch('/data/geo/cdmx_metrobus_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
      ]);
      this.alcaldiasGeo = alcaldias;
      if (!this.mapa) {
        return;
      }
      this.capaMetro = L.geoJSON(metro as GeoJSON.GeoJsonObject, {
        pane: 'lineasTransporte',
        style: (feat) => ({
          color: feat?.properties?.color ?? '#333333',
          weight: 4,
          opacity: 0.95,
        }),
        onEachFeature: (feat, layer) => this.enlazarLinea(feat as LineaTransporte, layer),
      });
      this.capaMetrobus = L.geoJSON(metrobus as GeoJSON.GeoJsonObject, {
        pane: 'lineasTransporte',
        style: (feat) => ({
          color: feat?.properties?.color ?? '#333333',
          weight: 2.5,
          opacity: 0.9,
          dashArray: '7 6',
        }),
        onEachFeature: (feat, layer) => this.enlazarLinea(feat as LineaTransporte, layer),
      });
      this.capaEstacionesMetro = this.crearCapaEstaciones(metroEst, 'metro');
      this.capaEstacionesMetrobus = this.crearCapaEstaciones(metrobusEst, 'metrobus');
      this.pintarCapas();
      this.centrar();
    } catch {
      this.errorCarga.set(
        'No se pudieron cargar las capas geográficas. Corre python run_pipeline.py y recarga el tablero.',
      );
    }
  }

  private pintarCapas(): void {
    if (!this.mapa || !this.alcaldiasGeo) {
      return;
    }
    this.capaAlcaldias?.remove();
    this.capaZonas?.remove();
    this.capaMetro?.remove();
    this.capaMetrobus?.remove();
    this.capaEstacionesMetro?.remove();
    this.capaEstacionesMetrobus?.remove();

    const porCve = new Map(this.ranking().map((fila) => [fila.cve_alcaldia, fila]));
    const scores = this.ranking().map((fila) => fila.score_vivo);
    const min = Math.min(...scores, 0);
    const max = Math.max(...scores, 1);

    this.capaAlcaldias = L.geoJSON(this.alcaldiasGeo as GeoJSON.GeoJsonObject, {
      style: (feat) => {
        const cve = String(feat?.properties?.cve_alcaldia ?? '');
        const fila = porCve.get(cve);
        return {
          color: '#16324f',
          weight: 1.2,
          fillColor: this.colorPuntaje(fila?.score_vivo ?? min, min, max),
          fillOpacity: 0.78,
        };
      },
      onEachFeature: (feat, layer) => {
        const cve = String(feat.properties?.cve_alcaldia ?? '');
        const fila = porCve.get(cve);
        const html = fila
          ? `<strong>${fila.alcaldia}</strong><br>` +
            `Lugar: ${fila.rank_vivo}<br>` +
            `Puntaje actual: ${fmt2(fila.score_vivo)}<br>` +
            `Densidad comercial: ${fmt1(fila.densidad_comercial_km2)} u/km²<br>` +
            `Población 2020: ${fmtEntero(fila.poblacion_censo_2020)}<br>` +
            `Paqueterías / 10 mil hab: ${fmt2(fila.paqueterias_por_10k_hab)}`
          : `<strong>${feat.properties?.alcaldia ?? ''}</strong>`;
        layer.bindTooltip(html, { sticky: true });
        layer.bindPopup(html);
      },
    });

    this.capaZonas = L.layerGroup();
    for (const zona of this.zonasVisibles()) {
      if (zona.latitud == null || zona.longitud == null) {
        continue;
      }
      const top10 = this.rankZona(zona) <= 10;
      const marca = L.circleMarker([zona.latitud, zona.longitud], {
        pane: 'zonasPrioritarias',
        radius: top10 ? 9 : 6,
        color: '#ffffff',
        weight: 1.5,
        fillColor: top10 ? '#16324f' : '#c45c26',
        fillOpacity: 0.92,
      });
      const html =
        `<strong>${zona.asentamiento}</strong><br>` +
        `CP ${zona.codigo_postal} · ${zona.alcaldia}<br>` +
        `Establecimientos: ${fmtEntero(zona.unidades_total)}<br>` +
        `Comercio al por menor: ${fmtEntero(zona.comercio_menor_46)}<br>` +
        `% con sitio web (alcaldía): ${fmtPct(zona.pct_con_sitio_web_alcaldia, 1)}<br>` +
        `Paqueterías: ${fmtEntero(zona.mensajeria_paqueteria_492)}<br>` +
        `Puntaje: ${fmt2(this.scoreZona(zona))} · lugar ${this.rankZona(zona)}`;
      marca.bindTooltip(html, { sticky: true });
      marca.bindPopup(html);
      this.capaZonas.addLayer(marca);
    }

    if (this.verAlcaldias() && this.capaAlcaldias) {
      this.capaAlcaldias.addTo(this.mapa);
    }
    if (this.verMetrobus() && this.capaMetrobus) {
      this.capaMetrobus.addTo(this.mapa);
    }
    if (this.verMetro() && this.capaMetro) {
      this.capaMetro.addTo(this.mapa);
    }
    if (this.verMetrobus() && this.capaEstacionesMetrobus) {
      this.capaEstacionesMetrobus.addTo(this.mapa);
    }
    if (this.verMetro() && this.capaEstacionesMetro) {
      this.capaEstacionesMetro.addTo(this.mapa);
    }
    if (this.verZonas() && this.capaZonas) {
      this.capaZonas.addTo(this.mapa);
    }
    this.actualizarRadiosEstaciones();
  }

  private crearCapaEstaciones(
    coleccion: ColeccionEstaciones,
    sistema: 'metro' | 'metrobus',
  ): L.GeoJSON {
    return L.geoJSON(coleccion as GeoJSON.GeoJsonObject, {
      pane: 'estacionesTransporte',
      pointToLayer: (feat, latlng) =>
        L.circleMarker(latlng, {
          pane: 'estacionesTransporte',
          radius: this.radioEstacion(sistema),
          fillColor: '#ffffff',
          fillOpacity: 1,
          color: feat.properties?.color ?? '#333333',
          weight: sistema === 'metro' ? 2 : 1.5,
        }),
      onEachFeature: (feat, layer) =>
        this.enlazarEstacion(feat as EstacionTransporte, layer),
    });
  }

  private radioEstacion(sistema: 'metro' | 'metrobus'): number {
    const zoom = this.mapa?.getZoom() ?? 11;
    if (sistema === 'metro') {
      if (zoom >= 15) return 6;
      if (zoom >= 13) return 5;
      return 3.5;
    }
    if (zoom >= 15) return 5;
    if (zoom >= 13) return 4;
    return 2.5;
  }

  private actualizarRadiosEstaciones(): void {
    this.capaEstacionesMetro?.eachLayer((layer) => {
      if (layer instanceof L.CircleMarker) {
        layer.setRadius(this.radioEstacion('metro'));
      }
    });
    this.capaEstacionesMetrobus?.eachLayer((layer) => {
      if (layer instanceof L.CircleMarker) {
        layer.setRadius(this.radioEstacion('metrobus'));
      }
    });
  }

  private enlazarEstacion(feat: EstacionTransporte, layer: L.Layer): void {
    const props = feat.properties;
    const titulo = `${props.sistema} · ${props.linea} — ${props.nombre}`;
    const correspondencias = props.correspondencias ?? [];
    const extra =
      correspondencias.length > 1
        ? `<br>Transbordo: ${correspondencias.join(', ')}`
        : '';
    layer.bindTooltip(titulo, { sticky: true });
    layer.bindPopup(`<strong>${titulo}</strong>${extra}`);
  }

  private zonasVisibles(): Colonia[] {
    const clave = this.escenario();
    return [...this.colonias()]
      .filter((fila) => fila.latitud != null && fila.longitud != null)
      .sort((a, b) => this.rankZona(a, clave) - this.rankZona(b, clave))
      .slice(0, this.topN());
  }

  private rankZona(fila: Colonia, clave = this.escenario()): number {
    if (clave === 'comercio_digital') return fila.rank_comercio_digital;
    if (clave === 'densidad_poblacion') return fila.rank_densidad_poblacion;
    return fila.rank_balanceado;
  }

  private scoreZona(fila: Colonia): number {
    if (this.escenario() === 'comercio_digital') return fila.score_comercio_digital;
    if (this.escenario() === 'densidad_poblacion') return fila.score_densidad_poblacion;
    return fila.score_balanceado;
  }

  private colorPuntaje(valor: number, min: number, max: number): string {
    const t = max === min ? 0.5 : (valor - min) / (max - min);
    const r = Math.round(255 - t * 233);
    const g = Math.round(236 - t * 186);
    const b = Math.round(196 - t * 117);
    return `rgb(${r}, ${g}, ${b})`;
  }

  private enlazarLinea(feat: LineaTransporte, layer: L.Layer): void {
    const props = feat.properties;
    const html = `<strong>${props.nombre}</strong><br>${props.recorrido}`;
    layer.bindTooltip(html, { sticky: true });
    layer.bindPopup(html);
  }
}
