import { Routes } from '@angular/router';
import { ResumenPagina } from './paginas/resumen.pagina';
import { LocalesPagina } from './paginas/locales.pagina';
import { AlcaldiasPagina } from './paginas/alcaldias.pagina';
import { ColoniasPagina } from './paginas/colonias.pagina';
import { ClustersPagina } from './paginas/clusters.pagina';
import { TransportePagina } from './paginas/transporte.pagina';
import { PoblacionPagina } from './paginas/poblacion.pagina';
import { FuentesPagina } from './paginas/fuentes.pagina';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'resumen' },
  { path: 'resumen', component: ResumenPagina, title: 'Resumen y escenarios' },
  { path: 'locales', component: LocalesPagina, title: 'Locales (Tecnocasa)' },
  { path: 'alcaldias', component: AlcaldiasPagina, title: 'Alcaldías' },
  { path: 'colonias', component: ColoniasPagina, title: 'Colonias y códigos postales' },
  { path: 'clusters', component: ClustersPagina, title: 'Clusters y PCA' },
  { path: 'transporte', component: TransportePagina, title: 'Transporte público' },
  { path: 'poblacion', component: PoblacionPagina, title: 'Evolución poblacional' },
  { path: 'fuentes', component: FuentesPagina, title: 'Fuentes y metodología' },
  { path: '**', redirectTo: 'resumen' },
];
