import numpy as np
import pandas as pd
import pytest

from analisis import (
    DIAS_MES,
    TOLERANCIA,
    analizar_ventanas,
    compras,
    cortar,
    dif_xirr,
    estadisticas,
    indice_efectivo,
    por_decada,
    primeras_sesiones,
    r12,
    resumen,
    resumen_ventaja,
    senal_caida,
    sensibilidad,
    simular,
    tabla_r12,
    ventaja_compra,
    ventanas,
    veredicto,
    zona,
)

# --- Ejemplo a mano ----------------------------------------------------------
# Sesiones 1..8; aportaciones en la 1.ª, 3.ª y 5.ª; fin = 8.ª; umbral 10 %.
# Señal: 5.ª (víspera 117 = 130 · 0,9, justo el 10 %) y 6.ª (víspera 110 < 117).
FECHAS_8 = pd.bdate_range("2020-01-06", periods=8)
P_8 = pd.Series([100, 120, 130, 117, 110, 125, 140, 150], index=FECHAS_8, dtype=float)
APORTES_8 = FECHAS_8[[0, 2, 4]]
FIN_8 = FECHAS_8[7]


def test_ejemplo_senal():
    s = senal_caida(P_8, 0.10)
    assert s.tolist() == [False, False, False, False, True, True, False, False]


def test_ejemplo_sin_remunerar():
    r = simular(P_8, None, senal_caida(P_8, 0.10), APORTES_8, FIN_8)
    assert r["w_dca"] == pytest.approx(150 / 100 + 150 / 130 + 150 / 110)
    assert r["w_caidas"] == pytest.approx(3 * 150 / 110)
    assert r["exceso"] == pytest.approx(r["w_caidas"] / r["w_dca"] - 1)
    assert r["pct_sin_invertir"] == 0
    # Esperas: del 6 al 10 de enero (4 días), del 8 al 10 (2) y 0.
    assert r["espera_media"] == pytest.approx(2 / DIAS_MES)


def test_ejemplo_efectivo_1pc_por_sesion():
    g = pd.Series(1.01 ** np.arange(8), index=FECHAS_8)
    r = simular(P_8, g, senal_caida(P_8, 0.10), APORTES_8, FIN_8)
    assert r["w_caidas"] == pytest.approx(150 / 110 * (1.01**4 + 1.01**2 + 1))
    assert r["w_dca"] == pytest.approx(150 / 100 + 150 / 130 + 150 / 110)


# --- senal_caida ---------------------------------------------------------------

def test_umbral_exacto_activa():
    p = pd.Series([100.0, 90.0, 95.0], index=pd.bdate_range("2020-01-06", periods=3))
    assert senal_caida(p, 0.10).tolist() == [False, False, True]


def test_justo_por_encima_del_umbral_no_activa():
    p = pd.Series([100.0, 90.01, 95.0], index=pd.bdate_range("2020-01-06", periods=3))
    assert not senal_caida(p, 0.10).any()


def test_maximo_desde_el_inicio_de_la_serie():
    # El máximo (200) es anterior a cualquier ventana: la caída se mide contra él.
    p = pd.Series([200.0, 150.0, 160.0, 170.0], index=pd.bdate_range("2020-01-06", periods=4))
    assert senal_caida(p, 0.10).tolist() == [False, False, True, True]


def _aleatorios(n, semilla, sigma=0.015, mu=0.0003, inicio="2000-01-03"):
    """Precios inventados (paseo aleatorio), no una serie real."""
    rng = np.random.default_rng(semilla)
    idx = pd.bdate_range(inicio, periods=n)
    return pd.Series(100 * np.cumprod(1 + rng.normal(mu, sigma, n)), index=idx), rng


@pytest.mark.parametrize("d", [1, 5, 50, 137, 299])
def test_sin_mirar_al_futuro(d):
    p, rng = _aleatorios(300, 7)
    base = senal_caida(p, 0.10)
    q = p.copy()
    q.iloc[d:] = q.iloc[d:] * rng.uniform(0.3, 3.0, len(q) - d)
    otra = senal_caida(q, 0.10)
    assert otra.iloc[: d + 1].equals(base.iloc[: d + 1])


