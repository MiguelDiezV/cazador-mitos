"""Tests de robustez.py del Mito 04 (exploratorios), con datos inventados."""
import numpy as np
import pandas as pd
import pytest

from analisis import analizar, deseada, posicion, ventanas
from robustez import (
    antes_y_despues,
    bootstrap,
    caso_solo,
    dependencia_crisis,
    deseada_banda,
    desplazar,
    elegir_con_pasado,
    historia,
    placebo,
    por_ventana,
    resumen_bootstrap,
    resumen_corto,
    se_solapa,
    superficie,
)


def _aleatorios(n, semilla, mu=0.0003, sigma=0.012):
    rng = np.random.default_rng(semilla)
    idx = pd.bdate_range("1990-01-01", periods=n)
    p = pd.Series(100 * np.cumprod(1 + rng.normal(mu, sigma, n)), index=idx)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 2e-4, n)), index=idx)
    return p, g


def _df(inicios, excesos, mejoras=None, anos=10):
    """Resultados por ventana inventados, con las columnas que usa analisis.resumen."""
    inicios = pd.to_datetime(inicios)
    n = len(inicios)
    mejoras = np.full(n, 0.05) if mejoras is None else np.asarray(mejoras, float)
    return pd.DataFrame({"inicio": inicios, "fin": inicios + pd.DateOffset(years=anos),
                         "exceso": np.asarray(excesos, float), "mejora": mejoras, "dd_media": 0.2,
                         "dd_mezcla": 0.2 + mejoras, "dd_quedarse": 0.3, "en_bolsa": 0.75, "operaciones": 50})


# --- Resumen ------------------------------------------------------------------------------------

def test_resumen_corto_vacio_y_todo_empates():
    r = resumen_corto(_df([], []))
    assert r["n_ventanas"] == 0 and r["zona"] == "sin datos" and not r["protege"]
    r = resumen_corto(_df(["2000-01-01", "2000-02-01"], [0.0, 0.0]))
    assert r["zona"] == "sin datos" and np.isnan(r["pct_gana"])


def test_resumen_corto_zonas():
    r = resumen_corto(_df(["2000-01-01", "2000-02-01", "2000-03-01"], [-0.1, -0.2, 0.3], [0.1, 0.1, -0.1]))
    assert r["pct_gana"] == pytest.approx(1 / 3) and r["mediana"] == pytest.approx(-0.1)
    assert r["zona"] == "pierde" and r["protege"]


def test_caso_solo():
    gana = {"pct_gana": 0.7, "mediana": 0.01, "pct_protege": 0.1, "mediana_mejora": -0.01}
    pierde = {"pct_gana": 0.3, "mediana": -0.01, "pct_protege": 0.1, "mediana_mejora": -0.01}
    pierde_protege = pierde | {"pct_protege": 0.7, "mediana_mejora": 0.02}
    assert (caso_solo(gana), caso_solo(pierde), caso_solo(pierde_protege)) == ("Cierto", "Mito", "Depende")


# --- A. Placebo ---------------------------------------------------------------------------------

def test_desplazar_conserva_nan_y_sesiones_fuera():
    d = np.array([np.nan, np.nan, 1, 1, 0, 0, 0, 1, 1, 1])
    out = desplazar(d, 2)
    assert np.isnan(out[:2]).all()
    assert list(out[2:]) == [1, 1, 1, 1, 0, 0, 0, 1]
    assert np.nansum(out) == np.nansum(d)
    with pytest.raises(ValueError):
        desplazar(np.array([np.nan, 1, np.nan, 1]), 1)


def test_placebo_real_es_el_caso_principal_y_k_en_rango():
    p, g = _aleatorios(3200, 4)  # unas 12 ventanas de 10 años
    real, reps = placebo(p, g, 4, np.random.default_rng(0), n=50)
    esperado = resumen_corto(analizar(p, g, posicion(p, 50)))
    assert real["mediana"] == pytest.approx(esperado["mediana"])
    assert real["pct_protege"] == pytest.approx(esperado["pct_protege"])
    m = int((~np.isnan(deseada(p, 50))).sum())
    assert len(reps) == 4 and reps["k"].between(252, m - 252).all()


