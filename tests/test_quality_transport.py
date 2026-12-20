"""Pruebas de calidad, ETUP y población."""

from src.cleaning import (
    limpiar_conapo_indicadores,
    limpiar_denue_alcaldia,
    limpiar_denue_asentamiento,
    limpiar_etup_mensual,
    limpiar_poblacion_alcaldia,
)
from src.config import FILES
from src.io_utils import leer_csv
from src.population import serie_conapo_entidad
from src.quality import chequeos_estructurales, detectar_outliers_iqr
from src.transport import evolucion_mensual, participacion_anual
from src.cleaning import limpiar_etup_anual
import pandas as pd


def test_chequeos_estructurales_pasan():
    denue = limpiar_denue_alcaldia(
        leer_csv(FILES["denue_alcaldia"], dtype={"cve_alcaldia": str})
    )
    asent_raw = leer_csv(
        FILES["denue_asentamiento"], dtype={"cve_alcaldia": str, "codigo_postal": str}
    )
    asent, _ = limpiar_denue_asentamiento(asent_raw)
    pob = limpiar_poblacion_alcaldia(
        leer_csv(FILES["poblacion_alcaldia"], dtype={"cve_alcaldia": str})
    )
    etup = limpiar_etup_mensual(leer_csv(FILES["etup_mensual"]))
    chequeos = chequeos_estructurales(denue, asent_raw, asent, pob, etup)
    assert bool(chequeos["ok"].all()), chequeos.loc[~chequeos["ok"]].to_dict("records")
    assert len(asent_raw) == 11_992
    assert asent["codigo_postal"].str.len().eq(5).all()


def test_iqr_detecta_extremo():
    s = pd.Series([1, 2, 2, 3, 2, 100])
    marcas = detectar_outliers_iqr(s)
    assert bool(marcas.iloc[-1])
    assert not bool(marcas.iloc[0])


def test_etup_y_conapo():
    etup_m = limpiar_etup_mensual(leer_csv(FILES["etup_mensual"]))
    etup_a = limpiar_etup_anual(leer_csv(FILES["etup_anual"]))
    mensual = evolucion_mensual(etup_m)
    assert "Total CDMX" in set(mensual["sistema"])
    part = participacion_anual(etup_a)
    suma_2024 = part.loc[part["ANIO"] == 2024, "participacion_pct"].sum()
    assert abs(suma_2024 - 100) < 1e-6
    ind = limpiar_conapo_indicadores(leer_csv(FILES["conapo_indicadores"]))
    serie = serie_conapo_entidad(ind)
    assert list(serie["ANIO"]) == list(range(2010, 2031))
    assert "pob_mitad_anio" in serie.columns
    assert serie["pob_mitad_anio"].notna().all()
