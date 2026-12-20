import {
  AfterViewInit,
  Component,
  ElementRef,
  OnDestroy,
  effect,
  input,
  viewChild,
} from '@angular/core';
import { Chart, ChartConfiguration, registerables } from 'chart.js';

Chart.register(...registerables);

@Component({
  selector: 'app-grafica',
  template: `<div class="lienzo"><canvas #lienzo></canvas></div>`,
  styles: `
    :host {
      display: block;
      width: 100%;
    }
    .lienzo {
      position: relative;
      width: 100%;
      max-width: 100%;
      height: var(--alto-grafica, 380px);
      overflow: hidden;
    }
  `,
})
export class GraficaComponent implements AfterViewInit, OnDestroy {
  readonly config = input.required<ChartConfiguration>();
  private readonly lienzo = viewChild.required<ElementRef<HTMLCanvasElement>>('lienzo');
  private grafica: Chart | null = null;
  private vistaLista = false;

  constructor() {
    effect(() => {
      const config = this.config();
      if (this.vistaLista) {
        this.renderizar(config);
      }
    });
  }

  ngAfterViewInit(): void {
    this.vistaLista = true;
    this.renderizar(this.config());
  }

  ngOnDestroy(): void {
    this.grafica?.destroy();
  }

  private renderizar(config: ChartConfiguration): void {
    this.grafica?.destroy();
    this.grafica = new Chart(this.lienzo().nativeElement, config);
  }
}
