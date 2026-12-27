import numpy as np
import pandas as pd
import pytest

from analisis import (
    analizar_ventanas,
    cagr_natural,
    cagr_shiller,
    emparejar,
    pegados,
    pegados_por_azar,
    quitar_dias,
    reducciones,
    resumen_trampa,
    tramo,
    ventanas,
    veredicto,
)

R_JUGUETE = np.array([0.10, -0.05, 0.20, 0.00])
W_JUGUETE = 1.10 * 0.95 * 1.20 * 1.00


# --- quitar_dias -----------------------------------------------------------

def test_juguete_quitar_mejor():
    w_sin = quitar_dias(R_JUGUETE, 1, "mejores")
    assert w_sin == pytest.approx(W_JUGUETE / 1.2)
    assert w_sin == pytest.approx(np.prod(1 + np.array([0.10, -0.05, 0.0, 0.00])))


def test_juguete_quitar_peor():
    assert quitar_dias(R_JUGUETE, 1, "peores") == pytest.approx(W_JUGUETE / 0.95)


def test_juguete_quitar_ambos():
    assert quitar_dias(R_JUGUETE, 1, "ambos") == pytest.approx(W_JUGUETE / (1.2 * 0.95))


def _recalculo_explicito(r, n, cuales):
    """Otro camino: ordenar con argsort, poner esos días a 0 y volver a multiplicar."""
    orden = np.argsort(r)
    quitar = {"mejores": orden[-n:], "peores": orden[:n], "ambos": np.concatenate([orden[-n:], orden[:n]])}
    r2 = r.copy()
    r2[quitar[cuales]] = 0.0
    return np.prod(1 + r2)


@pytest.mark.parametrize("n", [1, 5, 10])
@pytest.mark.parametrize("cuales", ["mejores", "peores", "ambos"])
def test_quitar_dias_igual_que_recalculo(n, cuales):
    r = np.random.default_rng(42).normal(0.0004, 0.012, 2_000)
    assert quitar_dias(r, n, cuales) == pytest.approx(_recalculo_explicito(r, n, cuales), rel=1e-12)


def test_quitar_cero_dias_no_cambia_nada():
    assert quitar_dias(R_JUGUETE, 0) == pytest.approx(W_JUGUETE)


def test_modo_desconocido_es_error():
    with pytest.raises(ValueError):
        quitar_dias(R_JUGUETE, 1, "medios")


# --- cagr_natural y reducciones ---------------------------------------------

def test_cagr_natural():
    dias = 365.25 * 10
    assert cagr_natural(2.0, dias) == pytest.approx(2 ** 0.1 - 1)
    assert cagr_natural(1.0, dias) == 0.0


def test_reducciones_caso_normal():
    dias = 365.25 * 20
    res = reducciones(4.0, 2.0, dias)
    assert res["R_cagr"] == pytest.approx(1 - (2 ** 0.05 - 1) / (4 ** 0.05 - 1))
    assert res["R_riqueza"] == pytest.approx(0.5)
    assert res["R_ganancia"] == pytest.approx(1 - 1 / 3)


@pytest.mark.parametrize("w_todo", [0.8, 1.0])
def test_reducciones_nan_si_cagr_todo_no_positivo(w_todo):
    # CAGR_todo <= 0 equivale a W_todo <= 1: R_cagr y R_ganancia son NaN a la vez
    res = reducciones(w_todo, 0.6, 365.25 * 20)
    assert np.isnan(res["R_cagr"])
    assert np.isnan(res["R_ganancia"])
    assert res["R_riqueza"] == pytest.approx(1 - 0.6 / w_todo)


# --- pegados --------------------------------------------------------------

def _r_pegados():
    r = np.zeros(30)
    r[5], r[20] = 0.05, 0.04      # mejores
    r[8], r[27] = -0.05, -0.04    # peores: 8 está a 3 sesiones del 5; 27 está a 7 del 20
    return r


def test_pegados_a_3_cuenta_y_a_7_no():
    assert pegados(_r_pegados(), n=2, k=5) == 1


def test_pegados_con_k_7_cuentan_los_dos():
    assert pegados(_r_pegados(), n=2, k=7) == 2


# --- ventanas -------------------------------------------------------------

def _diaria(inicio, fin):
    fechas = pd.bdate_range(inicio, fin, name="date")
    return pd.Series(np.arange(len(fechas), dtype=float) + 100, index=fechas)


def test_ventanas_quita_primer_mes_incompleto_y_acaban_dentro():
    precios = _diaria("2000-01-05", "2003-06-17")
    v = ventanas(precios, 1)
    assert v[0] == (pd.Timestamp("2000-02-01"), pd.Timestamp("2001-02-01"))
    # 1 jun 2003 es domingo y 1 jun 2002, sábado
    assert v[-1] == (pd.Timestamp("2002-06-03"), pd.Timestamp("2003-06-02"))
    assert all(fin <= precios.index[-1] for _, fin in v)
    assert len(v) == 29  # inicios de feb-2000 a jun-2002


def test_ventanas_conserva_primer_mes_completo():
    # 1 ene 2000 es sábado: el primer día hábil es el lunes 3
    v = ventanas(_diaria("2000-01-03", "2001-12-31"), 1)
    assert v[0][0] == pd.Timestamp("2000-01-03")


