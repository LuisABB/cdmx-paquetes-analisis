import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { MapaLocalesComponent } from '../componentes/mapa-locales.component';
import {
  ALCALDIAS_HUECO,
  LocalTecnocasa,
  OperacionLocal,
} from '../modelos/locales.modelos';
import { LocalesServicio } from '../servicios/locales.servicio';
import { fmt1, fmtEntero, fmtMoneda } from '../utilidades/formato';

type FiltroOperacion = 'todos' | OperacionLocal;
type OrdenLocales =
  | 'score'
  | 'precio'
  | 'precio_m2'
  | 'transporte'
  | 'competencia';

@Component({
  selector: 'app-locales',
  imports: [MapaLocalesComponent],
  template: `
    <section class="pagina">
      <header>
        <h2>Locales comerciales en Tecnocasa</h2>
        <p>
          Anuncios reales de locales en venta y renta publicados en tecnocasa.mx,
          cruzados con el ranking de alcaldías y colonias, Metro, Metrobús y la
          competencia de las 5 redes. Los precios, superficies, coordenadas y URLs
          se muestran tal como vienen en el archivo de datos.
        </p>
        @if (locales.datos(); as payload) {
          <p>
            Última actualización: <strong>{{ payload.fecha_consulta }}</strong>.
            Se refresca automáticamente al iniciar con <code>npm start</code>
            o a mano con <code>npm run refresh:locales</code>.
          </p>
        }
      </header>

      @if (locales.cargando()) {
        <section class="tarjeta">
          <h3>Cargando locales…</h3>
          <p>Leyendo <code>dashboard/public/data/tecnocasa_locales_cdmx.json</code>.</p>
        </section>
      } @else if (locales.error(); as mensaje) {
        <section class="aviso">{{ mensaje }}</section>
      } @else if (locales.datos(); as payload) {
        <div class="kpis">
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(filtrados().length) }}</strong>
            <span>
              Locales filtrados · {{ fmtEntero(conteoVenta()) }} en venta ·
              {{ fmtEntero(conteoRenta()) }} en renta
            </span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ textoPrecioMediano() }}</strong>
            <span>Precio mediano · {{ textoPrecioM2() }}</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(enHueco()) }}</strong>
            <span>En Iztapalapa, Iztacalco, Venustiano Carranza o Álvaro Obregón</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(sinRapiboyAmpm()) }}</strong>
            <span>Sin Rapiboy ni AMPM a 1 km</span>
          </article>
        </div>

        <article class="tarjeta">
          <h3>Filtros</h3>
          <div class="pills" role="group" aria-label="Operación">
            <button type="button" [class.activo]="operacion() === 'todos'" (click)="operacion.set('todos')">Todos</button>
            <button type="button" [class.activo]="operacion() === 'venta'" (click)="operacion.set('venta')">Comprar (Venta)</button>
            <button type="button" [class.activo]="operacion() === 'renta'" (click)="operacion.set('renta')">Rentar (Renta)</button>
          </div>
          <div class="controles" style="margin-top: 0.9rem;">
            <label class="campo">
              <span>
                <input type="checkbox" [checked]="soloHueco()" (change)="cambiarHueco($event)" />
                Solo zonas recomendadas con hueco
              </span>
            </label>
            <label class="campo">
              Alcaldía
              <select [value]="alcaldia()" (change)="cambiarAlcaldia($event)">
                <option value="">Todas</option>
                @for (nombre of alcaldiasDisponibles(); track nombre) {
                  <option [value]="nombre">{{ nombre }}</option>
                }
              </select>
            </label>
            <label class="campo">
              Precio máximo (MXN)
              <input type="number" min="0" [value]="precioMax()" (input)="cambiarPrecioMax($event)" placeholder="Sin tope" />
            </label>
            <label class="campo">
              Superficie mínima (m²)
              <input type="number" min="0" [value]="superficieMin()" (input)="cambiarSuperficieMin($event)" placeholder="Sin mínimo" />
            </label>
            <label class="campo">
              Buscar colonia, dirección o descripción
              <input type="search" [value]="busqueda()" (input)="cambiarBusqueda($event)" placeholder="Ej. Del Valle, Zaragoza" />
            </label>
            <label class="campo">
              Ordenar por
              <select [value]="orden()" (change)="cambiarOrden($event)">
                <option value="score">Score recomendado</option>
                <option value="precio">Menor precio</option>
                <option value="precio_m2">Menor precio/m²</option>
                <option value="transporte">Más cerca de Metro/Metrobús</option>
                <option value="competencia">Menor competencia a 500 m</option>
              </select>
            </label>
          </div>
        </article>

        <article class="tarjeta">
          <h3>Mapa de locales filtrados</h3>
          <p>
            Cada punto usa las coordenadas del anuncio. Venta y renta se distinguen
            por color. Puedes encimar estaciones de Metro, Metrobús y la competencia.
          </p>
          <app-mapa-locales
            [locales]="filtrados()"
            [seleccionadoId]="seleccionadoId()"
            (elegir)="seleccionar($event)"
          />
        </article>

        <article class="tarjeta">
          <h3>Ranking de locales</h3>
          <p>
            El rank y el score se calcularon por separado dentro de venta y dentro de
            renta. Haz clic en una fila para centrar el local en el mapa.
          </p>
          @if (filtrados().length === 0) {
            <p class="aviso">Ningún local coincide con los filtros activos.</p>
          } @else {
            <div class="tabla-wrap tabla-locales">
              <table class="tabla-ancha">
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Score</th>
                    <th>Operación</th>
                    <th>Alcaldía y colonia</th>
                    <th>Precio</th>
                    <th>m²</th>
                    <th>Precio/m²</th>
                    <th>Metro / Metrobús</th>
                    <th>Competencia</th>
                    <th>Descripción</th>
                    <th>Anuncio</th>
                  </tr>
                </thead>
                <tbody>
                  @for (fila of filtrados(); track fila.id) {
                    <tr
                      [class.elegida]="fila.id === seleccionadoId()"
                      (click)="seleccionar(fila.id)"
                    >
                      <td>{{ fila.rank_local }}</td>
                      <td><span class="score-badge">{{ fmt1(fila.score_local) }}</span></td>
                      <td>
                        <span class="badge" [class.venta]="fila.operacion === 'venta'" [class.renta]="fila.operacion === 'renta'">
                          {{ fila.operacion === 'venta' ? 'Venta' : 'Renta' }}
                        </span>
                      </td>
                      <td>
                        <strong>{{ fila.alcaldia }}</strong><br />
                        {{ fila.colonia }}
                        @if (esHueco(fila)) {
                          <span class="badge hueco">Hueco</span>
                        }
                        @if (fila.top50_colonia) {
                          <span class="badge top">Top 50 colonias</span>
                        }
                      </td>
                      <td>{{ fmtMoneda(fila.precio_mxn) }}</td>
                      <td>{{ fila.superficie_m2 == null ? 'N/D' : fmtEntero(fila.superficie_m2) }}</td>
                      <td>{{ fila.precio_m2 == null ? 'N/D' : fmtMoneda(fila.precio_m2) }}</td>
                      <td>
                        {{ fila.metro_cercano }} · {{ fmtEntero(fila.dist_metro_m) }} m<br />
                        {{ fila.metrobus_cercano }} · {{ fmtEntero(fila.dist_metrobus_m) }} m
                      </td>
                      <td>
                        500 m: {{ fila.competencia_500m }} · 1 km: {{ fila.competencia_1km }}
                        @if (sinCompetenciaClave(fila)) {
                          <br /><span class="chip-ok">0 Rapiboy y 0 AMPM a 1 km</span>
                        }
                      </td>
                      <td class="desc">{{ fila.descripcion_corta }}</td>
                      <td>
                        <a
                          [href]="fila.url"
                          target="_blank"
                          rel="noopener noreferrer"
                          (click)="$event.stopPropagation()"
                        >Ver en Tecnocasa ↗</a>
                      </td>
                    </tr>
                  }
                </tbody>
              </table>
            </div>
          }
        </article>

        <article class="tarjeta">
          <h3>Nota metodológica</h3>
          <p>
            Fuente: {{ payload.fuente }}, consulta {{ payload.fecha_consulta }}.
            {{ payload.alcance }}
          </p>
          <p>
            El <code>score_local</code> (0–100) se calcula por separado en venta y en
            renta: 35% potencial de zona, 25% baja competencia + hueco Rapiboy/AMPM,
            20% cercanía a Metro/Metrobús y 20% relación precio/m². Si el anuncio no
            publica m², el componente de precio se omite y los demás pesos se reescalan.
          </p>
          <p>
            Las coordenadas de Tecnocasa tienen precisión aproximada (~100 m), salvo
            2 registros ubicados a nivel colonia. Las distancias son en línea recta y
            heredan esa aproximación. Tecnocasa no publica código postal.
          </p>
        </article>
      }
    </section>
  `,
  styles: `
    .tabla-locales { max-height: 720px; }
    .tabla-locales tbody tr { cursor: pointer; }
    .tabla-locales tbody tr.elegida { background: #eef6f5; }
    .tabla-locales td.desc { min-width: 240px; max-width: 320px; white-space: normal; }
    .tabla-ancha td:nth-child(2) { min-width: 0; }
    .badge { margin: 0.15rem 0.2rem 0 0; }
  `,
})
export class LocalesPagina implements OnInit {
  readonly locales = inject(LocalesServicio);
  readonly fmtEntero = fmtEntero;
  readonly fmt1 = fmt1;
  readonly fmtMoneda = fmtMoneda;

