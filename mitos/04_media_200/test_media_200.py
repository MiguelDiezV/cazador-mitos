"""Tests del Mito 04 con datos inventados y resultados calculados a mano (y una auditoría con los
datos reales, que se salta si no hay caché)."""
import numpy as np
import pandas as pd
import pytest

from analisis import (
    analizar,
    caida_maxima,
    deseada,
    deseada_otra_serie,
    posicion,
    resumen,
    simular,
    simular_impuestos,
    ventanas,
    veredicto,
)

TRAMOS = [[6000, 0.19], [50000, 0.21], [200000, 0.23], [300000, 0.27], [".inf", 0.30]]

# --- Ejemplo a mano: media de 3 sesiones, una salida, una entrada y costes del 1 % -------------
# Sesiones 0..9. D[x] = 1 si P[x] >= media(P[x−2..x]):
#   x2: 10 >= 10 -> 1; x3: 12 >= 10,67 -> 1; x4: 13 >= 11,67 -> 1; x5: 9 < 11,33 -> 0;
#   x6: 8 < 10 -> 0; x7: 11 >= 9,33 -> 1; x8: 13 >= 10,67 -> 1; x9: 14 >= 12,67 -> 1.
# pos[k] = D[k−1]: pos3..9 = 1, 1, 1, 0, 0, 1, 1. Ventana t0 = 3, f = 9.
FECHAS_10 = pd.bdate_range("2020-01-06", periods=10)
P_10 = pd.Series([10, 10, 10, 12, 13, 9, 8, 11, 13, 14], index=FECHAS_10, dtype=float)
G_10 = pd.Series(1.01 ** np.arange(10), index=FECHAS_10)


def test_ejemplo_senal_y_posicion():
    d = deseada(P_10, 3)
    assert np.isnan(d[:2]).all() and d[2:].tolist() == [1, 1, 1, 0, 0, 1, 1, 1]
    pos = posicion(P_10, 3)
    assert np.isnan(pos[:3]).all() and pos[3:].tolist() == [1, 1, 1, 0, 0, 1, 1]


def test_ejemplo_dinero_caminos_y_operaciones_a_mano():
    pos = posicion(P_10, 3)
    r = simular(P_10.to_numpy(), G_10.to_numpy(), pos, 3, 9, coste=0.01)
    # Compra al cierre de t0 (12), gana 13/12, 9/13 y 8/9, vende al cierre de 6 (8) pagando el 1 %,
    # dos sesiones de efectivo al 1 %, compra al cierre de 8 (13) pagando el 1 % y gana 14/13.
    camino = [1, 0.99, 0.99 * 13 / 12, 0.99 * 9 / 12, 0.99 * 8 / 12 * 0.99,
              0.99 ** 2 * 8 / 12 * 1.01, 0.99 ** 3 * 8 / 12 * 1.01 ** 2, 0.99 ** 3 * 8 / 12 * 1.01 ** 2 * 14 / 13]
    assert r["w_media"] == pytest.approx(camino[-1], rel=1e-12)
    assert r["w_quedarse"] == pytest.approx(0.99 * 14 / 12, rel=1e-12)
    assert r["exceso"] == pytest.approx(camino[-1] / (0.99 * 14 / 12) - 1, rel=1e-12)
    assert r["dd_media"] == pytest.approx(1 - min(camino[3:]) / camino[2], rel=1e-12)
    assert r["dd_quedarse"] == pytest.approx(1 - 8 / 13, rel=1e-12)  # de 13 a 8
    assert r["en_bolsa"] == pytest.approx(4 / 6) and r["operaciones"] == 3
    w = 4 / 6
    rm, rc = P_10.to_numpy()[4:10] / P_10.to_numpy()[3:9], np.full(6, 1.01)
    mezcla = np.concatenate([[1], np.cumprod(w * rm + (1 - w) * rc)])
    assert r["w_mezcla"] == pytest.approx(mezcla[-1], rel=1e-12)
    assert r["mejora"] == pytest.approx(caida_maxima(mezcla) - r["dd_media"], rel=1e-12)