# --- simular: casos extremos ---------------------------------------------------

@pytest.mark.parametrize("remunerado", [False, True])
def test_siempre_en_caida_empate_exacto(remunerado):
    idx = pd.bdate_range("2020-01-01", periods=120)
    rng = np.random.default_rng(3)
    p = pd.Series(np.r_[100.0, rng.uniform(40, 89, 119)], index=idx)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 1e-3, 120)), index=idx) if remunerado else None
    senal = senal_caida(p, 0.10)
    assert senal.iloc[2:].all()
    r = simular(p, g, senal, idx[2:110:7], idx[119])
    assert r["exceso"] == 0.0
    assert r["w_caidas"] == r["w_dca"]
    assert r["espera_media"] == 0


def test_nunca_cae_todo_en_efectivo():
    idx = pd.bdate_range("2020-01-01", periods=200)
    p = pd.Series(100 * 1.001 ** np.arange(200), index=idx)
    g = pd.Series(1.0002 ** np.arange(200), index=idx)
    t, f = idx[0:180:20], idx[199]
    r = simular(p, g, senal_caida(p, 0.10), t, f)
    assert r["w_caidas"] == pytest.approx(sum(g[f] / g[x] for x in t))
    assert r["pct_sin_invertir"] == 1
    assert r["espera_media"] == pytest.approx(np.mean([(f - x).days for x in t]) / DIAS_MES)


def test_calendario_distinto_da_error():
    g = pd.Series(1.0, index=FECHAS_8[:-1])
    with pytest.raises(ValueError):
        simular(P_8, g, senal_caida(P_8, 0.10), APORTES_8, FIN_8)
    with pytest.raises(ValueError):
        simular(P_8, None, senal_caida(P_8, 0.10), FECHAS_8[[0, 7]], FIN_8)


# --- Contraste independiente: bucle día a día con caja y participaciones ------

def _bucle(p, g, senal, fechas, fin):
    """Referencia independiente: recorre la ventana sesión a sesión con caja y participaciones.

    Trabaja con arrays (posiciones) para poder recorrer las 1268 ventanas reales en segundos;
    la lógica es la misma sesión a sesión.
    """
    idx = p.index
    pv, gv, sv = p.to_numpy(dtype=float), g.to_numpy(dtype=float), senal.to_numpy(dtype=bool)
    aportes = set(idx.get_indexer(pd.DatetimeIndex(fechas)).tolist())
    i0, f = idx.get_loc(fechas[0]), idx.get_loc(fin)
    caja = part = part_dca = 0.0
    pendientes, esperas = [], []
    for d in range(i0, f + 1):
        if d > i0:
            caja *= gv[d] / gv[d - 1]
        if d == f:
            break
        if d in aportes:
            caja += 1.0
            part_dca += 1.0 / pv[d]
            pendientes.append(d)
        if sv[d] and caja > 0:
            part += caja / pv[d]
            caja = 0.0
            esperas += [(idx[d] - idx[x]).days for x in pendientes]
            pendientes = []
    sin_invertir = len(pendientes)
    esperas += [(idx[f] - idx[x]).days for x in pendientes]
    return {
        "w_dca": part_dca * pv[f],
        "w_caidas": part * pv[f] + caja,
        "pct_sin_invertir": sin_invertir / len(fechas),
        "espera_media": np.mean(esperas) / DIAS_MES,
    }


def _caso_contraste(semilla, umbral):
    # Deriva alta para que haya máximos nuevos a menudo: esperas largas y aportaciones que
    # llegan a fin sin invertir, además de las que se invierten.
    p, rng = _aleatorios(1500, semilla, sigma=0.015, mu=0.001)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 3e-4, len(p))), index=p.index)
    primeras = p.index.to_series().groupby(p.index.to_period("M")).first()
    fechas, fin = pd.DatetimeIndex(primeras.iloc[:-1]), primeras.iloc[-1]
    return p, g, senal_caida(p, umbral), fechas, fin


