"""Tests de robustez.py (análisis exploratorios) con datos inventados y resultados calculados a mano."""
import numpy as np
import pandas as pd
import pytest

from analisis import analizar_ventanas, resumen, senal_caida, simular, ventanas
from robustez import (
    caso,
    elegir_con_pasado,
    espera_con_tope,
    explicar_por_prima,
    indices_bootstrap,
    matriz_ventanas,
    percentil,
    placebo,
    posiciones_tope,
    prima_por_ventana,
    resumen_bootstrap,
    resumen_rapido,
    senal_maximo_movil,
    senal_otra_serie,
    siguiente_senal,
    simular_matriz,
    superficie,
    tabla_paradoja,
    bootstrap,
)
from test_comprar_caidas import APORTES_8, FECHAS_8, FIN_8, P_8, _caso_contraste


def _arrays_8():
    T = FECHAS_8.get_indexer(APORTES_8)[None, :]
    F = np.array([FECHAS_8.get_loc(FIN_8)])
    nxt = siguiente_senal(senal_caida(P_8, 0.10).to_numpy())
    return P_8.to_numpy(), T, F, nxt


# --- Núcleo ----------------------------------------------------------------------------

def test_siguiente_senal_a_mano():
    assert siguiente_senal(np.array([False, True, False, False, True, False])).tolist() == [1, 1, 4, 4, 4, 6]
    assert siguiente_senal(np.zeros(3, dtype=bool)).tolist() == [3, 3, 3]


def test_simular_matriz_ejemplo_a_mano():
    p, T, F, nxt = _arrays_8()
    r = simular_matriz(p, None, nxt, T, F)
    assert r["w_dca"][0] == pytest.approx(150 / 100 + 150 / 130 + 150 / 110)
    assert r["w_caidas"][0] == pytest.approx(3 * 150 / 110)


def test_retraso_a_mano():
    p, T, F, nxt = _arrays_8()
    # Señal en la 5.ª sesión: con 1 de retraso se compra en la 6.ª (125); con 5, en la 10.ª, que
    # no existe antes de fin: todo sigue en efectivo (al 0 %).
    assert simular_matriz(p, None, nxt, T, F, retraso=1)["w_caidas"][0] == pytest.approx(3 * 150 / 125)
    r5 = simular_matriz(p, None, nxt, T, F, retraso=5)
    assert r5["w_caidas"][0] == pytest.approx(3.0)
    assert r5["pct_sin_invertir"][0] == 1


def test_tope_a_mano():
    p, T, F, nxt = _arrays_8()
    # Tope en la 2.ª sesión para la 1.ª aportación (antes que la señal): compra a 120.
    tope = np.array([[1, 8, 8]])
    assert simular_matriz(p, None, nxt, T, F, tope=tope)["w_caidas"][0] == pytest.approx(
        150 / 120 + 2 * 150 / 110)


@pytest.mark.parametrize("anos", [1, 2])
@pytest.mark.parametrize("semilla, umbral", [(1, 0.05), (2, 0.10), (3, 0.20)])
def test_simular_matriz_igual_que_simular_en_todas_las_ventanas(anos, semilla, umbral):
    p, g, senal, _, _ = _caso_contraste(semilla, umbral)
    T, F, inicios = matriz_ventanas(p, anos)
    r = simular_matriz(p.to_numpy(), g.to_numpy(), siguiente_senal(senal.to_numpy()), T, F)
    v = ventanas(p, anos)
    assert len(v) == len(F) > 0
    for i, (fechas, fin) in enumerate(v):
        esperado = simular(p, g, senal, fechas, fin)
        for k in ("w_dca", "w_caidas", "exceso", "pct_sin_invertir"):
            assert r[k][i] == pytest.approx(esperado[k], rel=1e-12, abs=1e-14)
        assert inicios[i] == fechas[0]


