import { Component, OnInit, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { DatosServicio } from './servicios/datos.servicio';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App implements OnInit {
  readonly datos = inject(DatosServicio);

  readonly enlaces = [
    { ruta: '/resumen', texto: 'Resumen y escenarios' },
    { ruta: '/locales', texto: 'Locales (Tecnocasa)' },
    { ruta: '/alcaldias', texto: 'Alcaldías' },
    { ruta: '/colonias', texto: 'Colonias y CP' },
    { ruta: '/clusters', texto: 'Clusters y PCA' },
    { ruta: '/transporte', texto: 'Transporte público' },
    { ruta: '/poblacion', texto: 'Evolución poblacional' },
    { ruta: '/fuentes', texto: 'Fuentes y metodología' },
  ];

  ngOnInit(): void {
    void this.datos.cargar();
  }
}
