import { Component, computed, inject, signal } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { GraficaComponent } from '../componentes/grafica.component';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmt1, fmtEntero, fmtPct } from '../utilidades/formato';

const COLORES: Record<string, string> = {
  Metro: '#e07a2f',
  Metrobús: '#c0392b',
  Cablebús: '#0f6e6b',
  Trolebús: '#2f6fed',
  RTP: '#2f7d4a',
  'Tren Ligero': '#7a4ea3',
  'Total CDMX': '#16324f',
};

@Component({
  selector: 'app-transporte',
  imports: [GraficaComponent],
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Transporte público (ETUP)</h2>
          <p>{{ payload.transporte.nota }}</p>
        </header>

        <article class="tarjeta">
          <div class="controles">
            <label class="campo">
              Vista
              <select [value]="vista()" (change)="cambiarVista($event)">
                <option value="mensual">Evolución mensual</option>
                <option value="anual">Totales anuales</option>
              </select>
            </label>
            <label class="campo">
              Sistema
              <select [value]="sistema()" (change)="cambiarSistema($event)">
                <option value="todos">Todos los sistemas</option>
                @for (item of payload.transporte.sistemas; track item) {
                  <option [value]="item">{{ item }}</option>
                }
                <option value="Total CDMX">Total CDMX</option>
              </select>
            </label>
          </div>
          <app-grafica [config]="graficaSerie()" />
        </article>

        <div class="dos">
          <article class="tarjeta">
            <h3>Participación anual</h3>
            <app-grafica [config]="graficaParticipacion()" />
          </article>
          <article class="tarjeta">
            <h3>Estacionalidad 2022–2024</h3>
            <p>Índice = promedio del mes / promedio mensual del mismo año.</p>
            <app-grafica [config]="graficaEstacionalidad()" />
          </article>
        </div>

        <article class="tarjeta">
          <h3>Crecimiento anual comparable</h3>
          <div class="tabla-wrap">
            <table>
              <thead>
                <tr>
                  <th>Año</th>
                  <th>Sistema</th>
                  <th>Meses</th>
                  <th>Pasajeros</th>
                  <th>Crecimiento</th>
                  <th>Nota</th>
                </tr>
              </thead>
              <tbody>
                @for (fila of payload.transporte.crecimiento_anual_comparable; track fila.anio + fila.sistema) {
                  <tr>
                    <td>{{ fila.anio }}</td>
                    <td>{{ fila.sistema }}</td>
                    <td>{{ fila.meses_comparados }}</td>
                    <td>{{ fmtEntero(fila.pasajeros) }}</td>
                    <td>{{ fmtPct(fila.crecimiento_ia_pct, 1) }}</td>
                    <td>{{ fila.nota }}</td>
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
export class TransportePagina {
  readonly datos = inject(DatosServicio);
  readonly vista = signal<'mensual' | 'anual'>('mensual');
  readonly sistema = signal('todos');
  readonly fmtEntero = fmtEntero;
  readonly fmtPct = fmtPct;
  readonly fmt1 = fmt1;

  readonly graficaSerie = computed<ChartConfiguration>(() => {
    const payload = this.datos.datos();
    if (!payload) {
      return { type: 'line', data: { labels: [], datasets: [] } };
    }
    if (this.vista() === 'anual') {
      const sistemas =
        this.sistema() === 'todos'
          ? payload.transporte.sistemas
          : [this.sistema()];
      const anios = [...new Set(payload.transporte.anual.map((fila) => fila.ANIO))];
      return {
        type: 'bar',
        data: {
          labels: anios.map(String),
          datasets: sistemas.map((sistema) => ({
            label: sistema,
            data: anios.map((anio) => {
              const fila = payload.transporte.anual.find(
                (item) => item.ANIO === anio && item.sistema === sistema,
              );
              return fila?.pasajeros_transportados ?? 0;
            }),
            backgroundColor: COLORES[sistema] ?? '#16324f',
          })),
        },
        options: { responsive: true, maintainAspectRatio: false },
      };
    }

    const sistemas =
      this.sistema() === 'todos'
        ? payload.transporte.sistemas
        : [this.sistema()];
    const fechas = [
      ...new Set(
        payload.transporte.mensual
          .filter((fila) => fila.sistema !== 'Total CDMX')
          .map((fila) => fila.fecha),
      ),
    ];
    return {
      type: 'line',
      data: {
        labels: fechas,
        datasets: sistemas.map((sistema) => ({
          label: sistema,
          data: fechas.map((fecha) => {
            const fila = payload.transporte.mensual.find(
              (item) => item.fecha === fecha && item.sistema === sistema,
            );
            return fila?.pasajeros ?? null;
          }),
          borderColor: COLORES[sistema] ?? '#16324f',
          backgroundColor: COLORES[sistema] ?? '#16324f',
          tension: 0.2,
          pointRadius: 0,
        })),
      },
      options: { responsive: true, maintainAspectRatio: false },
    };
  });

  readonly graficaParticipacion = computed<ChartConfiguration>(() => {
    const payload = this.datos.datos();
    const filas = payload?.transporte.participacion_anual.filter((fila) => fila.ANIO === 2024) ?? [];
    return {
      type: 'doughnut',
      data: {
        labels: filas.map((fila) => fila.sistema),
        datasets: [
          {
            data: filas.map((fila) => fila.participacion_pct),
            backgroundColor: filas.map((fila) => COLORES[fila.sistema] ?? '#16324f'),
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    };
  });

  readonly graficaEstacionalidad = computed<ChartConfiguration>(() => {
    const payload = this.datos.datos();
    const sistema = this.sistema() === 'todos' ? 'Total CDMX' : this.sistema();
    const filas =
      payload?.transporte.estacionalidad.filter((fila) => fila.sistema === sistema) ?? [];
    return {
      type: 'line',
      data: {
        labels: filas.map((fila) => fila.mes),
        datasets: [
          {
            label: `Estacionalidad ${sistema}`,
            data: filas.map((fila) => fila.indice_estacional_promedio),
            borderColor: COLORES[sistema] ?? '#0f6e6b',
            tension: 0.25,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: { y: { title: { display: true, text: 'Índice estacional' } } },
      },
    };
  });

  cambiarVista(evento: Event): void {
    this.vista.set((evento.target as HTMLSelectElement).value as 'mensual' | 'anual');
  }

  cambiarSistema(evento: Event): void {
    this.sistema.set((evento.target as HTMLSelectElement).value);
  }
}