def test_empieza_fuera_no_paga_compra_inicial():
    pos = posicion(P_10, 3)
    r = simular(P_10.to_numpy(), np.ones(10), pos, 6, 9, coste=0.01)  # pos6 = 0, pos7 = 0, pos8 = 1
    assert r["w_media"] == pytest.approx(0.99 * 14 / 13, rel=1e-12)
    assert r["operaciones"] == 1


def test_caida_maxima_a_mano():
    assert caida_maxima([1, 2, 1.5, 3, 1.2, 2]) == pytest.approx(0.6)
    assert caida_maxima([1, 1.1, 1.2]) == 0


# --- Sin mirar al futuro ---------------------------------------------------------------------

def _aleatorios(n, semilla, mu=0.0003, sigma=0.012):
    rng = np.random.default_rng(semilla)
    idx = pd.bdate_range("1990-01-01", periods=n)
    p = pd.Series(100 * np.cumprod(1 + rng.normal(mu, sigma, n)), index=idx)
    g = pd.Series(np.cumprod(1 + rng.uniform(0, 2e-4, n)), index=idx)
    return p, g


@pytest.mark.parametrize("revision", ["diaria", "mensual"])
@pytest.mark.parametrize("d", [250, 777, 1500])
def test_cambiar_precios_desde_d_no_cambia_la_senal_ni_la_posicion_hasta_d(revision, d):
    p, _ = _aleatorios(2000, 1)
    otra = p.copy()
    otra.iloc[d:] *= np.random.default_rng(2).uniform(0.5, 1.5, len(otra) - d)
    pos1, pos2 = posicion(p, 200, revision), posicion(otra, 200, revision)
    np.testing.assert_array_equal(pos1[:d + 1], pos2[:d + 1])
    np.testing.assert_array_equal(deseada(p, 200)[:d], deseada(otra, 200)[:d])


def test_la_posicion_del_cierre_de_d_no_gana_la_rentabilidad_de_d():
    # La bolsa se duplica en la sesión 5; la regla entra al cierre de 5: no se lleva la subida.
    p = np.array([1, 1, 1, 1, 1, 2, 2, 2.0])
    pos = np.array([0, 0, 0, 0, 0, 1, 1, 1.0])
    r = simular(p, np.ones(8), pos, 0, 7, coste=0)
    assert r["w_media"] == pytest.approx(1.0)
    pos_antes = np.array([0, 0, 0, 0, 1, 1, 1, 1.0])  # entrar al cierre de 4 sí la gana
    assert simular(p, np.ones(8), pos_antes, 0, 7, coste=0)["w_media"] == pytest.approx(2.0)


def test_comparacion_es_mayor_o_igual():
    # Precio constante: igual a su media, así que está dentro.
    p = pd.Series(100.0, index=pd.bdate_range("2020-01-01", periods=10))
    assert deseada(p, 3)[2:].tolist() == [1] * 8


def test_la_media_usa_exactamente_n_cierres():
    # Un 1.000 seguido de 199 unos. En x = 199, la media de 200 cierres incluye el 1.000:
    # (1.000 + 199) / 200 = 5,995 > 1 -> fuera. Con 199 cierres sería 1 -> dentro.
    p = pd.Series([1000.0] + [1.0] * 200, index=pd.bdate_range("2000-01-03", periods=201))
    d = deseada(p, 200)
    assert np.isnan(d[198]) and d[199] == 0 and d[200] == 1  # en x = 200 el 1.000 ya no entra


# --- Propiedades ---------------------------------------------------------------------------

def test_mercado_siempre_al_alza_empate_exacto():
    idx = pd.bdate_range("2000-01-03", periods=800)
    p = pd.Series(1.0003 ** np.arange(800), index=idx)
    g = pd.Series(1.0001 ** np.arange(800), index=idx)
    df = analizar(p, g, posicion(p, 200), anos=1)
    assert len(df) > 0 and (df["exceso"] == 0).all()
    assert resumen(df, anos=1)["n_empates"] == len(df)