# --- B. Bootstrap ---------------------------------------------------------------------------------

def test_historia_con_indices_identidad_es_la_serie_original():
    p, g = _aleatorios(500, 5)
    p_h, g_h = historia(p, g, np.arange(499))
    assert np.allclose(p_h, p / p.iloc[0], rtol=1e-12) and np.allclose(g_h, g / g.iloc[0], rtol=1e-12)
    assert (p_h.index == p.index).all()


def test_bootstrap_con_rentabilidades_constantes_da_siempre_lo_mismo():
    # Bolsa sube lo mismo cada día: toda historia remuestreada es la original (siempre dentro: empates).
    idx = pd.bdate_range("2000-01-03", "2012-12-31")
    p = pd.Series(1.0003 ** np.arange(len(idx)), index=idx)
    g = pd.Series(1.0001 ** np.arange(len(idx)), index=idx)
    df = bootstrap(p, g, 3, 50, np.random.default_rng(0))
    assert len(df) == 3 and (df["zona"] == "sin datos").all()
    assert (df["n_empates"] == len(ventanas(p))).all()


def test_resumen_bootstrap_a_mano():
    df = pd.DataFrame({"pct_gana": [0.2, 0.3, 0.7], "mediana": [-0.1, -0.05, 0.02], "pct_protege": [0.7, 0.8, 0.5],
                       "mediana_mejora": [0.05, 0.06, -0.01], "zona": ["pierde", "pierde", "gana"],
                       "protege": [True, False, False]})
    r = resumen_bootstrap(df)
    assert r["historias"] == 3 and r["pct_gana_p50"] == pytest.approx(0.3)
    assert r["pct_historias_gana"] == pytest.approx(1 / 3) and r["pct_historias_pierde"] == pytest.approx(2 / 3)
    assert r["pct_historias_protege"] == pytest.approx(1 / 3)
    assert r["pct_historias_pierde_y_protege"] == pytest.approx(1 / 3)


# --- D y E ------------------------------------------------------------------------------------------

def test_superficie_mismas_ventanas_y_puestos():
    p, g = _aleatorios(1300, 6)
    dfs = por_ventana(p, g, (20, 50, 400), anos=2)
    inicios = [tuple(df["inicio"]) for df in dfs.values()]
    assert len(set(inicios)) == 1 and len(inicios[0]) > 0
    assert p.index.get_indexer(pd.DatetimeIndex(inicios[0])).min() >= 400
    t = superficie(dfs, 2)
    assert t.loc[t["mediana"].idxmax(), "puesto_mediana"] == 1
    assert sorted(t["puesto_mediana"]) == [1, 2, 3]


def test_elegir_con_pasado_a_mano():
    pasado = ["1960-01-01", "1960-02-01", "1960-03-01"]  # terminan en 1970, antes de 1976
    futuro = ["1980-01-01", "1980-02-01"]
    dfs = {100: _df(pasado + futuro, [0.05, 0.06, 0.07, -0.3, -0.3]),
           150: _df(pasado + futuro, [0.06, 0.06, 0.06, 0.1, 0.1]),  # misma mediana que 100: gana la corta
           200: _df(pasado + futuro, [-0.1, -0.1, 0.2, 0.5, -0.5])}
    t = elegir_con_pasado(dfs, comparar=200)
    elegida = t[t["papel"] == "elegida con el pasado"]
    assert set(elegida["media"]) == {100}
    assert list(elegida["n_ventanas"]) == [3, 2]
    assert elegida.iloc[1]["mediana"] == pytest.approx(-0.3)
    assert set(t[t["papel"] == "media de 200"]["media"]) == {200}


# --- F. Banda ---------------------------------------------------------------------------------------

def test_banda_cero_es_la_regla_sin_banda():
    p, _ = _aleatorios(2000, 7)
    a, b = deseada_banda(p, 50, 0.0), deseada(p, 50)
    assert np.array_equal(np.isnan(a), np.isnan(b)) and np.array_equal(a[~np.isnan(a)], b[~np.isnan(b)])


