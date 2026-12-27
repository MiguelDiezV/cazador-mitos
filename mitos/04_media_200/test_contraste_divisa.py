"""Tests del contraste de la corrección del EUR/USD (contraste_divisa.py)."""
import pandas as pd
import pytest

from contraste_divisa import firme, fx_antes, fx_desplazado


def _s(valores, fechas):
    return pd.Series(valores, index=pd.DatetimeIndex(fechas), dtype=float)


def test_fx_antes_prefiere_yahoo_y_corrige_con_fred():
    fechas = ["2020-01-01", "2020-01-02", "2020-01-03"]
    yahoo = _s([1.10, 1.50, 1.12], fechas)          # 1,50: tick erróneo
    fred = _s([1.105, 1.11, 1.115], fechas)
    assert fx_antes(yahoo, fred).tolist() == pytest.approx([1.10, 1.11, 1.12])


def test_fx_antes_rellena_con_fred_sin_yahoo():
    fred = _s([1.0, 1.1, 1.2], ["2020-01-01", "2020-01-02", "2020-01-03"])
    yahoo = _s([1.21], ["2020-01-03"])
    assert fx_antes(yahoo, fred).tolist() == pytest.approx([1.0, 1.1, 1.21])


def test_fx_desplazado_usa_la_sesion_siguiente_desde_la_fecha():
    fechas = ["2010-10-28", "2010-10-29", "2010-11-01", "2010-11-02", "2010-11-03"]
    yahoo = _s([1.30, 1.31, 1.32, 1.33, 1.34], fechas)
    fred = _s([1.30, 1.31, 1.32, 1.33, 1.34], fechas)
    fx = fx_desplazado(yahoo, fred, desde=pd.Timestamp("2010-11-01"))
    # Antes del 1 nov: mismo día. Desde el 1 nov: sesión siguiente; el último día, el último Yahoo.
    assert fx.tolist() == pytest.approx([1.30, 1.31, 1.33, 1.34, 1.34])


def test_fx_desplazado_descarta_tick_erroneo_con_fred():
    fechas = ["2011-01-03", "2011-01-04", "2011-01-05"]
    yahoo = _s([1.30, 1.90, 1.32], fechas)
    fred = _s([1.30, 1.31, 1.32], fechas)
    fx = fx_desplazado(yahoo, fred, desde=pd.Timestamp("2011-01-01"))
    assert fx.loc["2011-01-03"] == pytest.approx(1.30)  # Yahoo del 4 (1,90) se aleja: FRED
    assert fx.loc["2011-01-04"] == pytest.approx(1.32)


def test_firme_por_rango_y_por_zona():
    def t(pcts, prot):
        return pd.DataFrame({"ventanas": "feb 2011 - dic 2016", "pct_protege": pcts, "protege": prot})
    assert firme(t([0.65, 0.70, 0.74], [True] * 3))[0]
    assert not firme(t([0.62, 0.73], [True, True]))[0]          # 11 puntos
    assert not firme(t([0.62, 0.58], [True, False]))[0]          # cambia de zona