def test_resumen_rapido_igual_que_resumen():
    p, g, _, _, _ = _caso_contraste(3, 0.10)
    df = analizar_ventanas(p, g, 0.10, 1)
    rr, r = resumen_rapido(df["exceso"].to_numpy()), resumen(df)
    for k in ("n_ventanas", "n_empates", "pct_gana", "mediana", "p5", "p95"):
        assert rr[k] == pytest.approx(r[k], rel=1e-12)


def test_resumen_rapido_empates_y_media():
    r = resumen_rapido(np.array([0.0, 0.1, -0.2, 0.3, 0.0]))
    assert (r["n_ventanas"], r["n_empates"]) == (5, 2)
    assert r["pct_gana"] == pytest.approx(2 / 3) and r["media"] == pytest.approx(0.2 / 3)
    assert np.isnan(resumen_rapido(np.zeros(3))["mediana"])


def test_caso_igual_que_analizar_ventanas():
    p, g, _, _, _ = _caso_contraste(2, 0.10)
    r, esperado = caso(p, g, 0.10, 1), resumen(analizar_ventanas(p, g, 0.10, 1))
    assert r["pct_gana"] == pytest.approx(esperado["pct_gana"]) and r["mediana"] == pytest.approx(esperado["mediana"])


# --- A. Placebo --------------------------------------------------------------------------

def test_placebo_conserva_dias_en_caida_y_k_en_rango():
    p, g, senal, _, _ = _caso_contraste(1, 0.10)
    real, reps = placebo(p, g, 5, np.random.default_rng(0), anos=1)
    assert real["mediana"] == pytest.approx(resumen(analizar_ventanas(p, g, 0.10, 1))["mediana"])
    assert len(reps) == 5 and reps["k"].between(252, len(p) - 252).all()
    for k in reps["k"]:
        assert np.roll(senal.to_numpy(), k).sum() == senal.sum()


def test_percentil_a_mano():
    assert percentil(2.0, np.array([1.0, 2.0, 3.0, 4.0])) == 0.5
    assert percentil(0.0, np.array([1.0, np.nan])) == 0.0


# --- B. Bootstrap --------------------------------------------------------------------------

def test_indices_bootstrap_bloques_enormes_son_contiguos():
    i = indices_bootstrap(100, 250, 1e12, np.random.default_rng(1))
    assert len(i) == 250 and ((np.diff(i) % 100) == 1).all()


def test_indices_bootstrap_bloque_uno_y_media_de_los_bloques():
    rng = np.random.default_rng(2)
    i = indices_bootstrap(50, 1000, 1, rng)
    assert i.min() >= 0 and i.max() < 50
    i = indices_bootstrap(10**6, 200_000, 20, rng)
    saltos = (np.diff(i) % 10**6) != 1
    assert 1 / saltos.mean() == pytest.approx(20, rel=0.05)  # longitud media de los bloques


def test_bootstrap_con_rentabilidades_constantes_da_siempre_lo_mismo():
    # Bolsa sube lo mismo cada día y el efectivo no rinde: toda historia remuestreada es la original.
    idx = pd.bdate_range("2000-01-03", periods=800)
    p = pd.Series(1.0005 ** np.arange(800), index=idx)
    g = pd.Series(1.0, index=idx)
    df = bootstrap(p, g, 4, 50, np.random.default_rng(3), anos=1)
    esperado = caso(p, g, 0.10, 1)
    assert df["mediana"].tolist() == pytest.approx([esperado["mediana"]] * 4, rel=1e-9)
    assert (df["pct_gana"] == 0).all()
    res = resumen_bootstrap(df)
    assert res["pct_mito"] == 1 and res["pct_cierto"] == 0


# --- D. Superficie ---------------------------------------------------------------------------

def test_superficie_filas_y_coincide_con_caso():
    p, g, _, _, _ = _caso_contraste(2, 0.10)
    s = superficie(p, g, [0.05, 0.10], [1, 2])
    assert len(s) == 2 * 2 * 2
    fila = s[(s.umbral == 0.10) & (s.anos == 1) & (s.efectivo == "remunerado")].iloc[0]
    assert fila["mediana"] == pytest.approx(caso(p, g, 0.10, 1)["mediana"])
    fila0 = s[(s.umbral == 0.05) & (s.anos == 2) & (s.efectivo == "0%")].iloc[0]
    assert fila0["mediana"] == pytest.approx(caso(p, None, 0.05, 2)["mediana"])