def test_ventanas_fin_es_el_mismo_mes_anos_despues():
    for inicio, fin in ventanas(_diaria("2000-01-03", "2004-12-31"), 2):
        assert (fin.year, fin.month) == (inicio.year + 2, inicio.month)
        assert fin.day <= 3


# --- analizar_ventanas ------------------------------------------------------

def test_analizar_ventanas_cuadra_con_las_piezas():
    fechas = pd.bdate_range("2000-01-03", "2002-03-29")
    # deriva alta a propósito: con 0,0005 y esta semilla la serie cae un 42 % y todas las R son NaN
    r = np.random.default_rng(7).normal(0.002, 0.01, len(fechas))
    r[0] = 0.0
    precios = pd.Series(100 * np.cumprod(1 + r), index=fechas)
    df = analizar_ventanas(precios, 1, 5)
    assert df.loc[df["W_todo"] <= 1, "R_cagr"].isna().all()
    fila = df[df["W_todo"] > 1].iloc[0]
    tramo = precios.loc[fila["inicio"] : fila["fin"]].to_numpy()
    r_v = tramo[1:] / tramo[:-1] - 1
    dias = (fila["fin"] - fila["inicio"]).days
    esperado = reducciones(tramo[-1] / tramo[0], quitar_dias(r_v, 5), dias)
    assert fila["W_todo"] == pytest.approx(tramo[-1] / tramo[0])
    assert fila["R_cagr"] == pytest.approx(esperado["R_cagr"])
    assert fila["R_riqueza"] == pytest.approx(esperado["R_riqueza"])
    assert fila["pegados"] == pegados(r_v, 5)
    assert len(df) == len(ventanas(precios, 1))


# --- veredicto (bordes) -----------------------------------------------------

@pytest.mark.parametrize(
    "sp, gs, esperado",
    [
        (0.45, 0.45, "Cierto"),
        (0.30, 0.30, "Depende"),
        (0.299, 0.30, "Depende"),
        (0.299, 0.299, "Mito"),
        (0.50, 0.20, "Depende"),
    ],
)
def test_veredicto_bordes(sp, gs, esperado):
    assert veredicto(sp, gs) == esperado


def test_veredicto_nan_es_error():
    with pytest.raises(ValueError):
        veredicto(np.nan, 0.5)
    with pytest.raises(ValueError):
        veredicto(0.5, np.nan)


# --- sensibilidad, trampa y diagnósticos --------------------------------------

@pytest.mark.parametrize(
    "mediana, esperado", [(0.45, ">=45"), (0.449, "30-45"), (0.30, "30-45"), (0.299, "<30"), (-0.1, "<30")]
)
def test_tramo_bordes(mediana, esperado):
    assert tramo(mediana) == esperado


def test_emparejar_fechas_y_mismo_criterio_que_pegados():
    r = _r_pegados()
    fechas = pd.bdate_range("2020-01-01", periods=len(r) + 1)
    precios = pd.Series(100 * np.concatenate([[1.0], np.cumprod(1 + r)]), index=fechas)
    pares = emparejar(precios, 2)
    # r[i] es la rentabilidad de la sesión fechas[i + 1]
    assert list(pares["mejor"]) == [fechas[6], fechas[21]]
    assert list(pares["peor"]) == [fechas[9], fechas[28]]
    assert list(pares["sesiones"]) == [3, 7]
    assert pares["pegado"].sum() == pegados(r, 2) == 1


def test_cagr_shiller():
    meses = pd.date_range("2000-01-01", periods=37, freq="MS")
    serie = pd.Series(1.10 ** (np.arange(37) / 12), index=meses)
    res = cagr_shiller(serie, "2000-01", "2001-01", 2)
    assert len(res) == 13
    assert res.to_numpy() == pytest.approx(0.10)


def test_pegados_por_azar_coincide_con_simulacion():
    # se baraja el orden de los días: los mejores y los peores caen al azar
    rng = np.random.default_rng(1)
    r = rng.normal(0, 0.01, 1_000)
    simulado = np.mean([pegados(rng.permutation(r), 10) for _ in range(4_000)])
    assert pegados_por_azar(1_000, 10) == pytest.approx(simulado, rel=0.06)


def test_resumen_trampa():
    # la segunda ventana pierde dinero: cuenta para los pegados, no para los CAGR
    precios = pd.Series(1.0, index=pd.bdate_range("2000-01-03", periods=1_001))
    df = pd.DataFrame({
        "inicio": precios.index[[0, 0, 0]],
        "fin": precios.index[[1_000, 1_000, 1_000]],
        "W_todo": [2.0, 0.9, 3.0],
        "CAGR_todo": [0.06, -0.01, 0.08],
        "CAGR_sin": [0.02, -0.05, 0.04],
        "CAGR_ambos": [0.07, 0.00, 0.09],
        "pegados": [6, 4, 5],
    })
    res = resumen_trampa("X", precios, df)
    assert (res["ventanas"], res["validas"], res["pegados_mediana"]) == (3, 2, 5)
    assert res["pegados_azar"] == pytest.approx(pegados_por_azar(1_000, 10))
    assert res["pct_ventanas_5_o_mas"] == pytest.approx(200 / 3)
    assert res["med_cagr_todo"] == pytest.approx(0.07)
    assert res["med_cagr_sin_mejores"] == pytest.approx(0.03)
    assert res["med_cagr_sin_ambos"] == pytest.approx(0.08)