@pytest.mark.parametrize("semilla", [1, 2])
def test_efectivo_igual_que_bolsa_y_coste_cero_exceso_cero(semilla):
    p, _ = _aleatorios(2500, semilla)
    df = analizar(p, p * 0.37, posicion(p, 200), anos=2, coste=0)
    assert np.abs(df["exceso"]).max() < 1e-12


@pytest.mark.parametrize("c_p, c_g", [(7.3, 1.0), (1.0, 0.04), (250.0, 3.0)])
def test_escalar_precios_o_efectivo_no_cambia_nada(c_p, c_g):
    p, g = _aleatorios(2500, 3)
    a = analizar(p, g, posicion(p, 200), anos=2)
    b = analizar(p * c_p, g * c_g, posicion(p * c_p, 200), anos=2)
    for col in ("w_media", "w_quedarse", "exceso", "dd_media", "dd_mezcla", "mejora", "en_bolsa"):
        np.testing.assert_allclose(a[col], b[col], rtol=1e-10, atol=1e-13)


def test_mezcla_w1_es_quedarse_sin_costes_y_w0_es_el_efectivo():
    p, g = _aleatorios(1200, 4)
    pa, ga = p.to_numpy(), g.to_numpy()
    r1 = simular(pa, ga, np.ones(1200), 300, 1000, coste=0)
    assert r1["w_mezcla"] == pytest.approx(pa[1000] / pa[300], rel=1e-12)
    assert r1["dd_mezcla"] == pytest.approx(caida_maxima(pa[300:1001]), rel=1e-12)
    r0 = simular(pa, ga, np.zeros(1200), 300, 1000)
    assert r0["w_mezcla"] == pytest.approx(ga[1000] / ga[300], rel=1e-12)
    assert r0["w_media"] == pytest.approx(ga[1000] / ga[300], rel=1e-12)


# --- Contraste con un bucle día a día (caja y participaciones) --------------------------------

def _bucle(p, g, pos, t0, f, c):
    caja, unidades = 1.0, 0.0
    camino = [1.0]
    if pos[t0] == 1:
        unidades, caja = caja * (1 - c) / p[t0], 0.0
    camino.append(unidades * p[t0] + caja)
    for d in range(t0 + 1, f + 1):
        caja *= g[d] / g[d - 1]
        if d < f and pos[d] != pos[d - 1]:
            if pos[d] == 1:
                unidades, caja = caja * (1 - c) / p[d], 0.0
            else:
                caja, unidades = unidades * p[d] * (1 - c), 0.0
        camino.append(unidades * p[d] + caja)
    camino = np.array(camino)
    return camino[-1], float(np.max(1 - camino / np.maximum.accumulate(camino)))


def _contraste(p, g, pos, v, coste):
    pa, ga = p.to_numpy(), (np.ones(len(p)) if g is None else g.to_numpy())
    peor = 0.0
    for t0, f in zip(v["t0"], v["f"]):
        w, dd = _bucle(pa, ga, pos, t0, f, coste)
        r = simular(pa, ga, pos, t0, f, coste)
        peor = max(peor, abs(r["w_media"] / w - 1), abs(r["dd_media"] - dd))
    return peor


@pytest.mark.parametrize("semilla, n, revision, retraso, coste", [
    (1, 50, "diaria", 0, 0.001), (2, 200, "diaria", 0, 0.005), (3, 100, "mensual", 0, 0.001),
    (4, 200, "diaria", 5, 0.001), (5, 30, "diaria", 0, 0.0)])
def test_simular_igual_que_bucle_en_todas_las_ventanas(semilla, n, revision, retraso, coste):
    p, g = _aleatorios(3000, semilla, mu=0.0002, sigma=0.015)
    pos = posicion(p, n, revision, retraso)
    v = ventanas(p, 2)
    assert len(v) > 50
    assert _contraste(p, g, pos, v, coste) < 1e-10


# --- Ventanas, revisión mensual, retraso y otra serie --------------------------------------------

