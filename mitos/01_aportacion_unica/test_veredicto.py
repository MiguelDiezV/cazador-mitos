import pandas as pd
import pytest

from analisis import resumen, veredicto


def _res(pct, mediana=0.01):
    return {"pct_gana_ls": pct, "mediana": mediana}


def test_resumen():
    fechas = pd.date_range("2000-01-01", periods=5, freq="MS")
    df = pd.DataFrame({"inicio": fechas, "exceso": [0.03, 0.01, -0.05, 0.02, -0.01]})
    res = resumen(df)
    assert res["n_ventanas"] == 5
    assert res["pct_gana_ls"] == 0.6
    assert res["mediana"] == pytest.approx(0.01)
    assert res["peor_exceso"] == pytest.approx(-0.05)
    assert res["fecha_peor"] == fechas[2]
    assert res["p5"] == pytest.approx(df["exceso"].quantile(0.05))


def test_60_exacto_es_cierto():
    # 3 de 5 ventanas: el 60 % calculado, no escrito a mano
    fechas = pd.date_range("2000-01-01", periods=5, freq="MS")
    res = resumen(pd.DataFrame({"inicio": fechas, "exceso": [0.03, 0.01, -0.05, 0.02, -0.01]}))
    assert veredicto(res, res) == "Cierto"
    assert veredicto(_res(0.6), _res(0.6)) == "Cierto"


def test_40_exacto_es_mito():
    fechas = pd.date_range("2000-01-01", periods=5, freq="MS")
    res = resumen(pd.DataFrame({"inicio": fechas, "exceso": [0.03, 0.01, -0.05, -0.02, -0.01]}))
    assert veredicto(res, _res(0.5)) == "Mito"
    assert veredicto(_res(0.4), _res(0.5)) == "Mito"


def test_59_9_es_depende():
    assert veredicto(_res(0.599), _res(0.7)) == "Depende"


def test_world_cierto_shiller_bajo_60_es_depende():
    assert veredicto(_res(0.7), _res(0.599)) == "Depende"


def test_60_con_mediana_no_positiva_es_depende():
    assert veredicto(_res(0.6, mediana=0.0), _res(0.7)) == "Depende"
    assert veredicto(_res(0.7), _res(0.6, mediana=-0.01)) == "Depende"


def test_world_mito_y_shiller_cierto_se_contradicen():
    assert veredicto(_res(0.3), _res(0.7)) == "Depende"