# --- E. Elegir con el pasado -----------------------------------------------------------------

def test_elegir_con_pasado_elige_la_mayor_mediana_de_antes():
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("1966-01-03", "1990-12-31")
    p = pd.Series(100 * np.cumprod(1 + rng.normal(0.0004, 0.012, len(idx))), index=idx)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 3e-4, len(idx))), index=idx)
    umbrales = [0.03, 0.06, 0.10, 0.15]
    t = elegir_con_pasado(p, g, umbrales, pd.Timestamp("1976-01-01"), anos=5)
    T, F, inicios = matriz_ventanas(p, 5)
    antes = p.index[F] < pd.Timestamp("1976-01-01")
    medianas = {}
    for u in umbrales:
        ex = simular_matriz(p.to_numpy(), g.to_numpy(), siguiente_senal(senal_caida(p, u).to_numpy()), T, F)["exceso"]
        medianas[u] = np.median(ex[antes][ex[antes] != 0])
    elegido = max(medianas, key=medianas.get)
    assert t.loc[t.regla == "elegido con el pasado", "umbral"].unique().tolist() == [elegido]
    assert set(t.tramo) == {"acaban antes de 1976", "empiezan desde 1976"}


# --- F. Espera con tope ----------------------------------------------------------------------

def test_posiciones_tope_a_mano():
    idx = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-02", "2020-04-30"])
    p = pd.Series(1.0, index=idx)
    # 31 ene + 1 mes = 29 feb (no hay sesión): la primera >= es el 2 de marzo (posición 2).
    # 28 feb + 1 mes = 28 mar: la primera >= es el 30 de abril (posición 3).
    assert posiciones_tope(p, np.array([[0, 1]]), 1).tolist() == [[2, 3]]
    assert posiciones_tope(p, np.array([[3]]), 1).tolist() == [[4]]  # no hay: len(idx)


def test_tope_cero_es_dca_y_tope_enorme_es_la_regla():
    p, g, _, _, _ = _caso_contraste(3, 0.20)
    t = espera_con_tope(p, g, [0, 1200], por_tramos=False, anos=1)
    assert t.loc[t.tope_meses == 0, "n_empates"].iloc[0] == t.loc[t.tope_meses == 0, "n_ventanas"].iloc[0]
    sin_tope = t[t.tope_meses == "sin tope"].iloc[0]
    enorme = t[t.tope_meses == 1200].iloc[0]
    assert enorme["mediana"] == sin_tope["mediana"] == pytest.approx(caso(p, g, 0.10, 1)["mediana"])


# --- G. Otras señales ------------------------------------------------------------------------

def test_senal_maximo_movil_olvida_el_maximo_viejo():
    p = pd.Series([200.0] + [150.0] * 300, index=pd.bdate_range("2000-01-03", periods=301))
    s = senal_maximo_movil(p, 0.10, 252)
    # El 200 de la sesión 0 está en la ventana de la víspera hasta la sesión 252.
    assert not s.iloc[:2].any() and s.iloc[2:253].all() and not s.iloc[253:].any()
    assert senal_caida(p, 0.10).iloc[2:].all()


def test_senal_otra_serie_usa_el_cierre_anterior_y_el_viernes_para_el_sabado():
    otra = pd.Series([100.0, 120.0, 105.0, 110.0, 107.0],
                     index=pd.to_datetime(["1950-01-02", "1950-01-03", "1950-01-04", "1950-01-05", "1950-01-06"]))
    calendario = pd.to_datetime(["1950-01-02", "1950-01-03", "1950-01-04", "1950-01-05", "1950-01-06",
                                 "1950-01-07", "1950-01-09"])
    s = senal_otra_serie(calendario, otra, 0.10)
    # lun: sin cierre anterior; mar: lunes (0 %); mié: martes (0 %); jue: miércoles (−12,5 %);
    # vie: jueves (−8,3 %); sáb: viernes (−10,8 %); lun 9: viernes otra vez.
    assert s.tolist() == [False, False, False, True, False, True, True]