  readonly operacion = signal<FiltroOperacion>('todos');
  readonly soloHueco = signal(false);
  readonly alcaldia = signal('');
  readonly precioMax = signal('');
  readonly superficieMin = signal('');
  readonly busqueda = signal('');
  readonly orden = signal<OrdenLocales>('score');
  readonly seleccionadoId = signal<string | null>(null);

  readonly alcaldiasDisponibles = computed(() => {
    const payload = this.locales.datos();
    if (!payload) {
      return [];
    }
    return [...new Set(payload.locales.map((fila) => fila.alcaldia))].sort((a, b) =>
      a.localeCompare(b, 'es-MX'),
    );
  });

  readonly filtrados = computed(() => {
    const payload = this.locales.datos();
    if (!payload) {
      return [];
    }
    const operacion = this.operacion();
    const alcaldia = this.alcaldia();
    const hueco = this.soloHueco();
    const precioMax = this.numeroOpcional(this.precioMax());
    const superficieMin = this.numeroOpcional(this.superficieMin());
    const texto = this.busqueda().trim().toLocaleLowerCase('es-MX');
    const filas = payload.locales.filter((fila) => {
      if (operacion !== 'todos' && fila.operacion !== operacion) {
        return false;
      }
      if (hueco && !this.esHueco(fila)) {
        return false;
      }
      if (alcaldia && fila.alcaldia !== alcaldia) {
        return false;
      }
      if (precioMax != null && fila.precio_mxn > precioMax) {
        return false;
      }
      if (superficieMin != null && (fila.superficie_m2 == null || fila.superficie_m2 < superficieMin)) {
        return false;
      }
      if (texto) {
        const bolsa = `${fila.colonia} ${fila.direccion} ${fila.descripcion_corta} ${fila.titulo}`.toLocaleLowerCase(
          'es-MX',
        );
        if (!bolsa.includes(texto)) {
          return false;
        }
      }
      return true;
    });
    return [...filas].sort((a, b) => this.comparar(a, b));
  });

