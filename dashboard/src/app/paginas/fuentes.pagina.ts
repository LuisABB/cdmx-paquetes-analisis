import { Component, inject } from '@angular/core';
import { DatosServicio } from '../servicios/datos.servicio';
import { fmtEntero } from '../utilidades/formato';

@Component({
  selector: 'app-fuentes',
  template: `
    @if (datos.datos(); as payload) {
      <section class="pagina">
        <header>
          <h2>Fuentes y metodología</h2>
          <p>{{ payload.metodologia.indice }}</p>
        </header>

        <article class="tarjeta">
          <h3>Cómo se calcula el índice</h3>
          <p>{{ payload.metodologia.colonias }}</p>
          <ul>
            @for (item of payload.metodologia.limitaciones; track item) {
              <li>{{ item }}</li>
            }
          </ul>
        </article>

        <article class="tarjeta">
          <h3>Fuentes oficiales</h3>
          <div class="tabla-wrap">
            <table class="tabla-ancha">
              <thead>
                <tr>
                  <th>Tema</th>
                  <th>Fuente</th>
                  <th>Nivel</th>
                  <th>Fecha del dato</th>
                  <th>Estado</th>
                </tr>
              </thead>
              <tbody>
                @for (fuente of payload.fuentes.fuentes; track fuente.id) {
                  <tr>
                    <td>{{ fuente.tema }}</td>
                    <td>
                      @if (fuente.portal) {
                        <a [href]="fuente.portal" target="_blank" rel="noreferrer">{{ fuente.fuente }}</a>
                      } @else {
                        {{ fuente.fuente }}
                      }
                    </td>
                    <td>{{ fuente.nivel }}</td>
                    <td>{{ fuente.fecha_dato }}</td>
                    <td>{{ fuente.estado_http }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </article>

        <article class="tarjeta">
          <h3>Fuentes geográficas del mapa</h3>
          <p>{{ payload.geo.nota }}</p>
          <div class="tabla-wrap">
            <table class="tabla-ancha">
              <thead>
                <tr>
                  <th>Archivo</th>
                  <th>Contenido</th>
                  <th>Fuente</th>
                </tr>
              </thead>
              <tbody>
                @for (item of payload.fuentes.geograficas; track item.archivo) {
                  <tr>
                    <td>{{ item.archivo }}</td>
                    <td>{{ item.contenido }}</td>
                    <td>
                      @if (item.url_origen) {
                        <a [href]="item.url_origen" target="_blank" rel="noreferrer">{{ item.fuente }}</a>
                      } @else {
                        {{ item.fuente }}
                      }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </article>

        <article class="tarjeta">
          <h3>Datos extra desde México</h3>
          <p>{{ payload.metodologia.datos_extra.instruccion }}</p>
          <ul>
            @for (archivo of payload.metodologia.datos_extra.archivos; track archivo.archivo) {
              <li>
                <code>{{ archivo.archivo }}</code>: {{ archivo.contenido }}.
                <a [href]="archivo.url" target="_blank" rel="noreferrer">Portal oficial</a>
              </li>
            }
          </ul>
          <p>
            Estado actual:
            {{ payload.extras.integrados ? 'sí se integraron extras' : 'aún no hay extras en data/extra/' }}.
          </p>
          <ul>
            @for (aviso of payload.extras.avisos; track aviso) {
              <li>{{ aviso }}</li>
            }
          </ul>
        </article>

        @if (payload.extras.integrados) {
          <article class="tarjeta">
            <h3>Resúmenes extra integrados</h3>
            @if (payload.extras.tablas['metro_top_estaciones']; as estaciones) {
              <h4>Top estaciones del Metro (afluencia acumulada del archivo extra)</h4>
              <div class="tabla-wrap">
                <table>
                  <thead>
                    <tr><th>Línea</th><th>Estación</th><th>Afluencia</th></tr>
                  </thead>
                  <tbody>
                    @for (fila of estaciones; track fila['linea'] + '-' + fila['estacion']) {
                      <tr>
                        <td>{{ fila['linea'] }}</td>
                        <td>{{ fila['estacion'] }}</td>
                        <td>{{ fmtEntero(numero(fila['afluencia'])) }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }
            @if (payload.extras.tablas['metrobus_por_linea']; as lineas) {
              <h4>Metrobús por línea</h4>
              <div class="tabla-wrap">
                <table>
                  <thead>
                    <tr><th>Línea</th><th>Afluencia</th></tr>
                  </thead>
                  <tbody>
                    @for (fila of lineas; track fila['linea']) {
                      <tr>
                        <td>{{ fila['linea'] }}</td>
                        <td>{{ fmtEntero(numero(fila['afluencia'])) }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }
            @if (payload.extras.tablas['conapo_municipal_cdmx_ultimo_anio']; as mun) {
              <h4>CONAPO municipal, último año disponible</h4>
              <div class="tabla-wrap">
                <table>
                  <thead>
                    <tr><th>Alcaldía</th><th>Año</th><th>Población</th></tr>
                  </thead>
                  <tbody>
                    @for (fila of mun; track fila['cve_alcaldia']) {
                      <tr>
                        <td>{{ fila['alcaldia'] || fila['cve_alcaldia'] }}</td>
                        <td>{{ fila['anio'] }}</td>
                        <td>{{ fmtEntero(numero(fila['poblacion'])) }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
            }
          </article>
        }
      </section>
    }
  `,
})
export class FuentesPagina {
  readonly datos = inject(DatosServicio);
  readonly fmtEntero = fmtEntero;

  numero(valor: string | number | null | undefined): number | null {
    if (valor === null || valor === undefined || valor === '') {
      return null;
    }
    return Number(valor);
  }
}