@pytest.mark.parametrize("semilla", [1, 2, 3])
@pytest.mark.parametrize("umbral", [0.05, 0.10, 0.20])
def test_contraste_bucle_dia_a_dia(semilla, umbral):
    p, g, senal, fechas, fin = _caso_contraste(semilla, umbral)
    r = simular(p, g, senal, fechas, fin)
    esperado = _bucle(p, g, senal, fechas, fin)
    for clave, valor in esperado.items():
        assert r[clave] == pytest.approx(valor, rel=1e-12), clave
    assert r["exceso"] == pytest.approx(esperado["w_caidas"] / esperado["w_dca"] - 1, abs=1e-12)


def test_contraste_no_es_trivial():
    """Entre los casos del contraste hay de todo: esperas largas y aportaciones sin invertir."""
    r = simular(*_caso_contraste(3, 0.20))
    assert 0 < r["pct_sin_invertir"] < 1
    assert r["espera_media"] > 6
    r = simular(*_caso_contraste(1, 0.05))
    assert r["pct_sin_invertir"] == 0 and r["espera_media"] < 1


# --- ventanas --------------------------------------------------------------------

def _diaria(inicio, fin):
    idx = pd.bdate_range(inicio, fin)
    return pd.Series(np.linspace(100, 200, len(idx)), index=idx)


def test_ventanas_120_aportaciones():
    v = ventanas(_diaria("2000-01-03", "2011-01-31"), 10)
    assert len(v) == 13  # inicios de enero de 2000 a enero de 2001
    for fechas, fin in v:
        assert len(fechas) == 120
        assert fin.to_period("M") == fechas[0].to_period("M") + 120
        assert fin.to_period("M") == fechas[-1].to_period("M") + 1
    fechas, fin = v[0]
    assert fechas[0] == pd.Timestamp("2000-01-03")
    assert fechas[1] == pd.Timestamp("2000-02-01")
    assert fin == pd.Timestamp("2010-01-01")


def test_ventanas_descarta_primer_mes_incompleto():
    v = ventanas(_diaria("2000-01-05", "2011-01-31"), 10)
    assert len(v) == 12
    assert v[0][0][0] == pd.Timestamp("2000-02-01")


def test_ventanas_salta_meses_que_faltan():
    p = _diaria("2000-01-03", "2002-03-31")
    p = p[p.index.to_period("M") != pd.Period("2001-06")]
    v = ventanas(p, 1)
    inicios = [f[0].to_period("M") for f, _ in v]
    # Hacen falta 13 meses seguidos (12 aportaciones + fin): de 2000-01 a 2001-05 hay 17, así
    # que valen los inicios de 2000-01 a 2000-05; de 2001-07 a 2002-03 solo hay 9.
    assert inicios == list(pd.period_range("2000-01", "2000-05", freq="M"))
    assert all(len(f) == 12 for f, _ in v)


# --- analizar_ventanas ------------------------------------------------------------

def test_analizar_ventanas_coincide_con_simular():
    p, rng = _aleatorios(900, 5, sigma=0.02)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 2e-4, len(p))), index=p.index)
    df = analizar_ventanas(p, g, 0.10, 1)
    v = ventanas(p, 1)
    assert len(df) == len(v)
    senal = senal_caida(p, 0.10)  # sobre la serie completa
    for (fechas, fin), (_, fila) in zip(v, df.iterrows()):
        assert fila["inicio"] == fechas[0] and fila["fin"] == fin
        assert fila["exceso"] == simular(p, g, senal, fechas, fin)["exceso"]


# --- resumen -----------------------------------------------------------------------

def _df(excesos):
    inicios = pd.date_range("2000-01-01", periods=len(excesos), freq="MS")
    return pd.DataFrame({"inicio": inicios, "exceso": excesos})


def test_resumen_con_empates():
    r = resumen(_df([0.0, 0.10, -0.05, 0.20, 0.0]))
    assert r["n_ventanas"] == 5
    assert r["n_empates"] == 2
    assert r["pct_gana"] == pytest.approx(2 / 3)
    assert r["mediana"] == pytest.approx(0.10)  # de [0.10, -0.05, 0.20], sin los ceros
    assert r["mejor"] == pytest.approx(0.20) and r["fecha_mejor"] == pd.Timestamp("2000-04-01")
    assert r["peor"] == pytest.approx(-0.05) and r["fecha_peor"] == pd.Timestamp("2000-03-01")
    assert r["p5"] == pytest.approx(np.percentile([0.10, -0.05, 0.20], 5))
    assert r["p95"] == pytest.approx(np.percentile([0.10, -0.05, 0.20], 95))


