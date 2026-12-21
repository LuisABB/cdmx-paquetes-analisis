export type OperacionLocal = 'venta' | 'renta';

export interface LocalTecnocasa {
  id: string;
  referencia_tecnocasa: string;
  operacion: OperacionLocal;
  tipo_inmueble: string;
  titulo: string;
  precio_mxn: number;
  superficie_m2: number | null;
  precio_m2: number | null;
  alcaldia: string;
  colonia: string;
  codigo_postal: string | null;
  direccion: string;
  latitud: number;
  longitud: number;
  precision_coords: string;
  url: string;
  descripcion_corta: string;
  fecha_consulta: string;
  alcaldia_poligono: string;
  nota_alcaldia: string;
  metro_cercano: string;
  dist_metro_m: number;
  metrobus_cercano: string;
  dist_metrobus_m: number;
  dist_transporte_m: number;
  competencia_500m: number;
  competencia_1km: number;
  ml_1km: number;
  ampm_1km: number;
  rapiboy_1km: number;
  puntopost_1km: number;
  pickit_1km: number;
  alcaldia_prioritaria: boolean;
  rank_alcaldia_balanceado: number | null;
  score_alcaldia_balanceado: number | null;
  colonia_ranking: string | null;
  cp_ranking: string | null;
  rank_colonia_balanceado: number | null;
  score_colonia_balanceado: number | null;
  metodo_ranking_colonia: string | null;
  top50_colonia: boolean;
  comp_zona: number;
  comp_zona_pct: number;
  comp_transporte: number;
  comp_competencia: number;
  comp_precio_m2: number | null;
  pesos_aplicados: string;
  score_local: number;
  rank_local: number;
}

export interface TecnocasaLocalesData {
  fuente: string;
  fecha_consulta: string;
  consultas: Record<string, string>;
  alcance: string;
  totales: {
    total: number;
    venta: number;
    renta: number;
    por_alcaldia: Record<string, { venta?: number; renta?: number }>;
  };
  notas_datos: string[];
  score_local: {
    rango: string;
    componentes: Record<string, string>;
    formula: string;
    percentil: string;
    alcaldias_prioritarias: string[];
  };
  fuentes_cruce: Record<string, string>;
  locales: LocalTecnocasa[];
}

export const ALCALDIAS_HUECO = [
  'Iztapalapa',
  'Iztacalco',
  'Venustiano Carranza',
  'Álvaro Obregón',
] as const;