def test_ventanas_con_300_sesiones_previas():
    p = pd.Series(1.0, index=pd.bdate_range("2000-01-03", "2004-12-31"))
    v = ventanas(p, 2)
    assert (v["t0"] >= 300).all()
    assert v["inicio"].iloc[0] == pd.Timestamp("2001-03-01")  # la sesión 300 es el 26 feb 2001
    assert all((b.year * 12 + b.month) - (a.year * 12 + a.month) == 24 for a, b in zip(v["inicio"], v["fin"]))
    assert v["fin"].iloc[-1] == pd.Timestamp("2004-12-01")


def test_revision_mensual_mira_fin_de_mes_y_ejecuta_la_sesion_siguiente():
    idx = pd.to_datetime(["2020-01-29", "2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04",
                          "2020-02-27", "2020-02-28", "2020-03-02", "2020-03-03"])
    p = pd.Series(1.0, index=idx)
    d = np.array([1, 0, 0, 1, 1, 1, 0, 1, 1], dtype=float)  # fines de mes: 31 ene (0) y 28 feb (0)
    pos = posicion(p, revision="mensual", d=d)
    # Antes del primer fin de mes: sin definir. Del cierre del 3 feb al 2 mar: D del 31 ene (0).
    # Desde el cierre del 2 mar: D del 28 feb (0). El 1 del 3 feb no cambia nada a mitad de mes.
    assert np.isnan(pos[:3]).all() and pos[3:].tolist() == [0, 0, 0, 0, 0, 0]
    d2 = np.array([1, 0, 1, 0, 0, 0, 1, 0, 0], dtype=float)
    assert posicion(p, revision="mensual", d=d2)[3:].tolist() == [1, 1, 1, 1, 1, 1]
    assert posicion(p, revision="mensual", d=d2)[7:].tolist() == [1, 1]


def test_retraso_de_5_sesiones():
    p, _ = _aleatorios(600, 7)
    base, tarde = posicion(p, 50), posicion(p, 50, retraso=5)
    np.testing.assert_array_equal(tarde[60:], base[55:-5])


def test_deseada_otra_serie_usa_el_cierre_de_ese_dia_o_el_anterior():
    otra = pd.Series([1.0, 1, 1, 2, 0.5], index=pd.to_datetime(
        ["1950-01-02", "1950-01-03", "1950-01-04", "1950-01-05", "1950-01-06"]))
    cal = pd.to_datetime(["1950-01-04", "1950-01-05", "1950-01-06", "1950-01-07", "1950-01-09"])
    dx = deseada_otra_serie(cal, otra, 3)
    # D de otra con 3 cierres: 4 ene 1 (1>=1), 5 ene 1 (2>=1,33), 6 ene 0 (0,5<1,17).
    # El sábado 7 y el lunes 9 usan el viernes 6. Con posicion(), la posición del cierre de k usa
    # Dx[k−1]: el último cierre de la otra serie anterior a k.
    assert dx.tolist() == [1, 1, 0, 0, 0]
    pos = posicion(pd.Series(1.0, index=cal), d=dx)
    assert np.isnan(pos[0]) and pos[1:].tolist() == [1, 1, 0, 0]


# --- Resumen y veredicto ----------------------------------------------------------------------

def test_resumen_empates_fuera_del_dinero_y_dentro_de_la_proteccion():
    df = pd.DataFrame({"inicio": pd.date_range("2000-01-01", periods=5, freq="MS"),
                       "exceso": [0.0, 0.1, -0.2, 0.3, 0.0], "mejora": [0.0, 0.05, -0.01, 0.02, 0.0],
                       "dd_media": 0.1, "dd_mezcla": 0.1, "dd_quedarse": 0.2, "en_bolsa": 0.7, "operaciones": 10})
    r = resumen(df)
    assert (r["n_ventanas"], r["n_empates"]) == (5, 2)
    assert r["pct_gana"] == pytest.approx(2 / 3) and r["mediana"] == pytest.approx(0.1)
    assert r["pct_protege"] == pytest.approx(2 / 5) and r["mediana_mejora"] == 0.0
    assert r["inicio_peor"] == pd.Timestamp("2000-03-01")


def _res(pct, med, pct_p=0.0, med_p=-0.01):
    return {"pct_gana": pct, "mediana": med, "pct_protege": pct_p, "mediana_mejora": med_p}


