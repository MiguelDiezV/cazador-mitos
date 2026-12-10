import pandas as pd
import pytest

from analisis import ls_vs_dca


def _mensual(valores):
    fechas = pd.date_range("2000-01-31", periods=len(valores), freq="ME")
    return pd.Series(valores, index=fechas, dtype=float)


def test_precio_constante_exceso_cero():
    res = ls_vs_dca(_mensual([100, 100, 100, 100]), n=3)
    assert len(res) == 1
    assert res["exceso"].iloc[0] == pytest.approx(0)


def test_subida_constante_gana_ls():
    res = ls_vs_dca(_mensual([100, 110, 121, 133.1]), n=3)
    esperado = 1.331 / ((1.331 + 1.21 + 1.1) / 3) - 1
    assert res["exceso"].iloc[0] == pytest.approx(esperado)


def test_caida_y_rebote_gana_dca():
    res = ls_vs_dca(_mensual([100, 80, 120, 110]), n=3)
    assert res["exceso"].iloc[0] == pytest.approx(-1 / 37)


def _tipo_constante(fecha, tipo):
    return pd.Series([tipo], index=pd.to_datetime([fecha]), dtype=float)


def test_precio_constante_con_tipo_positivo_gana_dca():
    # Un solo fixing al 3,6 % antes del inicio: interés simple ACT/360 en cada tramo
    precios = pd.Series([100.0] * 4, index=pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"]))
    res = ls_vs_dca(precios, n=3, tipo_efectivo=_tipo_constante("2023-12-29", 3.6))
    g1 = 1 + 0.036 * 31 / 360   # 1 ene -> 1 feb
    g2 = 1 + 0.036 * 60 / 360   # 1 ene -> 1 mar
    esperado = 1 / ((1 + g1 + g2) / 3) - 1   # = 3 / 3,0091 - 1
    assert res["exceso"].iloc[0] == pytest.approx(esperado)
    assert res["exceso"].iloc[0] < 0


def test_tipo_cero_igual_que_sin_efectivo():
    precios = _mensual([100, 80, 120, 110, 95, 130])
    sin = ls_vs_dca(precios, n=3)
    con = ls_vs_dca(precios, n=3, tipo_efectivo=_tipo_constante("1999-01-04", 0.0))
    pd.testing.assert_frame_equal(sin, con)


def test_numero_de_ventanas():
    res = ls_vs_dca(_mensual(range(100, 120)), n=12)
    assert len(res) == 8
    assert list(res.columns) == ["inicio", "w_ls", "w_dca", "exceso"]
