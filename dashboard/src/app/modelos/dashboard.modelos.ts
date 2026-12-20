export interface PesoVariable {
  variable: string;
  etiqueta: string;
  peso: number;
  signo: number;
  sentido: string;
}

export interface Escenario {
  clave: string;
  etiqueta: string;
  pesos: PesoVariable[];
}

export interface VariableIndice {
  variable: string;
  etiqueta: string;
  signo: number;
  sentido: string;
}

export interface Alcaldia {
  cve_alcaldia: string;
  alcaldia: string;
  poblacion_censo_2010: number;
  poblacion_censo_2020: number;
  mujeres_2020: number;
  hombres_2020: number;
  area_km2: number;
  densidad_2020_hab_km2: number;
  cambio_2010_2020: number;
  cambio_pct_2010_2020: number;
  tasa_crec_anual_pct_2010_2020: number;
  unidades_economicas_total: number;
  comercio_mayor_43: number;
  comercio_menor_46: number;
  comercio_total_43_46: number;
  mensajeria_paqueteria_492: number;
  servicios_postales_491110: number;
  unidades_con_sitio_web: number;
  pct_con_sitio_web: number;
  densidad_comercial_km2: number;
  comercio_menor_por_km2: number;
  comercio_menor_por_10k_hab: number;
  paqueterias_por_10k_hab: number;
  paqueterias_por_1000_comercio_menor: number;
  pct_comercio_menor_con_web: number;
  score_balanceado: number;
  rank_balanceado: number;
  score_comercio_digital: number;
  rank_comercio_digital: number;
  score_densidad_poblacion: number;
  rank_densidad_poblacion: number;
  cluster_kmeans: number;
  cluster_jerarquico: number;
  pca_1: number;
  pca_2: number;
  variables_minmax: Record<string, number>;
}

export interface AlcaldiaRankingVivo extends Alcaldia {
  score_vivo: number;
  rank_vivo: number;
}

export interface Colonia {
  cve_alcaldia: string;
  alcaldia: string;
  tipo_asentamiento: string;
  asentamiento: string;
  codigo_postal: string;
  etiqueta: string;
  unidades_total: number;
  comercio_menor_46: number;
  comercio_mayor_43: number;
  mensajeria_paqueteria_492: number;
  pct_con_sitio_web_alcaldia: number;
  densidad_2020_hab_km2: number;
  poblacion_censo_2020: number;
  tasa_crec_anual_pct_2010_2020: number;
  paqueterias_por_1000_comercio_menor: number;
  participacion_comercio_alcaldia: number;
  score_balanceado: number;
  rank_balanceado: number;
  score_comercio_digital: number;
  rank_comercio_digital: number;
  score_densidad_poblacion: number;
  rank_densidad_poblacion: number;
  latitud: number | null;
  longitud: number | null;
  tiene_coordenadas: boolean;
}

export interface PerfilCluster {
  cluster_kmeans: number;
  n_alcaldias: number;
  alcaldias: string[];
  titulo: string;
  descripcion: string;
  rasgos: string[];
  medias: Record<string, number>;
}

export interface AsignacionCluster {
  cve_alcaldia: string;
  alcaldia: string;
  cluster_kmeans: number;
  cluster_jerarquico: number;
  pca_1: number;
  pca_2: number;
}

export interface PuntoMensual {
  fecha: string;
  ANIO: number;
  ID_MES: number;
  sistema: string;
  pasajeros: number;
}

export interface ParticipacionAnual {
  ANIO: number;
  sistema: string;
  meses: number;
  pasajeros_transportados: number;
  participacion_pct: number;
  nota: string;
}

export interface Estacionalidad {
  sistema: string;
  ID_MES: number;
  mes: string;
  indice_estacional_promedio: number;
}

export interface CensoAlcaldia {
  cve_alcaldia: string;
  alcaldia: string;
  poblacion_censo_2010: number;
  poblacion_censo_2020: number;
  area_km2: number;
  densidad_2020_hab_km2: number;
  cambio_2010_2020: number;
  cambio_pct_2010_2020: number;
  tasa_crec_anual_pct_2010_2020: number;
}

export interface ConapoAnio {
  ANIO: number;
  pob_mitad_anio: number;
  NAC: number;
  DEF: number;
  CRE_NAT: number;
  CRE_SOC: number | null;
  CRE_TOT: number | null;
  MIG_NET_EST: number | null;
  MIG_NET_INT: number | null;
}

