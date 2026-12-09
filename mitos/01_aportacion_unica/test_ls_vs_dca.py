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


def test_numero_de_ventanas():
    res = ls_vs_dca(_mensual(range(100, 120)), n=12)
    assert len(res) == 8
    assert list(res.columns) == ["inicio", "w_ls", "w_dca", "exceso"]
