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
import { ALCALDIAS_HUECO, LocalTecnocasa } from '../modelos/locales.modelos';
import { fmt1, fmt2, fmtEntero, fmtMoneda, fmtPct } from '../utilidades/formato';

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

interface PuntoCompetencia {
  type: string;
  properties: {
    red: string;
    nombre: string;
    direccion: string | null;
    colonia: string | null;
    codigo_postal: string | null;
    alcaldia: string | null;
    entidad: string | null;
    en_cdmx: boolean;
    horario: string | null;
  };
  geometry: GeoJSON.Point;
}

interface ColeccionCompetencia {
  type: string;
  features: PuntoCompetencia[];
}

interface RedCompetencia {
  clave: string;
  etiqueta: string;
  conteo: number;
  color: string;
  borde: string;
  radio: number;
}

const REDES_COMPETENCIA: RedCompetencia[] = [
  { clave: 'Mercado Libre', etiqueta: 'Mercado Libre', conteo: 317, color: '#FFE600', borde: '#2D3277', radio: 4.5 },
  { clave: 'AMPM', etiqueta: 'AMPM', conteo: 46, color: '#0D47A1', borde: '#ffffff', radio: 4.5 },
  { clave: 'Rapiboy', etiqueta: 'Rapiboy', conteo: 11, color: '#E53935', borde: '#ffffff', radio: 6 },
  { clave: 'PuntoPost', etiqueta: 'PuntoPost', conteo: 704, color: '#7B1FA2', borde: '#ffffff', radio: 4 },
  { clave: 'Pickit', etiqueta: 'Pickit', conteo: 301, color: '#00A878', borde: '#ffffff', radio: 4.5 },
];

