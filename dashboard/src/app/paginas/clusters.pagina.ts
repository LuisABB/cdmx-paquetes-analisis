import { Component, computed, inject } from '@angular/core';
import { ChartConfiguration } from 'chart.js';
import { GraficaComponent } from '../componentes/grafica.component';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmt2 } from '../utilidades/formato';

const COLORES = ['#0f6e6b', '#c45c26', '#16324f', '#7a4ea3', '#2f7d4a', '#b08900'];

@Component({
  selector: 'app-clusters',
  imports: [GraficaComponent],
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Clusters y PCA</h2>
          <p>
            {{ payload.clustering.metodo }} k = {{ payload.clustering.k }},
            Silhouette = {{ fmt2(payload.clustering.silhouette) }}.
            PCA 1 explica {{ fmt2(payload.clustering.pca_varianza[0].varianza_explicada * 100) }} %
            y PCA 2 explica {{ fmt2(payload.clustering.pca_varianza[1].varianza_explicada * 100) }} %.
          </p>
        </header>

        <article class="tarjeta">
          <h3>Mapa PCA 2D coloreado por K-Means</h3>
          <app-grafica [config]="grafica()" />
        </article>

        <div class="perfiles">
          @for (perfil of payload.clustering.perfiles; track perfil.cluster_kmeans) {
            <article class="tarjeta">
              <h3>Cluster {{ perfil.cluster_kmeans }} · {{ perfil.n_alcaldias }} alcaldías</h3>
              <p>{{ perfil.descripcion }}</p>
              <p><strong>Integrantes:</strong> {{ perfil.alcaldias.join(', ') }}</p>
            </article>
          }
        </div>
      </section>
    }
  `,
  styles: `
    .perfiles {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem;
    }
    @media (max-width: 900px) {
      .perfiles { grid-template-columns: 1fr; }
    }
  `,
})
export class ClustersPagina {
  readonly datos = inject(DatosServicio);
  readonly fmt2 = fmt2;

  readonly grafica = computed<ChartConfiguration>(() => {
    const payload = this.datos.datos();
    const asignacion = payload?.clustering.asignacion ?? [];
    const grupos = new Map<number, typeof asignacion>();
    for (const fila of asignacion) {
      const lista = grupos.get(fila.cluster_kmeans) ?? [];
      lista.push(fila);
      grupos.set(fila.cluster_kmeans, lista);
    }
    return {
      type: 'scatter',
      data: {
        datasets: [...grupos.entries()].map(([cluster, filas]) => ({
          label: `Cluster ${cluster}`,
          data: filas.map((fila) => ({
            x: fila.pca_1,
            y: fila.pca_2,
            alcaldia: fila.alcaldia,
          })),
          backgroundColor: COLORES[(cluster - 1) % COLORES.length],
        })),
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const punto = ctx.raw as { x: number; y: number; alcaldia?: string };
                return `${punto.alcaldia ?? ''}: (${fmt2(punto.x)}, ${fmt2(punto.y)})`;
              },
            },
          },
        },
        scales: {
          x: { title: { display: true, text: 'PCA 1' } },
          y: { title: { display: true, text: 'PCA 2' } },
        },
      },
    };
  });
}