@pytest.mark.parametrize("us, w, esperado", [
    (_res(0.6, 0.001), _res(0.6, 0.001), "Cierto"),           # bordes de "gana": >= 0,6 y > 0
    (_res(0.6, 0.0), _res(0.7, 0.01), "Depende"),             # mediana 0 no gana
    (_res(0.59, 0.01), _res(0.7, 0.01), "Depende"),
    (_res(0.4, -0.001), _res(0.4, -0.001), "Mito"),           # bordes de "pierde": <= 0,4 y < 0
    (_res(0.41, -0.01), _res(0.3, -0.01), "Depende"),
    (_res(0.3, 0.0), _res(0.3, -0.01), "Depende"),            # mediana 0 no pierde
    (_res(0.3, -0.01, 0.6, 0.001), _res(0.3, -0.01), "Depende"),   # pierde pero protege en EE. UU.
    (_res(0.3, -0.01), _res(0.3, -0.01, 0.6, 0.001), "Depende"),   # o en World
    (_res(0.3, -0.01, 0.6, 0.0), _res(0.3, -0.01, 0.59, 0.05), "Mito"),  # bordes de "protege"
    (_res(0.7, 0.01), _res(0.3, -0.01), "Depende"),           # series contradictorias
    (_res(0.3, -0.01), _res(0.7, 0.01, 0.9, 0.1), "Depende"),
])
def test_veredicto_bordes(us, w, esperado):
    assert veredicto(us, w) == esperado


# --- Impuestos de un ETF, a mano (capital 10.000, sin costes, efectivo al 0 %) --------------------

FECHAS_IMP = pd.bdate_range("2000-01-03", "2008-12-31")


def _escalones(cambios: dict) -> np.ndarray:
    """Precio 100 que pasa a cada valor desde su fecha."""
    p = pd.Series(100.0, index=FECHAS_IMP)
    for fecha, valor in cambios.items():
        p[p.index >= pd.Timestamp(fecha)] = valor
    return p.to_numpy()


def _posiciones(tramos_dentro) -> np.ndarray:
    """1 entre cada par (desde, hasta) de fechas, ambos cierres incluidos; 0 fuera."""
    pos = np.zeros(len(FECHAS_IMP))
    for a, b in tramos_dentro:
        pos[(FECHAS_IMP >= pd.Timestamp(a)) & (FECHAS_IMP <= pd.Timestamp(b))] = 1
    return pos


def _imp(p, pos, g=None):
    g = np.ones(len(FECHAS_IMP)) if g is None else g
    return simular_impuestos(FECHAS_IMP, p, g, pos, 0, len(FECHAS_IMP) - 1, TRAMOS, coste=0.0)


def test_impuestos_venta_con_ganancia_y_escala():
    p = _escalones({"2000-06-01": 120})
    # Dentro hasta el 3 jul 2000 (vende a 120): ganancia 2.000 -> 19 % = 380.
    assert _imp(p, _posiciones([("2000-01-03", "2000-07-02")])) == pytest.approx(12000 - 380)
    # Quedarse con el precio doblado: ganancia 10.000 -> 6.000 al 19 % + 4.000 al 21 % = 1.980.
    p2 = _escalones({"2003-01-02": 200})
    assert _imp(p2, np.ones(len(FECHAS_IMP))) == pytest.approx(20000 - 1980)


def test_impuestos_perdida_compensada_y_caducada():
    # Compra a 100, vende a 90 en 2000 (pérdida 1.000), vuelve a entrar a 90 meses después y vende a
    # 120: ganancia 100 participaciones · 30 = 3.000.
    def caso(ano_venta):
        p = _escalones({"2000-03-01": 90, f"{ano_venta}-03-01": 120})
        pos = _posiciones([("2000-01-03", "2000-03-31"), ("2000-09-01", f"{ano_venta}-03-31")])
        return _imp(p, pos)
    assert caso(2004) == pytest.approx(12000 - 0.19 * 2000)  # dentro de los 4 años siguientes
    assert caso(2005) == pytest.approx(12000 - 0.19 * 3000)  # la pérdida de 2000 ya caducó