def test_banda_a_mano():
    # Media de 3: x2 10; x3 9,833; x4 9,5; x5 9,667; x6 10,167; x7 11,167.
    p = pd.Series([10, 10, 10, 9.5, 9, 10.5, 11, 12], index=pd.bdate_range("2020-01-06", periods=8), dtype=float)
    d = deseada_banda(p, 3, 0.05)
    # x3: 9,5 >= 9,833 · 0,95 = 9,342 -> sigue dentro (sin banda saldría); x4: 9 < 9,025 -> fuera;
    # x5: 10,5 >= 9,667 · 1,05 = 10,15 -> dentro.
    assert np.isnan(d[:2]).all() and list(d[2:]) == [1, 1, 0, 1, 1, 1]
    assert list(deseada(p, 3)[2:]) == [1, 0, 0, 1, 1, 1]


def test_banda_entre_la_media_y_la_banda_sigue_fuera():
    # Tras salir en x4, x5: 9,8 >= media 9,433 pero < 9,433 · 1,05 = 9,905 -> sigue fuera;
    # x6: 10,5 >= 9,767 · 1,05 = 10,255 -> vuelve.
    p = pd.Series([10, 10, 10, 9.5, 9, 9.8, 10.5], index=pd.bdate_range("2020-01-06", periods=7), dtype=float)
    assert list(deseada_banda(p, 3, 0.05)[2:]) == [1, 1, 0, 0, 1]


def test_banda_cierre_igual_a_la_media_sigue_dentro():
    p = pd.Series([10.0] * 4, index=pd.bdate_range("2020-01-06", periods=4))
    assert list(deseada_banda(p, 3, 0.0)[2:]) == [1, 1]


@pytest.mark.parametrize("x", [300, 900])
def test_banda_no_mira_al_futuro(x):
    p, _ = _aleatorios(1500, 8)
    q = p.copy()
    q.iloc[x + 1:] *= np.random.default_rng(1).uniform(0.5, 1.5, len(q) - x - 1)
    a, b = deseada_banda(p, 50, 0.02), deseada_banda(q, 50, 0.02)
    assert np.array_equal(a[:x + 1], b[:x + 1], equal_nan=True)


# --- G y H ------------------------------------------------------------------------------------------

def test_se_solapa_a_mano():
    df = _df(["1918-01-01", "1919-09-01", "1932-07-01", "1932-08-01"], [0.1, 0.1, 0.1, 0.1])
    # Ventanas de 10 años: 1918–1928 no toca 1929-09..1932-07; 1919-09–1929-09 sí (el 1 sep);
    # 1932-07-01 sí; 1932-08-01 no.
    assert list(se_solapa(df, "1929-09-01", "1932-07-31")) == [False, True, True, False]


def test_dependencia_crisis_grupos():
    inicios = pd.date_range("1925-01-01", "1945-12-01", freq="MS")
    df = _df(inicios, np.linspace(-0.5, 0.5, len(inicios)))
    t = dependencia_crisis("EE. UU.", df).set_index("grupo")
    assert t.loc["todas", "n_ventanas"] == len(df)
    assert t.loc["sin las que se solapan con 1929–32", "n_ventanas"] == (~se_solapa(df, "1929-09-01", "1932-07-31")).sum()
    assert "sin las que se solapan con 2008" not in t.index
    decadas = t[t.index.str.startswith("inicio en los")]
    assert list(decadas.index) == ["inicio en los 1920", "inicio en los 1930", "inicio en los 1940"]
    assert decadas["n_ventanas"].sum() == len(df)


def test_antes_y_despues_a_mano():
    df = _df(["1996-12-01", "1997-01-01", "2006-12-01", "2007-01-01"], [0.1, -0.1, 0.2, -0.2])
    t = antes_y_despues("EE. UU.", df).set_index("grupo")
    assert t.loc["terminan antes de 2007", "n_ventanas"] == 1  # 1996-12 -> 2006-12
    assert t.loc["empiezan desde 2007", "n_ventanas"] == 1
    assert t.loc["empiezan desde 2007", "mediana"] == pytest.approx(-0.2)