# --- H. Prima --------------------------------------------------------------------------------

def test_prima_con_crecimiento_constante_a_mano():
    idx = pd.bdate_range("2000-01-03", "2003-12-31")
    dias = (idx - idx[0]).days.to_numpy()
    p = pd.Series(np.exp(0.0003 * dias), index=idx)
    g = pd.Series(np.exp(0.0001 * dias), index=idx)
    t = prima_por_ventana(p, g, anos=1)
    assert len(t) > 0
    assert t["prima"].to_numpy() == pytest.approx(np.exp(0.0002 * 365.25) - 1, rel=1e-9)


def test_explicar_por_prima_a_mano():
    prima = pd.Series(np.arange(11, dtype=float))
    exceso = pd.Series([0.0] + [(-1) ** i * i / 100 for i in range(1, 11)])  # el 0 es un empate
    rho, q = explicar_por_prima(prima, exceso)
    assert len(q) == 5 and q["n"].tolist() == [2, 2, 2, 2, 2]
    # Q1 = primas 1 y 2: excesos −0,01 y +0,02.
    assert q.loc[0, "pct_gana"] == 0.5 and q.loc[0, "mediana"] == pytest.approx(0.005)
    exceso_creciente = pd.Series([0.0] + [i / 100 for i in range(1, 11)])
    assert explicar_por_prima(prima, exceso_creciente)[0] == pytest.approx(1.0)


# --- I. Paradoja -------------------------------------------------------------------------------

def test_tabla_paradoja_a_mano():
    idx = pd.to_datetime(["1955-01-03", "1955-01-04", "1956-01-03", "1965-01-04", "1965-01-05",
                          "1966-01-03", "1975-01-02", "1975-01-03"])
    r = pd.Series([0.30, 0.10, 0.20, 0.05, 0.15, np.nan, 0.40, 0.00], index=idx)
    senal = pd.Series([True, False, False, True, False, True, True, True], index=idx)
    t, res = tabla_paradoja(r, senal)
    # 1950s: con [0,30], sin [0,10; 0,20]. 1960s: con [0,05] (la de NaN no cuenta), sin [0,15].
    # 1970s: solo con señal -> no comparable.
    assert res["decadas_comparables"] == 2
    assert res["gana_mediana_con_senal"] == 1  # gana en los 50 (0,30 > 0,15), pierde en los 60
    assert t.loc["1950s", "mediana_sin"] == pytest.approx(0.15)
    assert res["igual_peso_media_con"] == pytest.approx((0.30 + 0.05) / 2)
    assert res["igual_peso_media_sin"] == pytest.approx((0.15 + 0.15) / 2)
    assert res["total_media_con"] == pytest.approx((0.30 + 0.05 + 0.40 + 0.00) / 4)
    assert t["sesiones_con_senal"].tolist() == [1, 1, 2]
    assert t["pct_de_las_sesiones_con_senal"].sum() == pytest.approx(1)


def test_asimetria_a_mano():
    from robustez import asimetria
    inicios = pd.to_datetime(["1980-01-01", "1984-01-01", "1990-01-01", "1998-01-01", "2000-01-01"])
    exceso = np.array([0.02, -0.30, -0.15, -0.05, 0.0])
    a = asimetria(inicios, exceso)
    assert (a["n_pierden_mas"], a["ano_min"], a["ano_max"]) == (2, 1984, 1990)
    # Sin 1983–1997 quedan 0,02, −0,05 y el empate (fuera del resumen).
    assert a["n_sin_tramo"] == 3 and a["pct_gana_sin_tramo"] == 0.5
    assert a["mediana_sin_tramo"] == pytest.approx(-0.015)