def test_resumen_solo_empates_da_error():
    with pytest.raises(ValueError):
        resumen(_df([0.0, 0.0]))


# --- veredicto ----------------------------------------------------------------------

def _r(pct, med):
    return {"pct_gana": pct, "mediana": med}


def test_veredicto_bordes():
    assert veredicto(_r(0.6, 0.01), _r(0.6, 0.01)) == "Cierto"
    assert veredicto(_r(3 / 5, 0.01), _r(6 / 10, 0.01)) == "Cierto"
    assert veredicto(_r(0.4, -0.01), _r(0.4, -0.01)) == "Mito"
    assert veredicto(_r(2 / 5, -0.01), _r(4 / 10, -0.01)) == "Mito"
    assert veredicto(_r(0.6, 0.0), _r(0.7, 0.05)) == "Depende"   # mediana 0 no es > 0
    assert veredicto(_r(0.4, 0.0), _r(0.3, -0.05)) == "Depende"  # mediana 0 no es < 0
    assert veredicto(_r(0.59, 0.05), _r(0.7, 0.05)) == "Depende"
    assert veredicto(_r(0.41, -0.05), _r(0.3, -0.05)) == "Depende"


def test_veredicto_series_contradictorias():
    assert veredicto(_r(0.8, 0.05), _r(0.2, -0.05)) == "Depende"
    assert veredicto(_r(0.2, -0.05), _r(0.8, 0.05)) == "Depende"
    assert veredicto(_r(0.3, 0.02), _r(0.3, -0.02)) == "Depende"  # gana poco pero mediana > 0


# --- Índice de efectivo en euros (ACT/360) y corte de datos ---------------------------

def _tipos(valores: dict) -> pd.Series:
    return pd.Series(list(valores.values()), index=pd.to_datetime(list(valores)), dtype=float)


def test_indice_efectivo_tipo_constante():
    # Lunes 1 a viernes 5 de enero de 2024, todos los días al 3,6 %: 4 noches de 1 día.
    fechas = pd.bdate_range("2024-01-01", "2024-01-05")
    g = indice_efectivo(_tipos({d: 3.6 for d in fechas}), fechas)
    assert g.iloc[0] == 1.0
    assert g.tolist() == pytest.approx([(1 + 0.036 / 360) ** k for k in range(5)], rel=1e-12)
    assert g.index.equals(fechas)


def test_indice_efectivo_fin_de_semana_cuenta_tres_dias():
    # Del viernes 5 al lunes 8: 3 días naturales con el tipo del viernes.
    fechas = pd.DatetimeIndex(["2024-01-04", "2024-01-05", "2024-01-08"])
    g = indice_efectivo(_tipos({"2024-01-04": 3.6, "2024-01-05": 7.2, "2024-01-08": 1.0}), fechas)
    assert g.iloc[1] == pytest.approx(1 + 0.036 / 360, rel=1e-12)
    assert g.iloc[2] / g.iloc[1] == pytest.approx(1 + 0.072 * 3 / 360, rel=1e-12)


def test_indice_efectivo_tipo_negativo_sin_suelo():
    fechas = pd.bdate_range("2020-01-06", "2020-01-13")  # lunes a lunes: 7 días naturales
    g = indice_efectivo(_tipos({d: -0.5 for d in fechas}), fechas)
    assert g.iloc[-1] == pytest.approx((1 - 0.005 / 360) ** 4 * (1 - 0.005 * 3 / 360), rel=1e-12)
    assert (g.diff().dropna() < 0).all()


