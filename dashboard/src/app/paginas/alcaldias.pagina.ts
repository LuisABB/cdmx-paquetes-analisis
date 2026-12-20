import { Component, computed, inject, signal } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { GraficaComponent } from '../componentes/grafica.component';
import { Alcaldia } from '../modelos/dashboard.modelos';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmt1, fmt2, fmtEntero } from '../utilidades/formato';

type Columna =
  | 'alcaldia'
  | 'rank_balanceado'
  | 'score_balanceado'
  | 'poblacion_censo_2020'
  | 'densidad_2020_hab_km2'
  | 'unidades_economicas_total'
  | 'comercio_menor_46'
  | 'comercio_mayor_43'
  | 'pct_con_sitio_web'
  | 'mensajeria_paqueteria_492'
  | 'paqueterias_por_10k_hab';

@Component({
  selector: 'app-alcaldias',
  imports: [GraficaComponent],
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Alcaldías</h2>
          <p>Comparativo de las 16 alcaldías con métricas DENUE, Censo 2020 e índice de oportunidad.</p>
        </header>

        <article class="tarjeta">
          <div class="controles">
            <label class="campo">
              Métrica de la gráfica
              <select [value]="metrica()" (change)="cambiarMetrica($event)">
                <option value="score_balanceado">Índice balanceado</option>
                <option value="unidades_economicas_total">Establecimientos</option>
                <option value="comercio_menor_46">Comercio menor</option>
                <option value="pct_con_sitio_web">% sitio web</option>
                <option value="densidad_2020_hab_km2">Densidad 2020</option>
                <option value="poblacion_censo_2020">Población 2020</option>
                <option value="mensajeria_paqueteria_492">Paqueterías</option>
              </select>
            </label>
            <label class="campo">
              Filtrar alcaldía
              <input type="search" [value]="filtro()" (input)="cambiarFiltro($event)" placeholder="Nombre de alcaldía" />
            </label>
          </div>
          <app-grafica [config]="grafica()" />
        </article>

        <article class="tarjeta">
          <h3>Tabla ordenable</h3>
          <div class="tabla-wrap">
            <table>
              <thead>
                <tr>
                  <th (click)="ordenar('rank_balanceado')">Rank</th>
                  <th (click)="ordenar('alcaldia')">Alcaldía</th>
                  <th (click)="ordenar('score_balanceado')">Índice</th>
                  <th (click)="ordenar('poblacion_censo_2020')">Pob. 2020</th>
                  <th (click)="ordenar('densidad_2020_hab_km2')">Densidad</th>
                  <th (click)="ordenar('unidades_economicas_total')">DENUE</th>
                  <th (click)="ordenar('comercio_menor_46')">C. menor</th>
                  <th (click)="ordenar('comercio_mayor_43')">C. mayor</th>
                  <th (click)="ordenar('pct_con_sitio_web')">% web</th>
                  <th (click)="ordenar('mensajeria_paqueteria_492')">Paquetes</th>
                  <th (click)="ordenar('paqueterias_por_10k_hab')">Paq./10 mil hab</th>
                </tr>
              </thead>
              <tbody>
                @for (fila of filas(); track fila.cve_alcaldia) {
                  <tr>
                    <td>{{ fila.rank_balanceado }}</td>
                    <td>{{ fila.alcaldia }}</td>
                    <td>{{ fmt2(fila.score_balanceado) }}</td>
                    <td>{{ fmtEntero(fila.poblacion_censo_2020) }}</td>
                    <td>{{ fmt1(fila.densidad_2020_hab_km2) }}</td>
                    <td>{{ fmtEntero(fila.unidades_economicas_total) }}</td>
                    <td>{{ fmtEntero(fila.comercio_menor_46) }}</td>
                    <td>{{ fmtEntero(fila.comercio_mayor_43) }}</td>
                    <td>{{ fmt2(fila.pct_con_sitio_web) }}</td>
                    <td>{{ fmtEntero(fila.mensajeria_paqueteria_492) }}</td>
                    <td>{{ fmt2(fila.paqueterias_por_10k_hab) }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </article>
      </section>
    }
  `,
})
export class AlcaldiasPagina {
  readonly datos = inject(DatosServicio);
  readonly filtro = signal('');
  readonly metrica = signal<Columna>('score_balanceado');
  readonly columna = signal<Columna>('rank_balanceado');
  readonly asc = signal(true);
  readonly fmtEntero = fmtEntero;
  readonly fmt1 = fmt1;
  readonly fmt2 = fmt2;

  readonly filas = computed(() => {
    const payload = this.datos.datos();
    if (!payload) {
      return [];
    }
    const texto = this.filtro().trim().toLocaleLowerCase('es-MX');
    const copia = payload.alcaldias.filter((fila) =>
      fila.alcaldia.toLocaleLowerCase('es-MX').includes(texto),
    );
    const col = this.columna();
    const dir = this.asc() ? 1 : -1;
    return copia.sort((a, b) => {
      const va = a[col];
      const vb = b[col];
      if (typeof va === 'string' && typeof vb === 'string') {
        return va.localeCompare(vb, 'es-MX') * dir;
      }
      return ((va as number) - (vb as number)) * dir;
    });
  });

  readonly grafica = computed<ChartConfiguration>(() => {
    const filas = [...(this.datos.datos()?.alcaldias ?? [])].sort(
      (a, b) => (b[this.metrica()] as number) - (a[this.metrica()] as number),
    );
    const clave = this.metrica();
    return {
      type: 'bar',
      data: {
        labels: filas.map((fila) => fila.alcaldia),
        datasets: [
          {
            label: clave,
            data: filas.map((fila) => fila[clave] as number),
            backgroundColor: '#16324f',
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
      },
    };
  });

  cambiarFiltro(evento: Event): void {
    this.filtro.set((evento.target as HTMLInputElement).value);
  }

  cambiarMetrica(evento: Event): void {
    this.metrica.set((evento.target as HTMLSelectElement).value as Columna);
  }

  ordenar(columna: Columna): void {
    if (this.columna() === columna) {
      this.asc.update((valor) => !valor);
    } else {
      this.columna.set(columna);
      this.asc.set(columna === 'alcaldia' || columna === 'rank_balanceado');
    }
  }
}