def test_impuestos_recompra_antes_de_2_meses_difiere_la_perdida():
    # Igual que el caso caducado, pero recompra al mes de vender: la pérdida se integra al vender lo
    # recomprado (2005), así que sí compensa.
    p = _escalones({"2000-03-01": 90, "2005-03-01": 120})
    pos = _posiciones([("2000-01-03", "2000-03-31"), ("2000-05-01", "2005-03-31")])
    assert _imp(p, pos) == pytest.approx(12000 - 0.19 * 2000)
    # La venta es al cierre del lunes 3 abr 2000 (primera sesión fuera); los 2 meses llegan al 3 jun.
    # Recomprar el viernes 2 jun aún difiere la pérdida; el lunes 5 jun ya no: la pérdida es de 2000
    # y en 2005 ya no sirve.
    pos_2jun = _posiciones([("2000-01-03", "2000-03-31"), ("2000-06-02", "2005-03-31")])
    assert _imp(p, pos_2jun) == pytest.approx(12000 - 0.19 * 2000)
    pos2 = _posiciones([("2000-01-03", "2000-03-31"), ("2000-06-05", "2005-03-31")])
    assert _imp(p, pos2) == pytest.approx(12000 - 0.19 * 3000)


def test_impuestos_de_los_intereses_cada_ano():
    # Siempre en efectivo; el efectivo sube un 1 % en una sesión de 2000 y en otra de 2001.
    g = pd.Series(1.0, index=FECHAS_IMP)
    g[g.index >= "2000-06-01"] *= 1.01
    g[g.index >= "2001-06-01"] *= 1.01
    final = _imp(np.full(len(FECHAS_IMP), 100.0), np.zeros(len(FECHAS_IMP)), g.to_numpy())
    ano1 = 10000 + 100 - 19  # intereses de 2000: 100, impuesto 19
    assert final == pytest.approx(ano1 + ano1 * 0.01 * (1 - 0.19))


def test_impuestos_empate_exacto_si_esta_siempre_dentro():
    p = _escalones({"2002-01-02": 130, "2004-01-02": 110})
    uno = np.ones(len(FECHAS_IMP))
    assert _imp(p, uno) == _imp(p, uno.copy())


# --- Auditoría con datos reales (se salta sin caché) ---------------------------------------------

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
    p, g = series_reales[clave]
    assert _contraste(p, g, posicion(p, 200), ventanas(p, 10), 0.001) < 1e-10


# --- Sensibilidad y "se informa" ------------------------------------------------------------------

def test_variantes_son_28_e_incluyen_el_caso_principal():
    from analisis import variantes
    v = variantes()
    assert len(v) == 28 and sum(x["bloque"] == 1 for x in v) == 18
    assert sum(x["serie"] == "eeuu" and x["bloque"] == 1 for x in v) == 12
    principal = [x for x in v if x["bloque"] == 1 and x["serie"] in ("eeuu", "world") and x["media"] == 200
                 and x["revision"] == "diaria" and x["anos"] == 10]
    assert len(principal) == 2


def test_ventanas_gspc_exige_300_cierres_de_la_otra_serie():
    from analisis import ventanas_gspc
    p = pd.Series(1.0, index=pd.bdate_range("2000-01-03", "2004-12-31"))
    otra = pd.Series(1.0, index=pd.bdate_range("2000-06-01", "2004-12-31"))
    v, vg = ventanas(p, 2), ventanas_gspc(p, otra, 2)
    assert len(vg) < len(v)
    assert (otra.index.searchsorted(vg["inicio"]) >= 300).all()
    assert otra.index.searchsorted(v["inicio"].iloc[len(v) - len(vg) - 1]) < 300


def test_impuestos_por_ventana_cero_si_siempre_dentro():
    from analisis import analizar_impuestos
    p, g = _aleatorios(1500, 8)
    v = ventanas(p, 2)
    ex = analizar_impuestos(p, g, np.ones(1500), v, TRAMOS)
    assert (ex == 0).all() and len(ex) == len(v)