  readonly conteoVenta = computed(
    () => this.filtrados().filter((fila) => fila.operacion === 'venta').length,
  );
  readonly conteoRenta = computed(
    () => this.filtrados().filter((fila) => fila.operacion === 'renta').length,
  );
  readonly enHueco = computed(() => this.filtrados().filter((fila) => this.esHueco(fila)).length);
  readonly sinRapiboyAmpm = computed(
    () => this.filtrados().filter((fila) => this.sinCompetenciaClave(fila)).length,
  );

  ngOnInit(): void {
    void this.locales.cargar();
  }

  textoPrecioMediano(): string {
    const filas = this.filtrados();
    if (this.operacion() === 'todos') {
      const venta = this.mediana(filas.filter((f) => f.operacion === 'venta').map((f) => f.precio_mxn));
      const renta = this.mediana(filas.filter((f) => f.operacion === 'renta').map((f) => f.precio_mxn));
      return `Venta ${fmtMoneda(venta)} · Renta ${fmtMoneda(renta)}`;
    }
    return fmtMoneda(this.mediana(filas.map((f) => f.precio_mxn)));
  }

  textoPrecioM2(): string {
    const filas = this.filtrados();
    const medianaDe = (operacion?: 'venta' | 'renta') =>
      this.mediana(
        filas
          .filter((fila) => (operacion ? fila.operacion === operacion : true))
          .map((fila) => fila.precio_m2)
          .filter((valor): valor is number => valor != null),
      );
    if (this.operacion() === 'todos') {
      return `precio/m² mediano venta ${fmtMoneda(medianaDe('venta'))} · renta ${fmtMoneda(medianaDe('renta'))}`;
    }
    const mediana = medianaDe();
    return mediana == null ? 'precio/m² N/D' : `precio/m² mediano ${fmtMoneda(mediana)}`;
  }

