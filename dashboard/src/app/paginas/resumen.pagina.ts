import { Component, OnInit, computed, effect, inject, signal } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { GraficaComponent } from '../componentes/grafica.component';
import { MapaCdmxComponent } from '../componentes/mapa-cdmx.component';
import { DatosServicio } from '../servicios/datos.servicio';
import { IndiceServicio } from '../servicios/indice.servicio';
import { LocalesServicio } from '../servicios/locales.servicio';
import { fmt1, fmt2, fmtEntero, fmtPct } from '../utilidades/formato';

@Component({
  selector: 'app-resumen',
  imports: [GraficaComponent, MapaCdmxComponent],
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Resumen y simulador de escenarios</h2>
          <p>{{ payload.metadata.aviso_datos }} Generado el {{ payload.metadata.generado }}.</p>
        </header>

        <div class="kpis">
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(payload.kpis.establecimientos_denue) }}</strong>
            <span>Establecimientos DENUE 11_2026</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(payload.kpis.poblacion_censo_2020) }}</strong>
            <span>Habitantes Censo 2020</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(payload.kpis.mensajeria_paqueteria_492) }}</strong>
            <span>Mensajerías y paqueterías (SCIAN 492)</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtPct(payload.kpis.pct_con_sitio_web_cdmx, 1) }}</strong>
            <span>Unidades DENUE con sitio web</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ payload.kpis.lider_balanceado }}</strong>
            <span>Líder escenario balanceado ({{ fmt2(payload.kpis.score_lider_balanceado) }})</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtEntero(payload.kpis.conapo_poblacion_2026) }}</strong>
            <span>Población CONAPO a mitad de 2026</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmt1(payload.kpis.cambio_diario_ultimo_periodo) }}</strong>
            <span>Cambio diario {{ payload.kpis.periodo_cambio_diario }}</span>
          </article>
          <article class="tarjeta kpi">
            <strong>{{ fmtPct(payload.kpis.participacion_metro_2024_pct, 1) }}</strong>
            <span>Participación del Metro en ETUP 2024</span>
          </article>
        </div>

        <article class="tarjeta">
          <h3>Mapa interactivo de la Ciudad de México</h3>
          <p>
            Las alcaldías se colorean con el puntaje en vivo del simulador.
            Los puntos son las mejores colonias/CP con coordenadas reales DENUE.
            Las líneas de Metro y Metrobús usan el color oficial del GTFS de SEMOVI.
            Los locales de Tecnocasa aparecen como casa (venta) o $ (renta).
          </p>
          @if (locales.error(); as mensaje) {
            <p class="aviso">{{ mensaje }}</p>
          }
          <app-mapa-cdmx
            [ranking]="ranking()"
            [colonias]="payload.colonias.ranking"
            [escenario]="escenarioClave()"
            [locales]="locales.datos()?.locales ?? []"
            [fechaLocales]="locales.datos()?.fecha_consulta ?? null"
          />
        </article>

        <div class="dos">
          <article class="tarjeta">
            <h3>Simulador de pesos</h3>
            <p>
              Elige un escenario para cargar sus pesos oficiales y muévelos para
              recalcular el ranking de las 16 alcaldías en el navegador. Los pesos se
              normalizan para sumar 1. La competencia de paqueterías sigue restando.
            </p>
            <div class="controles">
              <label class="campo">
                Escenario
                <select [value]="escenarioClave()" (change)="cambiarEscenario($event)">
                  @for (escenario of payload.escenarios_alcaldia; track escenario.clave) {
                    <option [value]="escenario.clave">{{ escenario.etiqueta }}</option>
                  }
                </select>
              </label>
              <button type="button" class="boton" (click)="restaurar()">Restaurar pesos del escenario</button>
            </div>
            <div class="sliders">
              @for (variable of payload.variables_indice_alcaldia; track variable.variable) {
                <label>
                  <span>{{ variable.etiqueta }} · {{ variable.sentido }}</span>
                  <input
                    type="range"
                    min="0"
                    max="100"
                    [value]="pesoVisible(variable.variable)"
                    (input)="moverPeso(variable.variable, $event)"
                  />
                  <em>{{ pesoVisible(variable.variable) }}</em>
                </label>
              }
            </div>
          </article>

          <article class="tarjeta">
            <h3>Ranking en vivo</h3>
            <p>Líder actual: <strong>{{ ranking()[0]?.alcaldia }}</strong> ({{ fmt2(ranking()[0]?.score_vivo) }}).</p>
            <app-grafica [config]="graficaRanking()" />
          </article>
        </div>

        <article class="tarjeta">
          <h3>Tabla del ranking recalculado</h3>
          <div class="tabla-wrap">
            <table>
              <thead>
                <tr>
                  <th>Lugar</th>
                  <th>Alcaldía</th>
                  <th>Índice en vivo</th>
                  <th>Balanceado</th>
                  <th>Comercio/Digital</th>
                  <th>Densidad/Población</th>
                </tr>
              </thead>
              <tbody>
                @for (fila of ranking(); track fila.cve_alcaldia) {
                  <tr>
                    <td>{{ fila.rank_vivo }}</td>
                    <td>{{ fila.alcaldia }}</td>
                    <td>{{ fmt2(fila.score_vivo) }}</td>
                    <td>{{ fila.rank_balanceado }} · {{ fmt2(fila.score_balanceado) }}</td>
                    <td>{{ fila.rank_comercio_digital }} · {{ fmt2(fila.score_comercio_digital) }}</td>
                    <td>{{ fila.rank_densidad_poblacion }} · {{ fmt2(fila.score_densidad_poblacion) }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </article>
      </section>
    }
  `,
  styles: `
    .sliders {
      display: grid;
      gap: 0.65rem;
      margin-top: 1rem;
    }
    .sliders label {
      display: grid;
      grid-template-columns: 1fr 140px 36px;
      gap: 0.5rem;
      align-items: center;
      font-size: 0.9rem;
    }
    .boton {
      border: 0;
      background: #0f6e6b;
      color: white;
      border-radius: 10px;
      padding: 0.5rem 0.8rem;
      cursor: pointer;
    }
  `,
})
export class ResumenPagina implements OnInit {
  readonly datos = inject(DatosServicio);
  readonly locales = inject(LocalesServicio);
  private readonly indice = inject(IndiceServicio);
  readonly escenarioClave = signal('balanceado');
  readonly pesos = signal<Record<string, number>>({});
  readonly fmtEntero = fmtEntero;
  readonly fmt1 = fmt1;
  readonly fmt2 = fmt2;
  readonly fmtPct = fmtPct;

  readonly ranking = computed(() => {
    const payload = this.datos.datos();
    if (!payload) {
      return [];
    }
    const pesos = Object.keys(this.pesos()).length
      ? this.pesos()
      : this.indice.pesosDeEscenario(
          payload.escenarios_alcaldia[0],
          payload.variables_indice_alcaldia,
        );
    return this.indice.recalcular(
      payload.alcaldias,
      payload.variables_indice_alcaldia,
      pesos,
    );
  });

  readonly graficaRanking = computed<ChartConfiguration>(() => {
    const filas = this.ranking();
    return {
      type: 'bar',
      data: {
        labels: filas.map((fila) => fila.alcaldia),
        datasets: [
          {
            label: 'Índice en vivo (0–100)',
            data: filas.map((fila) => fila.score_vivo),
            backgroundColor: '#0f6e6b',
          },
        ],
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { min: 0, max: 100 } },
      },
    };
  });

  constructor() {
    effect(() => {
      if (this.datos.datos() && Object.keys(this.pesos()).length === 0) {
        this.restaurar();
      }
    });
  }

  ngOnInit(): void {
    void this.locales.cargar();
  }

  pesoVisible(variable: string): number {
    return Math.round((this.pesos()[variable] ?? 0) * 100);
  }

  cambiarEscenario(evento: Event): void {
    const clave = (evento.target as HTMLSelectElement).value;
    this.escenarioClave.set(clave);
    this.restaurar();
  }

  restaurar(): void {
    const payload = this.datos.datos();
    if (!payload) {
      return;
    }
    const escenario =
      payload.escenarios_alcaldia.find((item) => item.clave === this.escenarioClave()) ??
      payload.escenarios_alcaldia[0];
    this.pesos.set(
      this.indice.pesosDeEscenario(escenario, payload.variables_indice_alcaldia),
    );
  }

  moverPeso(variable: string, evento: Event): void {
    const valor = Number((evento.target as HTMLInputElement).value) / 100;
    this.pesos.update((actual) => ({ ...actual, [variable]: valor }));
  }
}
