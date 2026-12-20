import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { DashboardData } from '../modelos/dashboard.modelos';

@Injectable({ providedIn: 'root' })
export class DatosServicio {
  private readonly http = inject(HttpClient);
  private readonly datosInternos = signal<DashboardData | null>(null);
  private readonly errorInterno = signal<string | null>(null);
  private readonly cargandoInterno = signal(true);

  readonly datos = this.datosInternos.asReadonly();
  readonly error = this.errorInterno.asReadonly();
  readonly cargando = this.cargandoInterno.asReadonly();
  readonly listo = computed(() => this.datosInternos() !== null);

  async cargar(): Promise<void> {
    this.cargandoInterno.set(true);
    this.errorInterno.set(null);
    try {
      const payload = await firstValueFrom(
        this.http.get<DashboardData>('/data/dashboard_data.json'),
      );
      this.datosInternos.set(payload);
    } catch {
      this.errorInterno.set(
        'No se pudo leer /data/dashboard_data.json. Ejecuta python run_pipeline.py en la raíz del repositorio y vuelve a iniciar el dashboard.',
      );
    } finally {
      this.cargandoInterno.set(false);
    }
  }
}
