import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  effect,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import * as L from 'leaflet';
import { LocalTecnocasa } from '../modelos/locales.modelos';
import { fmtEntero, fmtMoneda } from '../utilidades/formato';

const CENTRO_CDMX: L.LatLngExpression = [19.32, -99.14];
const ZOOM_CDMX = 10;
const LIMITES_CDMX = L.latLngBounds([19.04, -99.37], [19.6, -98.94]);

interface ColeccionAlcaldias {
  type: string;
  features: Array<{
    type: string;
    properties: { cve_alcaldia: string; alcaldia: string };
    geometry: GeoJSON.Geometry;
  }>;
}

interface EstacionTransporte {
  type: string;
  properties: { sistema: string; linea: string; nombre: string; color: string };
  geometry: GeoJSON.Point;
}

interface ColeccionEstaciones {
  type: string;
  features: EstacionTransporte[];
}

interface PuntoCompetencia {
  type: string;
  properties: { red: string; nombre: string; alcaldia: string | null };
  geometry: GeoJSON.Point;
}

interface ColeccionCompetencia {
  type: string;
  features: PuntoCompetencia[];
}

const REDES = [
  { clave: 'Mercado Libre', color: '#FFE600', borde: '#2D3277' },
  { clave: 'AMPM', color: '#0D47A1', borde: '#ffffff' },
  { clave: 'Rapiboy', color: '#E53935', borde: '#ffffff' },
  { clave: 'PuntoPost', color: '#7B1FA2', borde: '#ffffff' },
  { clave: 'Pickit', color: '#00A878', borde: '#ffffff' },
];

@Component({
  selector: 'app-mapa-locales',
  template: `
    <div class="mapa-bloque">
      <div class="controles-mapa">
        <label><input type="checkbox" [checked]="verAlcaldias()" (change)="toggle('alcaldias', $event)" /> Alcaldías</label>
        <label><input type="checkbox" [checked]="verMetro()" (change)="toggle('metro', $event)" /> Metro</label>
        <label><input type="checkbox" [checked]="verMetrobus()" (change)="toggle('metrobus', $event)" /> Metrobús</label>
        @for (red of redes; track red.clave) {
          <label>
            <input type="checkbox" [checked]="redActiva(red.clave)" (change)="toggleRed(red.clave, $event)" />
            <i class="punto-red" [style.background]="red.color" [style.borderColor]="red.borde"></i>
            {{ red.clave }}
          </label>
        }
        <button type="button" class="boton" (click)="centrar()">Centrar CDMX</button>
      </div>
      <div #lienzo class="lienzo-mapa" role="img" aria-label="Mapa de locales comerciales Tecnocasa en CDMX"></div>
      <p class="leyenda-locales">
        <i class="marca venta"></i> Venta
        · <i class="marca renta"></i> Renta
        · el marcador resaltado es el local elegido en la tabla
      </p>
      @if (errorCarga()) {
        <p class="aviso">{{ errorCarga() }}</p>
      }
    </div>
  `,
  styles: `
    .mapa-bloque { display: grid; gap: 0.8rem; }
    .controles-mapa { display: flex; flex-wrap: wrap; gap: 0.7rem 1rem; align-items: center; }
    .controles-mapa label { display: flex; gap: 0.35rem; align-items: center; color: #1c2430; }
    .punto-red, .marca {
      display: inline-block; width: 10px; height: 10px; border-radius: 50%;
      border: 1.5px solid #fff; vertical-align: middle;
    }
    .marca.venta { background: #16324f; }
    .marca.renta { background: #c45c26; }
    .lienzo-mapa {
      width: 100%; height: 620px; border-radius: 14px;
      border: 1px solid #ddd4c4; background: #e7eef2; z-index: 0;
    }
    .leyenda-locales { margin: 0; }
    .boton {
      border: 0; background: #0f6e6b; color: white;
      border-radius: 10px; padding: 0.45rem 0.75rem; cursor: pointer;
    }
    @media (max-width: 900px) { .lienzo-mapa { height: 480px; } }
  `,
})
export class MapaLocalesComponent implements AfterViewInit, OnDestroy {
  readonly locales = input.required<LocalTecnocasa[]>();
  readonly seleccionadoId = input<string | null>(null);
  readonly elegir = output<string>();

