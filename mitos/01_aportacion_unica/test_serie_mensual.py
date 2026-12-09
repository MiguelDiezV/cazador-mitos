import numpy as np
import pandas as pd

from analisis import serie_mensual


def _diaria(inicio, fin):
    fechas = pd.bdate_range(inicio, fin, name="date")
    return pd.DataFrame({"world": np.arange(len(fechas), dtype=float) + 100}, index=fechas)


def test_primer_dia_laborable_de_cada_mes():
    # 1 jun 2024 es sábado: el primer día laborable es el lunes 3
    precios = _diaria("2024-06-03", "2024-08-30")
    res = serie_mensual(precios, "world")
    esperadas = pd.to_datetime(["2024-06-03", "2024-07-01", "2024-08-01"])
    assert list(res.index) == list(esperadas)
    assert list(res) == list(precios.loc[esperadas, "world"])


def test_quita_primer_mes_incompleto():
    precios = _diaria("2024-06-05", "2024-08-30")
    res = serie_mensual(precios, "world")
    assert res.index[0] == pd.Timestamp("2024-07-01")
    assert len(res) == 2


def test_quita_ultimo_mes_incompleto():
    precios = _diaria("2024-06-03", "2024-09-10")
    res = serie_mensual(precios, "world")
    assert res.index[-1] == pd.Timestamp("2024-08-01")
