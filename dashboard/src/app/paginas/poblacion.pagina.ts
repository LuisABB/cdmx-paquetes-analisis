import { Component, computed, inject } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { GraficaComponent } from '../componentes/grafica.component';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmt1, fmtEntero } from '../utilidades/formato';

@Component({
  selector: 'app-poblacion',
  imports: [GraficaComponent],
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Evolución poblacional</h2>
          <p>{{ payload.poblacion.nota_conapo }}</p>
        </header>

        <div class="dos">
          <article class="tarjeta">
            <h3>CONAPO 2020–2030: población, nacimientos y defunciones</h3>
            <app-grafica [config]="graficaConapo()" />
          </article>
          <article class="tarjeta">
            <h3>Cambio anual, diario y migración neta</h3>
            <app-grafica [config]="graficaCambio()" />
          </article>
        </div>

        <article class="tarjeta">
          <h3>Censo 2010–2020 por alcaldía</h3>
          <app-grafica [config]="graficaCenso()" />
          <div class="tabla-wrap">
            <table>
              <thead>
                <tr>
                  <th>Alcaldía</th>
                  <th>2010</th>
                  <th>2020</th>
                  <th>Cambio</th>
                  <th>Cambio %</th>
                  <th>Tasa anual %</th>
                  <th>Densidad 2020</th>
                </tr>
              </thead>
              <tbody>
                @for (fila of payload.poblacion.censo_alcaldias; track fila.cve_alcaldia) {
                  <tr>
                    <td>{{ fila.alcaldia }}</td>
                    <td>{{ fmtEntero(fila.poblacion_censo_2010) }}</td>
                    <td>{{ fmtEntero(fila.poblacion_censo_2020) }}</td>
                    <td>{{ fmtEntero(fila.cambio_2010_2020) }}</td>
                    <td>{{ fmt1(fila.cambio_pct_2010_2020) }}</td>
                    <td>{{ fmt1(fila.tasa_crec_anual_pct_2010_2020) }}</td>
                    <td>{{ fmt1(fila.densidad_2020_hab_km2) }}</td>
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
export class PoblacionPagina {
  readonly datos = inject(DatosServicio);
  readonly fmtEntero = fmtEntero;
  readonly fmt1 = fmt1;

  readonly graficaConapo = computed<ChartConfiguration>(() => {
    const serie =
      this.datos.datos()?.poblacion.conapo_entidad.filter((fila) => fila.ANIO >= 2020) ?? [];
    return {
      type: 'line',
      data: {
        labels: serie.map((fila) => String(fila.ANIO)),
        datasets: [
          {
            label: 'Población a mitad de año',
            data: serie.map((fila) => fila.pob_mitad_anio),
            borderColor: '#16324f',
            yAxisID: 'y',
          },
          {
            label: 'Nacimientos',
            data: serie.map((fila) => fila.NAC),
            borderColor: '#0f6e6b',
            yAxisID: 'y1',
          },
          {
            label: 'Defunciones',
            data: serie.map((fila) => fila.DEF),
            borderColor: '#c45c26',
            yAxisID: 'y1',
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { position: 'left' },
          y1: { position: 'right', grid: { drawOnChartArea: false } },
        },
      },
    };
  });

  readonly graficaCambio = computed<ChartConfiguration>(() => {
    const payload = this.datos.datos();
    const cambios = payload?.poblacion.conapo_cambio_2020_2030 ?? [];
    const serie =
      payload?.poblacion.conapo_entidad.filter((fila) => fila.ANIO >= 2020) ?? [];
    return {
      type: 'bar',
      data: {
        labels: cambios.map((fila) => String(fila.anio_fin)),
        datasets: [
          {
            type: 'bar',
            label: 'Cambio anual',
            data: cambios.map((fila) => fila.cambio_anual),
            backgroundColor: '#c45c26',
          },
          {
            type: 'line',
            label: 'Cambio diario promedio',
            data: cambios.map((fila) => fila.cambio_promedio_diario),
            borderColor: '#16324f',
          },
          {
            type: 'line',
            label: 'Migración neta interestatal',
            data: cambios.map((fila) => {
              const anio = serie.find((item) => item.ANIO === fila.anio_fin);
              return anio?.MIG_NET_EST ?? null;
            }),
            borderColor: '#0f6e6b',
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    };
  });

  readonly graficaCenso = computed<ChartConfiguration>(() => {
    const filas = this.datos.datos()?.poblacion.censo_alcaldias ?? [];
    return {
      type: 'bar',
      data: {
        labels: filas.map((fila) => fila.alcaldia),
        datasets: [
          {
            label: 'Censo 2010',
            data: filas.map((fila) => fila.poblacion_censo_2010),
            backgroundColor: '#9bb0c4',
          },
          {
            label: 'Censo 2020',
            data: filas.map((fila) => fila.poblacion_censo_2020),
            backgroundColor: '#16324f',
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    };
  });
}
