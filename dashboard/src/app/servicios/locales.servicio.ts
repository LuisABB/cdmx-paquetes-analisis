import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { TecnocasaLocalesData } from '../modelos/locales.modelos';

@Injectable({ providedIn: 'root' })
export class LocalesServicio {
  private readonly http = inject(HttpClient);
  private readonly datosInternos = signal<TecnocasaLocalesData | null>(null);
  private readonly errorInterno = signal<string | null>(null);
  private readonly cargandoInterno = signal(false);
  private cargaEnCurso: Promise<void> | null = null;

  readonly datos = this.datosInternos.asReadonly();
  readonly error = this.errorInterno.asReadonly();
  readonly cargando = this.cargandoInterno.asReadonly();

  cargar(): Promise<void> {
    if (this.datosInternos()) {
      return Promise.resolve();
    }
    if (this.cargaEnCurso) {
      return this.cargaEnCurso;
    }
    this.cargaEnCurso = this.leer();
    return this.cargaEnCurso;
  }

  private async leer(): Promise<void> {
    this.cargandoInterno.set(true);
    this.errorInterno.set(null);
    try {
      const payload = await firstValueFrom(
        this.http.get<TecnocasaLocalesData>(
          `/data/tecnocasa_locales_cdmx.json?t=${Date.now()}`,
        ),
      );
      this.datosInternos.set(payload);
    } catch {
      this.errorInterno.set(
        'No se pudo leer /data/tecnocasa_locales_cdmx.json. Verifica que el archivo esté en dashboard/public/data/.',
      );
    } finally {
      this.cargandoInterno.set(false);
      this.cargaEnCurso = null;
    }
  }
}