export interface ConapoCambio {
  periodo: string;
  pob_mitad_anio_inicio: number;
  pob_mitad_anio_fin: number;
  cambio_anual: number;
  dias: number;
  cambio_promedio_diario: number;
  anio_inicio: number;
  anio_fin: number;
}

export interface Fuente {
  id: string;
  tema: string;
  fuente: string;
  portal: string | null;
  url_descarga: string | null;
  fecha_dato: string | null;
  nivel: string | null;
  estado_http: string | null;
  notas: string | null;
  descargado: string | null;
}

export interface DashboardData {
  metadata: {
    generado: string;
    zona_horaria_nota: string;
    titulo: string;
    n_alcaldias: number;
    fuentes_principales: string[];
    extras_integrados: boolean;
    aviso_datos: string;
    min_unidades_colonia: number;
  };
  kpis: {
    n_alcaldias: number;
    establecimientos_denue: number;
    comercio_menor_46: number;
    comercio_mayor_43: number;
    mensajeria_paqueteria_492: number;
    pct_con_sitio_web_cdmx: number;
    poblacion_censo_2010: number;
    poblacion_censo_2020: number;
    area_km2: number;
    densidad_censo_2020_hab_km2: number;
    conapo_poblacion_2026: number | null;
    conapo_poblacion_2030: number | null;
    cambio_diario_ultimo_periodo: number;
    periodo_cambio_diario: string;
    participacion_metro_2024_pct: number | null;
    hogares_con_internet_2025_pct: number | null;
    lider_balanceado: string;
    score_lider_balanceado: number;
    lider_comercio_digital: string;
    lider_densidad_poblacion: string;
  };
  escenarios_alcaldia: Escenario[];
  escenarios_colonia: Escenario[];
  variables_indice_alcaldia: VariableIndice[];
  alcaldias: Alcaldia[];
  colonias: {
    min_unidades: number;
    n_ranking: number;
    nota: string;
    ranking: Colonia[];
    top_100_balanceado: Colonia[];
    n_con_coordenadas: number;
  };
  geo: {
    crs: string;
    n_alcaldias: number;
    n_lineas_metro: number;
    n_lineas_metrobus: number;
    n_estaciones_metro: number;
    n_estaciones_metrobus: number;
    n_competencia: number;
    conteos_competencia: Record<string, number>;
    nota: string;
    fuentes: {
      archivo: string;
      contenido: string;
      fuente: string;
      url_origen: string | null;
      features: number | null;
    }[];
  };
  clustering: {
    k: number;
    silhouette: number;
    silhouette_por_k: { k: number; silhouette: number; inercia: number }[];
    asignacion: AsignacionCluster[];
    pca_cargas: { variable: string; pca_1: number; pca_2: number }[];
    pca_varianza: { componente: string; varianza_explicada: number }[];
    perfiles: PerfilCluster[];
    metodo: string;
  };
  transporte: {
    mensual: PuntoMensual[];
    anual: ParticipacionAnual[];
    participacion_anual: ParticipacionAnual[];
    crecimiento_anual_comparable: {
      anio: number;
      sistema: string;
      meses_comparados: number;
      pasajeros: number;
      crecimiento_ia_pct: number;
      nota: string;
    }[];
    estacionalidad: Estacionalidad[];
    sistemas: string[];
    nota: string;
  };
  poblacion: {
    censo_alcaldias: CensoAlcaldia[];
    conapo_entidad: ConapoAnio[];
    conapo_cambio_2020_2030: ConapoCambio[];
    piramide: Record<string, string | number>[];
    anio_piramide: number;
    nota_conapo: string;
  };
  fuentes: {
    generado_fuentes: string;
    fuentes: Fuente[];
    geograficas: {
      archivo: string;
      contenido: string;
      fuente: string;
      url_origen: string | null;
      features: number | null;
    }[];
  };
  metodologia: {
    indice: string;
    colonias: string;
    limitaciones: string[];
    datos_extra: {
      instruccion: string;
      archivos: { archivo: string; contenido: string; url: string }[];
    };
  };
  extras: {
    metro_disponible: boolean;
    metrobus_disponible: boolean;
    conapo_municipal_disponible: boolean;
    integrados: boolean;
    avisos: string[];
    tablas: Record<string, Record<string, string | number | null>[]>;
  };
}
