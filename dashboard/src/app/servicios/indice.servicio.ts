import { Injectable } from '@angular/core';
import {
  Alcaldia,
  AlcaldiaRankingVivo,
  Escenario,
  VariableIndice,
} from '../modelos/dashboard.modelos';

@Injectable({ providedIn: 'root' })
export class IndiceServicio {
  pesosDeEscenario(
    escenario: Escenario,
    variables: VariableIndice[],
  ): Record<string, number> {
    const pesos: Record<string, number> = {};
    for (const variable of variables) {
      pesos[variable.variable] = 0;
    }
    for (const peso of escenario.pesos) {
      pesos[peso.variable] = peso.peso;
    }
    return pesos;
  }

  recalcular(
    alcaldias: Alcaldia[],
    variables: VariableIndice[],
    pesos: Record<string, number>,
  ): AlcaldiaRankingVivo[] {
    const total = variables.reduce(
      (suma, variable) => suma + Math.max(0, pesos[variable.variable] ?? 0),
      0,
    );
    const factor = total > 0 ? total : 1;
    const conScore = alcaldias.map((alcaldia) => {
      let score = 0;
      for (const variable of variables) {
        const peso = Math.max(0, pesos[variable.variable] ?? 0) / factor;
        let escalada = alcaldia.variables_minmax[variable.variable] ?? 0.5;
        if (variable.signo < 0) {
          escalada = 1 - escalada;
        }
        score += peso * escalada;
      }
      return {
        ...alcaldia,
        score_vivo: Math.round(score * 10000) / 100,
        rank_vivo: 0,
      };
    });
    const ordenadas = [...conScore].sort((a, b) => b.score_vivo - a.score_vivo);
    let rank = 1;
    return ordenadas.map((fila, indice) => {
      if (indice > 0 && fila.score_vivo < ordenadas[indice - 1].score_vivo) {
        rank = indice + 1;
      }
      return { ...fila, rank_vivo: rank };
    });
  }
}