def test_indice_efectivo_festivo_sin_tipo_usa_el_anterior():
    # El miércoles hay sesión en el calendario de precios pero no tipo: se aplica el del martes.
    # Como el índice se encadena sesión a sesión, el martes capitaliza dos noches compuestas,
    # (1 + r/360)², no 1 + 2r/360 como daría una sola llamada de martes a jueves (dif. ~ r²).
    fechas = pd.bdate_range("2024-01-01", "2024-01-04")
    g = indice_efectivo(_tipos({"2024-01-01": 3.6, "2024-01-02": 7.2, "2024-01-04": 1.0}), fechas)
    assert g.iloc[-1] == pytest.approx((1 + 0.036 / 360) * (1 + 0.072 / 360) ** 2, rel=1e-12)


def test_indice_efectivo_sin_tipos_suficientes_da_error():
    fechas = pd.bdate_range("2024-01-01", "2024-01-10")
    with pytest.raises(ValueError, match="tipos acaban"):
        indice_efectivo(_tipos({"2024-01-01": 3.6, "2024-01-02": 3.6}), fechas)


def test_cortar_hasta_la_fecha_y_error_si_no_llega():
    s = pd.Series(1.0, index=pd.bdate_range("2026-10-26", "2026-11-03"))
    assert cortar(s, "2026-10-30", "x").index[-1] == pd.Timestamp("2026-10-30")
    with pytest.raises(ValueError, match="acaban el 2026-11-03"):
        cortar(s, "2026-12-09", "x")


# --- Diagnósticos: compras y por_decada ------------------------------------------------

def test_compras_ejemplo_a_mano():
    c = compras(P_8, None, senal_caida(P_8, 0.10), APORTES_8, FIN_8)
    assert list(c.index) == [FECHAS_8[4]]
    assert c["importe"].iloc[0] == pytest.approx(3)
    assert c["aportaciones"].iloc[0] == 3
    assert c["espera_media"].iloc[0] == pytest.approx(2 / DIAS_MES)


def test_compras_con_efectivo_remunerado():
    g = pd.Series(1.01 ** np.arange(8), index=FECHAS_8)
    c = compras(P_8, g, senal_caida(P_8, 0.10), APORTES_8, FIN_8)
    assert c["importe"].iloc[0] == pytest.approx(1.01**4 + 1.01**2 + 1)


@pytest.mark.parametrize("semilla, umbral", [(1, 0.05), (3, 0.20), (2, 0.10)])
def test_compras_cuadran_con_simular(semilla, umbral):
    # Lo comprado, valorado en fin, más lo que sigue en efectivo, es W_caídas.
    p, g, senal, fechas, fin = _caso_contraste(semilla, umbral)
    c = compras(p, g, senal, fechas, fin)
    r = simular(p, g, senal, fechas, fin)
    invertido = (c["importe"] * p[fin] / p[c.index]).sum()
    sin_invertir = round(r["pct_sin_invertir"] * len(fechas))
    pendientes = fechas[len(fechas) - sin_invertir:]
    en_caja = sum(g[fin] / g[t] for t in pendientes)
    assert invertido + en_caja == pytest.approx(r["w_caidas"], rel=1e-12)
    assert c["aportaciones"].sum() + sin_invertir == len(fechas)
    assert c["importe"].is_monotonic_decreasing


def test_por_decada():
    df = pd.DataFrame({"inicio": pd.to_datetime(["1968-01-01", "1969-01-01", "1969-02-01", "1971-01-01"]),
                       "exceso": [0.02, -0.01, 0.0, -0.03]})
    t = por_decada(df)
    assert list(t.index) == ["1960s", "1970s"]
    assert t.loc["1960s", "ventanas"] == 3 and t.loc["1960s", "empates"] == 1
    assert t.loc["1960s", "pct_gana"] == pytest.approx(0.5)
    assert t.loc["1960s", "mediana"] == pytest.approx(0.005)
    assert t.loc["1970s", "pct_gana"] == 0 and t.loc["1970s", "mediana"] == pytest.approx(-0.03)


# --- Datos reales (solo si están en la caché local de inversion-lab; sin red) -----------

def _hay_cache():
    from inversion_lab.data import PROCESSED_DIR, RAW_DIR
    return all(f.exists() for f in (RAW_DIR / "french_factors_daily.zip", RAW_DIR / "french_factors_monthly.zip",
                                    RAW_DIR / "eur_overnight.csv", PROCESSED_DIR / "precios_eur.csv"))