  readonly verAlcaldias = signal(true);
  readonly verMetro = signal(false);
  readonly verMetrobus = signal(false);
  readonly errorCarga = signal<string | null>(null);
  readonly redes = REDES;
  readonly redesActivas = signal<Record<string, boolean>>({
    'Mercado Libre': false,
    AMPM: false,
    Rapiboy: false,
    PuntoPost: false,
    Pickit: false,
  });

  private readonly lienzo = viewChild.required<ElementRef<HTMLDivElement>>('lienzo');
  private mapa: L.Map | null = null;
  private capaAlcaldias: L.GeoJSON | null = null;
  private capaLocales: L.LayerGroup | null = null;
  private capaMetro: L.GeoJSON | null = null;
  private capaMetrobus: L.GeoJSON | null = null;
  private capasCompetencia = new Map<string, L.GeoJSON>();
  private marcas = new Map<string, L.CircleMarker>();
  private vistaLista = false;

  constructor() {
    effect(() => {
      this.locales();
      this.seleccionadoId();
      this.verAlcaldias();
      this.verMetro();
      this.verMetrobus();
      this.redesActivas();
      if (this.vistaLista) {
        this.pintarCapas();
        this.enfocarSeleccionado();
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
    this.vistaLista = true;
    void this.cargarCapas();
    setTimeout(() => this.mapa?.invalidateSize(), 80);
  }

  ngOnDestroy(): void {
    this.mapa?.remove();
    this.mapa = null;
  }

  toggle(capa: 'alcaldias' | 'metro' | 'metrobus', evento: Event): void {
    const activo = (evento.target as HTMLInputElement).checked;
    if (capa === 'alcaldias') this.verAlcaldias.set(activo);
    if (capa === 'metro') this.verMetro.set(activo);
    if (capa === 'metrobus') this.verMetrobus.set(activo);
  }

  redActiva(clave: string): boolean {
    return Boolean(this.redesActivas()[clave]);
  }

  toggleRed(clave: string, evento: Event): void {
    const activo = (evento.target as HTMLInputElement).checked;
    this.redesActivas.update((actual) => ({ ...actual, [clave]: activo }));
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
      const [alcaldias, metroEst, metrobusEst, competencia] = await Promise.all([
        fetch('/data/geo/cdmx_alcaldias.geojson').then((r) => r.json() as Promise<ColeccionAlcaldias>),
        fetch('/data/geo/cdmx_metro_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
        fetch('/data/geo/cdmx_metrobus_estaciones.geojson').then((r) => r.json() as Promise<ColeccionEstaciones>),
        fetch('/data/geo/cdmx_competencia_5_redes.geojson').then((r) => r.json() as Promise<ColeccionCompetencia>),
      ]);
      if (!this.mapa) {
        return;
      }
      this.capaAlcaldias = L.geoJSON(alcaldias as GeoJSON.GeoJsonObject, {
        style: {
          color: '#16324f',
          weight: 1.2,
          fillColor: '#d9e4ea',
          fillOpacity: 0.45,
        },
        onEachFeature: (feat, layer) => {
          const nombre = String(feat.properties?.alcaldia ?? '');
          layer.bindTooltip(nombre, { sticky: true });
        },
      });
      this.capaMetro = this.crearEstaciones(metroEst, '#16324f');
      this.capaMetrobus = this.crearEstaciones(metrobusEst, '#c0392b');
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
    if (!this.mapa) {
      return;
    }
    this.capaAlcaldias?.remove();
    this.capaMetro?.remove();
    this.capaMetrobus?.remove();
    this.capaLocales?.remove();
    for (const capa of this.capasCompetencia.values()) {
      capa.remove();
    }

    if (this.verAlcaldias() && this.capaAlcaldias) {
      this.capaAlcaldias.addTo(this.mapa);
    }
    if (this.verMetro() && this.capaMetro) {
      this.capaMetro.addTo(this.mapa);
    }
    if (this.verMetrobus() && this.capaMetrobus) {
      this.capaMetrobus.addTo(this.mapa);
    }
    for (const red of this.redes) {
      const capa = this.capasCompetencia.get(red.clave);
      if (this.redActiva(red.clave) && capa) {
        capa.addTo(this.mapa);
      }
    }

    this.marcas.clear();
    this.capaLocales = L.layerGroup();
    const elegido = this.seleccionadoId();
    for (const local of this.locales()) {
      const activo = local.id === elegido;
      const venta = local.operacion === 'venta';
      const marca = L.circleMarker([local.latitud, local.longitud], {
        radius: activo ? 11 : 7,
        color: activo ? '#0f6e6b' : '#ffffff',
        weight: activo ? 3 : 1.5,
        fillColor: venta ? '#16324f' : '#c45c26',
        fillOpacity: 0.95,
      });
      marca.bindPopup(this.htmlPopup(local));
      marca.on('click', () => this.elegir.emit(local.id));
      this.capaLocales.addLayer(marca);
      this.marcas.set(local.id, marca);
    }
    this.capaLocales.addTo(this.mapa);
  }

  private enfocarSeleccionado(): void {
    const id = this.seleccionadoId();
    if (!id || !this.mapa) {
      return;
    }
    const marca = this.marcas.get(id);
    const local = this.locales().find((fila) => fila.id === id);
    if (!marca || !local) {
      return;
    }
    this.mapa.flyTo([local.latitud, local.longitud], Math.max(this.mapa.getZoom(), 14), {
      duration: 0.6,
    });
    marca.openPopup();
  }

  private htmlPopup(local: LocalTecnocasa): string {
    const m2 = local.superficie_m2 == null ? 'N/D' : `${fmtEntero(local.superficie_m2)} m²`;
    return (
      `<strong>${local.titulo}</strong><br>` +
      `${local.colonia} · ${local.alcaldia}<br>` +
      `${local.operacion === 'venta' ? 'Venta' : 'Renta'} · ${fmtMoneda(local.precio_mxn)} · ${m2}<br>` +
      `Score local: ${local.score_local}<br>` +
      `Metro: ${local.metro_cercano} (${fmtEntero(local.dist_metro_m)} m)<br>` +
      `Metrobús: ${local.metrobus_cercano} (${fmtEntero(local.dist_metrobus_m)} m)<br>` +
      `Competencia 500 m / 1 km: ${local.competencia_500m} / ${local.competencia_1km}<br>` +
      `<a href="${local.url}" target="_blank" rel="noopener noreferrer">Ver en Tecnocasa ↗</a>`
    );
  }

  private crearEstaciones(coleccion: ColeccionEstaciones, color: string): L.GeoJSON {
    return L.geoJSON(coleccion as GeoJSON.GeoJsonObject, {
      pointToLayer: (_feat, latlng) =>
        L.circleMarker(latlng, {
          radius: 3.5,
          fillColor: '#ffffff',
          fillOpacity: 1,
          color,
          weight: 1.5,
        }),
      onEachFeature: (feat, layer) => {
        const p = feat.properties as EstacionTransporte['properties'];
        layer.bindTooltip(`${p.sistema} · ${p.nombre}`, { sticky: true });
      },
    });
  }

  private crearCapasCompetencia(coleccion: ColeccionCompetencia): void {
    this.capasCompetencia.clear();
    for (const red of this.redes) {
      const feats = coleccion.features.filter((feat) => feat.properties.red === red.clave);
      const capa = L.geoJSON(
        { type: 'FeatureCollection', features: feats } as GeoJSON.GeoJsonObject,
        {
          pointToLayer: (_feat, latlng) =>
            L.circleMarker(latlng, {
              radius: red.clave === 'Rapiboy' ? 6 : 4.5,
              fillColor: red.color,
              fillOpacity: 0.95,
              color: red.borde,
              weight: 1.2,
            }),
          onEachFeature: (feat, layer) => {
            const p = feat.properties as PuntoCompetencia['properties'];
            layer.bindTooltip(`${p.red} · ${p.nombre || 'Punto'}`, { sticky: true });
          },
        },
      );
      this.capasCompetencia.set(red.clave, capa);
    }
  }
}