def test_caminos_completos_coinciden_con_simular():
    from analisis import caminos_completos
    p, g = _aleatorios(1500, 9)
    pos = posicion(p, 100)
    cam = caminos_completos(p, g, pos, 300)
    r = simular(p.to_numpy(), g.to_numpy(), pos, 300, 1499)
    assert cam["media200"].iloc[-1] == pytest.approx(r["w_media"], rel=1e-12)
    assert cam["quedarse"].iloc[-1] == pytest.approx(r["w_quedarse"], rel=1e-12)
    assert cam["mezcla"].iloc[-1] == pytest.approx(r["w_mezcla"], rel=1e-12)


def test_estadisticas_a_mano():
    from analisis import estadisticas
    idx = pd.to_datetime(["2000-01-01", "2000-07-01", "2001-01-01"])  # 366 días
    cam = pd.DataFrame({"quedarse": [1.0, 0.5, 1.2], "media200": [1.0, 1.1, 1.21],
                        "mezcla": [1.0, 1.0, 1.0], "efectivo": [1.0, 1.0, 1.0]}, index=idx)
    e = estadisticas(cam)
    anos = 366 / 365.25
    assert e.loc["quedarse", "cagr"] == pytest.approx(1.2 ** (1 / anos) - 1)
    assert e.loc["quedarse", "caida_maxima"] == pytest.approx(0.5)
    assert e.loc["media200", "caida_maxima"] == 0
    r = np.array([-0.5, 1.4])
    assert e.loc["quedarse", "volatilidad"] == pytest.approx(r.std(ddof=1) * np.sqrt(2 / anos))
    assert e.loc["quedarse", "sharpe"] == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(2 / anos))


def test_salidas_a_mano():
    from analisis import salidas
    pos = posicion(P_10, 3)  # vende al cierre de 6 (8) y vuelve al de 8 (13)
    r = salidas(P_10, G_10, pos, 3, coste=0.01)
    assert (r["salidas"], r["con_reentrada"], r["pct_mas_barato"]) == (1, 1, 0.0)
    assert r["mediana_ventaja"] == pytest.approx(0.99 ** 2 * 1.01 ** 2 / (13 / 8) - 1)
    # Si la entrada fuese a 7,5: más barato.
    p2 = P_10.copy()
    p2.iloc[8] = 7.5
    assert salidas(p2, G_10, pos, 3, coste=0.01)["pct_mas_barato"] == 1.0


def test_crisis_a_mano():
    from analisis import CRISIS, crisis
    idx = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-14", "2020-03-20", "2020-04-30", "2020-05-04"])
    cam = pd.DataFrame({"quedarse": [1.0, 1.0, 1.1, 0.66, 0.88, 0.9], "media200": [1, 1, 1.1, 0.99, 0.99, 1.0]},
                       index=idx)
    pos = pd.Series([1, 1, 0, 0, 1, 1], index=idx)
    t = crisis(cam, pos)
    assert list(t["crisis"]) == ["2020"] and "2020" in CRISIS
    fila = t.iloc[0]
    assert fila["rent_quedarse"] == pytest.approx(-0.12) and fila["caida_quedarse"] == pytest.approx(0.4)
    assert fila["rent_media200"] == pytest.approx(-0.01) and fila["caida_media200"] == pytest.approx(1 - 0.99 / 1.1)
    # Rendimientos del tramo: los ganan las posiciones del 31 ene, 14 feb y 20 mar → fuera 2 de 3.
    assert fila["pct_fuera"] == pytest.approx(2 / 3)


def test_publicado_igual(tmp_path):
    from analisis import publicado_igual
    p, g = _aleatorios(1500, 10)
    df = analizar(p, g, posicion(p, 100), 2)
    path = tmp_path / "principal.csv"
    assert publicado_igual(path, df) is None
    df.to_csv(path, index=False, float_format="%.6f")
    assert publicado_igual(path, df) is True
    otro = df.copy()
    otro.loc[3, "exceso"] += 1e-4
    assert publicado_igual(path, otro) is False
    assert publicado_igual(path, df.iloc[1:].reset_index(drop=True)) is False