@pytest.fixture(scope="module")
def series_reales():
    if not _hay_cache():
        pytest.skip("sin datos en la caché de inversion-lab")
    from analisis import cargar_eeuu, cargar_world
    return {"eeuu": cargar_eeuu(), "world": cargar_world()}


@pytest.mark.parametrize("clave", ["eeuu", "world"])
def test_todas_las_ventanas_reales_coinciden_con_bucle(series_reales, clave):
    """Auditoría: las 1084 + 184 ventanas del caso principal, simular frente al bucle día a día."""
    p, g = series_reales[clave]
    senal = senal_caida(p, 0.10)
    peor = 0.0
    for fechas, fin in ventanas(p, 10):
        esperado = _bucle(p, g, senal, fechas, fin)
        r = simular(p, g, senal, fechas, fin)
        for k, valor in esperado.items():
            dif = abs(r[k] - valor) / abs(valor) if valor else abs(r[k])
            peor = max(peor, dif)
    assert peor < 1e-10, peor


# --- Sensibilidad: zona ------------------------------------------------------------------

def test_zona_bordes():
    assert zona(0.6, 0.001) == "cierto"
    assert zona(0.6, 0.0) == "intermedia"
    assert zona(0.4, -0.001) == "mito"
    assert zona(0.4, 0.0) == "intermedia"
    assert zona(0.5, -0.02) == "intermedia"
    assert zona(0.3, 0.01) == "intermedia"


# --- La otra mitad: r12 -------------------------------------------------------------------

def test_r12_a_mano():
    idx = pd.to_datetime(["2020-01-02", "2020-02-29", "2020-06-01", "2021-01-04", "2021-03-01",
                          "2021-06-01"])
    p = pd.Series([100.0, 105.0, 110.0, 120.0, 126.0, 90.0], index=idx)
    r = r12(p)
    # 2020-01-02 + 12 meses = 2021-01-02 (sábado): primera sesión >= es el 2021-01-04.
    assert r.iloc[0] == pytest.approx(120 / 100 - 1)
    # 2020-02-29 + 12 meses = 2021-02-28: primera sesión >= es el 2021-03-01.
    assert r.iloc[1] == pytest.approx(126 / 105 - 1)
    # 2020-06-01 + 12 meses = 2021-06-01, que existe.
    assert r.iloc[2] == pytest.approx(90 / 110 - 1)
    # Desde 2021 no hay ninguna sesión 12 meses después.
    assert r.iloc[3:].isna().all()


def test_estadisticas_y_tabla_r12():
    r = pd.Series([0.10, -0.20, 0.30, np.nan, 0.05])
    e = estadisticas(r)
    assert e["n"] == 4
    assert e["media"] == pytest.approx(0.0625)
    assert e["mediana"] == pytest.approx(0.075)
    assert e["pct_positivas"] == pytest.approx(0.75)
    assert e["p5"] == pytest.approx(np.percentile([0.10, -0.20, 0.30, 0.05], 5))
    senal = pd.Series([True, True, False, True, False])
    t = tabla_r12(r, senal)
    assert list(t.index) == ["con señal", "sin señal", "todas"]
    assert t.loc["con señal", "n"] == 2 and t.loc["con señal", "media"] == pytest.approx(-0.05)
    assert t.loc["sin señal", "n"] == 2 and t.loc["sin señal", "media"] == pytest.approx(0.175)
    assert t.loc["todas", "n"] == 4


# --- XIRR ----------------------------------------------------------------------------------

def test_dif_xirr_un_flujo_a_un_ano():
    # Una aportación y fin a 365 días: la XIRR es W − 1, así que la diferencia es W_caídas − W_DCA.
    fechas = pd.DatetimeIndex(["2021-01-01"])
    assert dif_xirr(fechas, pd.Timestamp("2022-01-01"), 1.05, 1.10) == pytest.approx(0.05, abs=1e-9)


