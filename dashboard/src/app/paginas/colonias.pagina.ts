import { Component, computed, inject, signal } from '@angular/core';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmt2, fmtEntero } from '../utilidades/formato';

@Component({
  selector: 'app-colonias',
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Colonias y códigos postales</h2>
          <p>{{ payload.colonias.nota }} Hay {{ fmtEntero(payload.colonias.n_ranking) }} zonas en el ranking.</p>
        </header>

        <article class="tarjeta">
          <div class="controles">
            <label class="campo">
              Buscar colonia, CP o alcaldía
              <input type="search" [value]="busqueda()" (input)="cambiarBusqueda($event)" placeholder="Ej. Centro, 06000, Benito Juárez" />
            </label>
            <label class="campo">
              Alcaldía
              <select [value]="alcaldia()" (change)="cambiarAlcaldia($event)">
                <option value="">Todas</option>
                @for (item of payload.alcaldias; track item.cve_alcaldia) {
                  <option [value]="item.alcaldia">{{ item.alcaldia }}</option>
                }
              </select>
            </label>
            <label class="campo">
              Ordenar por
              <select [value]="escenario()" (change)="cambiarEscenario($event)">
                <option value="balanceado">Balanceado</option>
                <option value="comercio_digital">Comercio/Digital</option>
                <option value="densidad_poblacion">Densidad/Población</option>
              </select>
            </label>
          </div>
          <p>Mostrando {{ fmtEntero(filas().length) }} resultados (máximo 150 en pantalla).</p>
          <div class="tabla-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Colonia / asentamiento</th>
                  <th>CP</th>
                  <th>Alcaldía</th>
                  <th>Unidades</th>
                  <th>C. menor</th>
                  <th>C. mayor</th>
                  <th>Paqueterías</th>
                  <th>Índice</th>
                </tr>
              </thead>
              <tbody>
                @for (fila of filas(); track fila.etiqueta) {
                  <tr>
                    <td>{{ rank(fila) }}</td>
                    <td>{{ fila.asentamiento }}</td>
                    <td>{{ fila.codigo_postal }}</td>
                    <td>{{ fila.alcaldia }}</td>
                    <td>{{ fmtEntero(fila.unidades_total) }}</td>
                    <td>{{ fmtEntero(fila.comercio_menor_46) }}</td>
                    <td>{{ fmtEntero(fila.comercio_mayor_43) }}</td>
                    <td>{{ fmtEntero(fila.mensajeria_paqueteria_492) }}</td>
                    <td>{{ fmt2(score(fila)) }}</td>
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
export class ColoniasPagina {
  readonly datos = inject(DatosServicio);
  readonly busqueda = signal('');
  readonly alcaldia = signal('');
  readonly escenario = signal<'balanceado' | 'comercio_digital' | 'densidad_poblacion'>(
    'balanceado',
  );
  readonly fmtEntero = fmtEntero;
  readonly fmt2 = fmt2;

  readonly filas = computed(() => {
    const payload = this.datos.datos();
    if (!payload) {
      return [];
    }
    const texto = this.busqueda().trim().toLocaleLowerCase('es-MX');
    const alcaldia = this.alcaldia();
    const clave = this.escenario();
    return payload.colonias.ranking
      .filter((fila) => {
        const coincideAlcaldia = !alcaldia || fila.alcaldia === alcaldia;
        const bolsa = `${fila.asentamiento} ${fila.codigo_postal} ${fila.alcaldia}`.toLocaleLowerCase(
          'es-MX',
        );
        return coincideAlcaldia && (!texto || bolsa.includes(texto));
      })
      .sort((a, b) => this.rankDe(a, clave) - this.rankDe(b, clave))
      .slice(0, 150);
  });

  rank(fila: { rank_balanceado: number; rank_comercio_digital: number; rank_densidad_poblacion: number }): number {
    return this.rankDe(fila, this.escenario());
  }

  score(fila: {
    score_balanceado: number;
    score_comercio_digital: number;
    score_densidad_poblacion: number;
  }): number {
    if (this.escenario() === 'comercio_digital') {
      return fila.score_comercio_digital;
    }
    if (this.escenario() === 'densidad_poblacion') {
      return fila.score_densidad_poblacion;
    }
    return fila.score_balanceado;
  }

  cambiarBusqueda(evento: Event): void {
    this.busqueda.set((evento.target as HTMLInputElement).value);
  }

  cambiarAlcaldia(evento: Event): void {
    this.alcaldia.set((evento.target as HTMLSelectElement).value);
  }

  cambiarEscenario(evento: Event): void {
    this.escenario.set(
      (evento.target as HTMLSelectElement).value as
        | 'balanceado'
        | 'comercio_digital'
        | 'densidad_poblacion',
    );
  }

  private rankDe(
    fila: {
      rank_balanceado: number;
      rank_comercio_digital: number;
      rank_densidad_poblacion: number;
    },
    clave: string,
  ): number {
    if (clave === 'comercio_digital') {
      return fila.rank_comercio_digital;
    }
    if (clave === 'densidad_poblacion') {
      return fila.rank_densidad_poblacion;
    }
    return fila.rank_balanceado;
  }
}