const ICONO_CASA = `
  <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">
    <path d="M3.5 14.5 16 4l12.5 10.5V28H3.5Z" fill="#16324f" stroke="#ffffff" stroke-width="2.2" stroke-linejoin="round"/>
    <rect x="13" y="18" width="6" height="10" fill="#ffffff"/>
  </svg>`;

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
      <div class="controles-mapa competencia">
        <span class="etiqueta-grupo">Competencia:</span>
        @for (red of redesCompetencia; track red.clave) {
          <label>
            <input
              type="checkbox"
              [checked]="redActiva(red.clave)"
              (change)="toggleRed(red.clave, $event)"
            />
            <i class="punto-red" [style.background]="red.color" [style.borderColor]="red.borde"></i>
            {{ red.etiqueta }} ({{ red.conteo }})
          </label>
        }
      </div>
      <div class="controles-mapa locales-tecnocasa">
        <span class="etiqueta-grupo">Locales Tecnocasa:</span>
        <label>
          <input type="checkbox" [checked]="verVenta()" (change)="toggleLocal('venta', $event)" />
          <i class="icono-casa-leyenda" aria-hidden="true"></i>
          Venta ({{ conteoVentaVisible() }}/{{ conteoVentaTotal() }})
        </label>
        <label>
          <input type="checkbox" [checked]="verRenta()" (change)="toggleLocal('renta', $event)" />
          <i class="icono-renta-leyenda">$</i>
          Renta ({{ conteoRentaVisible() }}/{{ conteoRentaTotal() }})
        </label>
        <label class="campo campo-compacto">
          Alcaldía
          <select [value]="alcaldiaLocal()" (change)="cambiarAlcaldiaLocal($event)">
            <option value="">Todas</option>
            @for (nombre of alcaldiasLocales(); track nombre) {
              <option [value]="nombre">{{ nombre }}</option>
            }
          </select>
        </label>
        <label>
          <input type="checkbox" [checked]="soloHueco()" (change)="cambiarHueco($event)" />
          Solo zonas con hueco
        </label>
        <label class="campo campo-compacto">
          Precio máximo (MXN)
          <input type="number" min="0" [value]="precioMax()" (input)="cambiarPrecioMax($event)" placeholder="Sin tope" />
        </label>
        @if (fechaLocales()) {
          <span class="fecha-locales">Actualizado: {{ fechaLocales() }}</span>
        }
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
        <div>
          <strong>Locales Tecnocasa</strong>
          <p><i class="icono-casa-leyenda" aria-hidden="true"></i> Venta · <i class="icono-renta-leyenda">$</i> Renta</p>
        </div>
      </div>
      @if (hayCompetenciaActiva()) {
        <div class="leyenda-competencia">
          <strong>Competencia activa</strong>
          @for (red of redesCompetencia; track red.clave) {
            @if (redActiva(red.clave)) {
              <span><i class="punto-red" [style.background]="red.color" [style.borderColor]="red.borde"></i> {{ red.etiqueta }}</span>
            }
          }
        </div>
      }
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
    .etiqueta-grupo { font-weight: 700; color: #16324f; }
    .punto-red {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      border: 1.5px solid #ffffff;
      box-shadow: 0 0 0 1px rgba(22, 50, 79, 0.15);
    }
    .leyenda-competencia {
      display: flex;
      flex-wrap: wrap;
      gap: 0.55rem 0.9rem;
      align-items: center;
      font-size: 0.92rem;
    }
    .leyenda-competencia span { display: inline-flex; gap: 0.3rem; align-items: center; }
    .lienzo-mapa {
      width: 100%;
      height: 680px;
      border-radius: 14px;
      border: 1px solid #ddd4c4;
      background: #e7eef2;
      z-index: 0;
    }
    .campo-compacto select,
    .campo-compacto input { min-width: 150px; }
    .fecha-locales { color: #5c6773; font-size: 0.9rem; }
    .leyenda {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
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
  readonly locales = input<LocalTecnocasa[]>([]);
  readonly fechaLocales = input<string | null>(null);

  readonly verAlcaldias = signal(true);
  readonly verZonas = signal(true);
  readonly verMetro = signal(true);
  readonly verMetrobus = signal(true);
  readonly topN = signal(30);
  readonly errorCarga = signal<string | null>(null);
  readonly redesCompetencia = REDES_COMPETENCIA;
  readonly redesActivas = signal<Record<string, boolean>>({
    'Mercado Libre': false,
    AMPM: false,
    Rapiboy: false,
    PuntoPost: false,
    Pickit: false,
  });
  readonly verVenta = signal(true);
  readonly verRenta = signal(true);
  readonly alcaldiaLocal = signal('');
  readonly soloHueco = signal(false);
  readonly precioMax = signal('');

  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');
  private mapa: L.Map | null = null;
  private capaAlcaldias: L.GeoJSON | null = null;
  private capaZonas: L.LayerGroup | null = null;
  private capaMetro: L.GeoJSON | null = null;
  private capaMetrobus: L.GeoJSON | null = null;
  private capaEstacionesMetro: L.GeoJSON | null = null;
  private capaEstacionesMetrobus: L.GeoJSON | null = null;
  private capasCompetencia = new Map<string, L.GeoJSON>();
  private capaLocales: L.LayerGroup | null = null;
  private rendererCompetencia: L.Canvas | null = null;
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
      this.redesActivas();
      this.topN();
      this.locales();
      this.verVenta();
      this.verRenta();
      this.alcaldiaLocal();
      this.soloHueco();
      this.precioMax();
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
    this.mapa.createPane('competenciaRedes');
    this.mapa.createPane('zonasPrioritarias');
    this.mapa.createPane('localesTecnocasa');
    const paneLineas = this.mapa.getPane('lineasTransporte');
    const paneEstaciones = this.mapa.getPane('estacionesTransporte');
    const paneCompetencia = this.mapa.getPane('competenciaRedes');
    const paneZonas = this.mapa.getPane('zonasPrioritarias');
    const paneLocales = this.mapa.getPane('localesTecnocasa');
    if (paneLineas) paneLineas.style.zIndex = '410';
    if (paneEstaciones) paneEstaciones.style.zIndex = '450';
    if (paneCompetencia) paneCompetencia.style.zIndex = '520';
    if (paneZonas) paneZonas.style.zIndex = '650';
    if (paneLocales) paneLocales.style.zIndex = '680';
    const panePopup = this.mapa.getPane('popupPane');
    if (panePopup) panePopup.style.zIndex = '750';
    this.rendererCompetencia = L.canvas({ pane: 'competenciaRedes', padding: 0.3 });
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

  redActiva(clave: string): boolean {
    return Boolean(this.redesActivas()[clave]);
  }

  hayCompetenciaActiva(): boolean {
    return Object.values(this.redesActivas()).some(Boolean);
  }

  toggleRed(clave: string, evento: Event): void {
    const activo = (evento.target as HTMLInputElement).checked;
    this.redesActivas.update((actual) => ({ ...actual, [clave]: activo }));
  }

  toggleLocal(operacion: 'venta' | 'renta', evento: Event): void {
    const activo = (evento.target as HTMLInputElement).checked;
    if (operacion === 'venta') this.verVenta.set(activo);
    if (operacion === 'renta') this.verRenta.set(activo);
  }

  cambiarAlcaldiaLocal(evento: Event): void {
    this.alcaldiaLocal.set((evento.target as HTMLSelectElement).value);
  }

  cambiarHueco(evento: Event): void {
    this.soloHueco.set((evento.target as HTMLInputElement).checked);
  }

  cambiarPrecioMax(evento: Event): void {
    this.precioMax.set((evento.target as HTMLInputElement).value);
  }

  alcaldiasLocales(): string[] {
    return [...new Set(this.locales().map((fila) => fila.alcaldia))].sort((a, b) =>
      a.localeCompare(b, 'es-MX'),
    );
  }

  conteoVentaTotal(): number {
    return this.locales().filter((fila) => fila.operacion === 'venta').length;
  }

  conteoRentaTotal(): number {
    return this.locales().filter((fila) => fila.operacion === 'renta').length;
  }

  conteoVentaVisible(): number {
    return this.localesVisibles().filter((fila) => fila.operacion === 'venta').length;
  }

  conteoRentaVisible(): number {
    return this.localesVisibles().filter((fila) => fila.operacion === 'renta').length;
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
      const [alcaldias, metro, metrobus, metroEst, metrobusEst, competencia] = await Promise.all([
        fetch('/data/geo/cdmx_alcaldias.geojson').then((r) => r.json() as Promise<ColeccionAlcaldias>),
        fetch('/data/geo/cdmx_metro_lineas.geojson').then((r) => r.json() as Promise<ColeccionLineas>),
        fetch('/data/geo/cdmx_metrobus_lineas.geojson').then((r) => r.json() as Promise<ColeccionLineas>),
        fetch('/data/geo/cdmx_metro_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
        fetch('/data/geo/cdmx_metrobus_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
        fetch('/data/geo/cdmx_competencia_5_redes.geojson').then((r) => r.json() as Promise<ColeccionCompetencia>),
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
      this.crearCapasCompetencia(competencia);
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
    this.capaLocales?.remove();
    for (const capa of this.capasCompetencia.values()) {
      capa.remove();
    }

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
    for (const red of this.redesCompetencia) {
      const capa = this.capasCompetencia.get(red.clave);
      if (this.redActiva(red.clave) && capa) {
        capa.addTo(this.mapa);
      }
    }
    if (this.verZonas() && this.capaZonas) {
      this.capaZonas.addTo(this.mapa);
    }
    this.capaLocales = L.layerGroup();
    for (const local of this.localesVisibles()) {
      const marca = L.marker([local.latitud, local.longitud], {
        pane: 'localesTecnocasa',
        icon: this.iconoLocal(local.operacion),
        keyboard: true,
        title: `${local.operacion === 'venta' ? 'Venta' : 'Renta'} · ${local.colonia}`,
      });
      marca.bindPopup(this.htmlLocal(local));
      this.capaLocales.addLayer(marca);
    }
    if (this.capaLocales.getLayers().length) {
      this.capaLocales.addTo(this.mapa);
    }
    this.actualizarRadiosEstaciones();
  }

  private localesBase(): LocalTecnocasa[] {
    const alcaldia = this.alcaldiaLocal();
    const hueco = this.soloHueco();
    const tope = this.precioMax().trim() ? Number(this.precioMax()) : null;
    return this.locales().filter((fila) => {
      if (hueco && !(ALCALDIAS_HUECO as readonly string[]).includes(fila.alcaldia)) {
        return false;
      }
      if (alcaldia && fila.alcaldia !== alcaldia) {
        return false;
      }
      if (tope != null && Number.isFinite(tope) && fila.precio_mxn > tope) {
        return false;
      }
      return fila.latitud != null && fila.longitud != null;
    });
  }

  private localesVisibles(): LocalTecnocasa[] {
    return this.localesBase().filter((fila) =>
      fila.operacion === 'venta' ? this.verVenta() : this.verRenta(),
    );
  }

  private iconoLocal(operacion: 'venta' | 'renta'): L.DivIcon {
    if (operacion === 'venta') {
      return L.divIcon({
        className: 'marcador-local venta',
        html: ICONO_CASA,
        iconSize: [28, 28],
        iconAnchor: [14, 28],
        popupAnchor: [0, -26],
      });
    }
    return L.divIcon({
      className: 'marcador-local renta',
      html: '<span class="icono-renta-mapa">$</span>',
      iconSize: [26, 26],
      iconAnchor: [13, 26],
      popupAnchor: [0, -24],
    });
  }

  private htmlLocal(local: LocalTecnocasa): string {
    const m2 = local.superficie_m2 == null ? 'N/D' : `${fmtEntero(local.superficie_m2)} m²`;
    const precioM2 = local.precio_m2 == null ? 'N/D' : fmtMoneda(local.precio_m2);
    const hueco =
      local.rapiboy_1km === 0 && local.ampm_1km === 0
        ? '<br>Sin Rapiboy ni AMPM a 1 km'
        : '';
    const url = local.url.startsWith('https://tecnocasa.mx/')
      ? local.url
      : 'https://tecnocasa.mx/';
    return (
      `<strong>Operación: <span class="${local.operacion === 'renta' ? 'badge-renta-popup' : 'badge-venta-popup'}">${local.operacion === 'venta' ? 'Venta' : 'Renta'}</span></strong><br>` +
      `${this.escapar(local.colonia)} · ${this.escapar(local.alcaldia)}<br>` +
      `Score local: ${fmt1(local.score_local)}<br>` +
      `Precio: ${fmtMoneda(local.precio_mxn)} · Superficie: ${m2} · Precio/m²: ${precioM2}<br>` +
      `Metro: ${this.escapar(local.metro_cercano)} (${fmtEntero(local.dist_metro_m)} m)<br>` +
      `Metrobús: ${this.escapar(local.metrobus_cercano)} (${fmtEntero(local.dist_metrobus_m)} m)<br>` +
      `Competencia 500 m / 1 km: ${local.competencia_500m} / ${local.competencia_1km}` +
      hueco +
      `<br>${this.escapar(local.descripcion_corta)}<br>` +
      `<a href="${url}" target="_blank" rel="noopener noreferrer">Ver en Tecnocasa ↗</a>`
    );
  }

  private escapar(texto: string): string {
    return texto
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;');
  }

  private crearCapasCompetencia(coleccion: ColeccionCompetencia): void {
    this.capasCompetencia.clear();
    for (const red of this.redesCompetencia) {
      const feats = coleccion.features.filter((feat) => feat.properties.red === red.clave);
      const capa = L.geoJSON(
        { type: 'FeatureCollection', features: feats } as GeoJSON.GeoJsonObject,
        {
          pane: 'competenciaRedes',
          pointToLayer: (_feat, latlng) =>
            L.circleMarker(latlng, {
              pane: 'competenciaRedes',
              renderer: this.rendererCompetencia ?? undefined,
              radius: red.radio,
              fillColor: red.color,
              fillOpacity: 0.95,
              color: red.borde,
              weight: red.clave === 'Mercado Libre' ? 1.5 : 1.2,
            }),
          onEachFeature: (feat, layer) =>
            this.enlazarCompetencia(feat as PuntoCompetencia, layer),
        },
      );
      this.capasCompetencia.set(red.clave, capa);
    }
  }

  private enlazarCompetencia(feat: PuntoCompetencia, layer: L.Layer): void {
    const p = feat.properties;
    const lugar = p.en_cdmx ? 'Alcaldía' : 'Municipio';
    const partes = [
      `<strong>${p.red}</strong> · ${p.nombre || 'Sin nombre'}`,
      p.direccion ? `Dirección: ${p.direccion}` : '',
      p.colonia || p.codigo_postal
        ? `Colonia/CP: ${p.colonia || '—'} · ${p.codigo_postal || '—'}`
        : '',
      p.alcaldia ? `${lugar}: ${p.alcaldia}` : '',
      p.horario ? `Horario: ${p.horario}` : '',
    ].filter(Boolean);
    const html = partes.join('<br>');
    layer.bindTooltip(`${p.red} · ${p.nombre || 'Punto'}`, { sticky: true });
    layer.bindPopup(html);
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