def test_dif_xirr_iguales_da_cero_y_signo_del_exceso():
    fechas = pd.date_range("2010-01-01", periods=24, freq="MS")
    fin = pd.Timestamp("2012-01-02")
    assert dif_xirr(fechas, fin, 30.0, 30.0) == pytest.approx(0, abs=1e-9)
    assert dif_xirr(fechas, fin, 30.0, 29.0) < 0 < dif_xirr(fechas, fin, 30.0, 31.0)


# --- ¿Se compra más barato? (diagnóstico añadido después de ver el resultado) ----------------

# Sesiones: 1, 2 y 3 de enero; 3 y 4 de febrero; 2 y 3 de marzo de 2020.
# Señal solo el 3 de febrero (víspera 105 <= 0,9 · 120 = 108).
IDX_V = pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03", "2020-02-03", "2020-02-04",
                        "2020-03-02", "2020-03-03"])
P_V = pd.Series([100.0, 120.0, 105.0, 110.0, 130.0, 140.0, 150.0], index=IDX_V)


def test_ventaja_a_mano():
    senal = senal_caida(P_V, 0.10)
    assert senal.tolist() == [False, False, False, True, False, False, False]
    v = ventaja_compra(P_V, None, senal)
    assert v["t"].tolist() == list(pd.to_datetime(["2020-01-01", "2020-02-03", "2020-03-02"]))
    assert v["estado"].tolist() == ["espera", "mismo día", "sin señal"]
    # Enero: aporta a 100 y compra el 3 de febrero a 110, sin interés -> 10 % más caro.
    assert v["ventaja"].iloc[0] == pytest.approx(100 / 110 - 1)
    assert v["espera_meses"].iloc[0] == pytest.approx(33 / DIAS_MES)
    assert v["s"].iloc[0] == pd.Timestamp("2020-02-03")
    assert v["ventaja"].iloc[1] == 0 and v["espera_meses"].iloc[1] == 0
    assert np.isnan(v["ventaja"].iloc[2]) and pd.isna(v["s"].iloc[2])


def test_ventaja_con_interes():
    g = pd.Series(1.01 ** np.arange(7), index=IDX_V)
    v = ventaja_compra(P_V, g, senal_caida(P_V, 0.10))
    # Del 1 de enero (posición 0) al 3 de febrero (posición 3): G_s / G_t = 1,01³.
    assert v["ventaja"].iloc[0] == pytest.approx(1.01**3 / (110 / 100) - 1)