  esHueco(fila: LocalTecnocasa): boolean {
    return (ALCALDIAS_HUECO as readonly string[]).includes(fila.alcaldia);
  }

  sinCompetenciaClave(fila: LocalTecnocasa): boolean {
    return fila.rapiboy_1km === 0 && fila.ampm_1km === 0;
  }

  seleccionar(id: string): void {
    this.seleccionadoId.set(id);
  }

  cambiarHueco(evento: Event): void {
    this.soloHueco.set((evento.target as HTMLInputElement).checked);
  }

  cambiarAlcaldia(evento: Event): void {
    this.alcaldia.set((evento.target as HTMLSelectElement).value);
  }

  cambiarPrecioMax(evento: Event): void {
    this.precioMax.set((evento.target as HTMLInputElement).value);
  }

  cambiarSuperficieMin(evento: Event): void {
    this.superficieMin.set((evento.target as HTMLInputElement).value);
  }

  cambiarBusqueda(evento: Event): void {
    this.busqueda.set((evento.target as HTMLInputElement).value);
  }

  cambiarOrden(evento: Event): void {
    this.orden.set((evento.target as HTMLSelectElement).value as OrdenLocales);
  }

  private comparar(a: LocalTecnocasa, b: LocalTecnocasa): number {
    const orden = this.orden();
    if (orden === 'precio') {
      return a.precio_mxn - b.precio_mxn || b.score_local - a.score_local;
    }
    if (orden === 'precio_m2') {
      return this.nuloAlFinal(a.precio_m2, b.precio_m2) || b.score_local - a.score_local;
    }
    if (orden === 'transporte') {
      return a.dist_transporte_m - b.dist_transporte_m || b.score_local - a.score_local;
    }
    if (orden === 'competencia') {
      return a.competencia_500m - b.competencia_500m || b.score_local - a.score_local;
    }
    return b.score_local - a.score_local || a.rank_local - b.rank_local;
  }

  private nuloAlFinal(a: number | null, b: number | null): number {
    if (a == null && b == null) return 0;
    if (a == null) return 1;
    if (b == null) return -1;
    return a - b;
  }

  private mediana(valores: number[]): number | null {
    if (!valores.length) {
      return null;
    }
    const ordenados = [...valores].sort((a, b) => a - b);
    const medio = Math.floor(ordenados.length / 2);
    if (ordenados.length % 2 === 1) {
      return ordenados[medio];
    }
    return (ordenados[medio - 1] + ordenados[medio]) / 2;
  }

  private numeroOpcional(valor: string): number | null {
    if (!valor.trim()) {
      return null;
    }
    const numero = Number(valor);
    return Number.isFinite(numero) ? numero : null;
  }
}