def test_ventaja_positiva_si_compra_mas_barato():
    p = pd.Series([100.0, 120.0, 100.0, 90.0, 95.0],
                  index=pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-06", "2020-02-03"]))
    v = ventaja_compra(p, None, senal_caida(p, 0.10))
    # Señal el 6 de enero (víspera 100 <= 108): la aportación del 1 de enero compra a 90.
    assert v["ventaja"].iloc[0] == pytest.approx(100 / 90 - 1)


def test_resumen_ventaja_y_tramos():
    v = pd.DataFrame({
        "espera_meses": [0.0, 2.0, 3.0, 5.0, 13.0, 30.0, np.nan],
        "ventaja": [0.0, 0.05, 0.02, -0.01, -0.10, -0.30, np.nan],
        "estado": ["mismo día", "espera", "espera", "espera", "espera", "espera", "sin señal"]})
    res, tramos = resumen_ventaja(v)
    assert (res["meses"], res["mismo_dia"], res["sin_senal"], res["esperan"]) == (7, 1, 1, 5)
    assert res["pct_ventaja_pos"] == pytest.approx(2 / 5)
    assert res["mediana"] == pytest.approx(-0.01)
    assert res["mediana_espera"] == pytest.approx(5.0)
    # (0, 3]: 2 y 3 meses; (3, 12]: 5; (12, 24]: 13; > 24: 30.
    assert tramos["n"].tolist() == [2, 1, 1, 1]
    assert tramos["pct_ventaja_pos"].tolist() == pytest.approx([1.0, 0.0, 0.0, 0.0])
    assert tramos["mediana"].tolist() == pytest.approx([0.035, -0.01, -0.10, -0.30])


def test_primeras_sesiones_descarta_primer_mes_incompleto():
    p = pd.Series(1.0, index=pd.bdate_range("2020-01-06", "2020-03-31"))
    assert list(primeras_sesiones(p)) == list(pd.to_datetime(["2020-02-03", "2020-03-02"]))


# --- Sensibilidad con datos reales: el caso principal sale idéntico al publicado -----------

def test_sensibilidad_reproduce_el_caso_principal_publicado(series_reales):
    from pathlib import Path
    carpeta = Path(__file__).parent / "resultados"
    variantes = [("eeuu", 0.10, 10, "remunerado"), ("world", 0.10, 10, "remunerado")]
    sens = sensibilidad(series_reales, variantes).set_index("serie")
    for clave in ("eeuu", "world"):
        publicado = resumen(pd.read_csv(carpeta / f"principal_{clave}.csv", parse_dates=["inicio", "fin"]))
        fila = sens.loc[clave]
        assert fila["n_ventanas"] == publicado["n_ventanas"]
        assert fila["n_empates"] == publicado["n_empates"]
        assert fila["pct_gana"] == publicado["pct_gana"]
        assert fila["mediana"] == pytest.approx(publicado["mediana"], abs=1e-6)
        assert fila["p5"] == pytest.approx(publicado["p5"], abs=1e-6)


# --- Auditoría (fase 1): umbral exacto y propiedades ---------------------------------------

def test_umbral_compara_con_menor_o_igual():
    # Con la tolerancia, < y <= solo difieren si la víspera vale exactamente el umbral en coma
    # flotante. Este test usa ese valor: la prueba de mutación "< en vez de <=" sobrevivía sin él.
    umbral_exacto = 100.0 * (1 - 0.10) * (1 + TOLERANCIA)
    p = pd.Series([100.0, umbral_exacto, 95.0], index=pd.bdate_range("2020-01-06", periods=3))
    assert senal_caida(p, 0.10).tolist() == [False, False, True]
    p_encima = p.copy()
    p_encima.iloc[1] = np.nextafter(umbral_exacto, np.inf)
    assert senal_caida(p_encima, 0.10).tolist() == [False, False, False]


@pytest.mark.parametrize("semilla", [1, 2, 3])
@pytest.mark.parametrize("c_precio, c_efectivo", [(7.3, 1.0), (1.0, 0.04), (250.0, 3.0)])
def test_escalar_precios_o_efectivo_no_cambia_nada(semilla, c_precio, c_efectivo):
    p, g, senal, fechas, fin = _caso_contraste(semilla, 0.10)
    base = simular(p, g, senal, fechas, fin)
    p2, g2 = p * c_precio, g * c_efectivo
    senal2 = senal_caida(p2, 0.10)
    assert senal2.equals(senal)
    otro = simular(p2, g2, senal2, fechas, fin)
    for k in base:
        assert otro[k] == pytest.approx(base[k], rel=1e-12, abs=1e-13), k


@pytest.mark.parametrize("semilla", [1, 2, 3])
@pytest.mark.parametrize("umbral", [0.05, 0.10, 0.20])
def test_si_bolsa_y_efectivo_rinden_lo_mismo_el_exceso_es_cero(semilla, umbral):
    # Efectivo = mismo índice que la bolsa: esperar o comprar da lo mismo, haya señal o no.
    p, _, _, fechas, fin = _caso_contraste(semilla, umbral)
    r = simular(p, p * 0.5, senal_caida(p, umbral), fechas, fin)
    assert r["exceso"] == pytest.approx(0, abs=1e-12)
    assert r["w_caidas"] == pytest.approx(r["w_dca"], rel=1e-12)


@pytest.mark.parametrize("anos", [1, 2])
def test_invertidas_mas_sin_invertir_suman_12_por_anos(anos):
    p, g, senal, _, _ = _caso_contraste(3, 0.20)
    for fechas, fin in ventanas(p, anos):
        assert len(fechas) == 12 * anos
        r = simular(p, g, senal, fechas, fin)
        invertidas = int(compras(p, g, senal, fechas, fin)["aportaciones"].sum())
        assert invertidas + round(r["pct_sin_invertir"] * 12 * anos) == 12 * anos
