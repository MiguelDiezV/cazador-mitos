"""Mito 03: "Compra en las caídas".

Sigue el pre-registro de informe.md, sección 2 (27 dic 2026, antes de mirar datos):
1. Quién: ahorra 1 cada mes (primera sesión del mes) y no vende nunca.
   - DCA (referencia): compra al cierre del día de la aportación.
   - Caídas: guarda la aportación en efectivo hasta que hay señal de caída y entonces invierte
     todo lo acumulado; mientras dure la caída, invierte cada aportación el mismo día.
2. Señal en la sesión d: el cierre de la víspera está un `umbral` (10 %) o más por debajo del
   máximo de la serie hasta la víspera (máximo desde el inicio de la serie, no de la ventana).
   Se compra al cierre de d: no se mira al futuro.
3. El efectivo se remunera al tipo a corto (letra a 1 mes en EE. UU.; EONIA/€STR en euros),
   como índice acumulado G. Sensibilidad: efectivo al 0 %.
4. Métrica: exceso = W_caídas / W_DCA − 1 al final de la ventana; el efectivo cuenta como riqueza.
5. Ventanas de 10 años, una por mes de inicio, solapadas: 120 aportaciones desde la primera sesión
   de un mes; fin = primera sesión del mismo mes 10 años después (se valora, no se aporta).
6. Empates (exceso = 0) aparte: ni en el % de ventanas ganadas ni en la mediana.
7. Veredicto:
   - Cierto: gana en >= 60 % de las ventanas y mediana > 0, en EE. UU. y en World.
   - Mito: gana en <= 40 % y mediana < 0, en EE. UU. y en World.
   - Depende: cualquier otro caso.
8. Sensibilidad (18 variantes): caída {5, 10, 20 %} × ventana {10, 20 años} × efectivo
   {remunerado, 0 %} en EE. UU. (12) y caída {5, 10, 20 %} × 10 años × efectivo en World (6).

Datos (aclaración del 27 dic 2026, tras validarlos y antes de calcular resultados):
- EE. UU.: mercado con dividendos (tr_mkt) y letra a 1 mes (cash) de Kenneth French
  (inversion_lab.data.load_french_daily), con el tipo diario reconstruido desde el fichero
  mensual. En USD, hasta FECHA_FIN_EEUU.
- World: MSCI World en EUR con dividendos (load_prices()["world"]) y EONIA/€STR
  (get_euro_overnight), capitalizado ACT/360 sin suelo en 0. Hasta FECHA_FIN_WORLD.

Uso (desde la raíz del repo): python mitos/03_comprar_caidas/analisis.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inversion_lab.backtest import contribution_dates
from inversion_lab.data import cash_growth, get_euro_overnight, load_french_daily, load_prices
from inversion_lab.metrics import xirr

DIAS_MES = 30.4375  # 365,25 / 12
TOLERANCIA = 1e-12  # 90/100 − 1 no es exactamente −0,10 en coma flotante
# Última sesión de cada serie en la descarga usada (French 202610; inversion-lab del 9 dic 2026).
# Fija las ventanas para quien lo reproduzca otro día.
FECHA_FIN_EEUU = "2026-10-30"
FECHA_FIN_WORLD = "2026-12-09"


# --- Datos -------------------------------------------------------------------------

def cortar(serie: pd.Series, fecha_fin: str, nombre: str) -> pd.Series:
    """`serie` hasta `fecha_fin` incluida. ValueError si los datos no llegan a esa fecha."""
    fin = pd.Timestamp(fecha_fin)
    if serie.index[-1] < fin:
        raise ValueError(f"{nombre}: los datos acaban el {serie.index[-1].date()} y el análisis "
                         f"necesita llegar al {fin.date()}. Actualiza la descarga o revisa la fecha de fin.")
    return serie[serie.index <= fin]


def cargar_eeuu() -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de EE. UU.: tr_mkt y cash de French, hasta FECHA_FIN_EEUU."""
    d = load_french_daily()
    precios = cortar(d["tr_mkt"], FECHA_FIN_EEUU, "French (EE. UU.)").rename("eeuu")
    efectivo = d["cash"].loc[precios.index].rename("efectivo_eeuu")
    return precios, efectivo


def indice_efectivo(tipos: pd.Series, fechas: pd.DatetimeIndex) -> pd.Series:
    """Índice acumulado G del efectivo en el calendario `fechas`, con G = 1 en la primera.

    G_i = G_{i−1} · cash_growth(tipos, fechas[i−1], fechas[i]) (ACT/360, sin suelo en 0; fines de
    semana y festivos con el último tipo publicado). ValueError si los tipos no cubren el periodo.
    """
    tipos = tipos.dropna().sort_index()
    if len(fechas) > 1 and tipos.index[-1] < fechas[-2]:
        raise ValueError(f"Los tipos acaban el {tipos.index[-1].date()} y el índice de efectivo "
                         f"necesita un tipo del {fechas[-2].date()}")
    g = np.ones(len(fechas))
    for i in range(1, len(fechas)):
        g[i] = g[i - 1] * cash_growth(tipos, fechas[i - 1], fechas[i])
    return pd.Series(g, index=fechas)


def cargar_world() -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de World: MSCI World en EUR y EONIA/€STR, hasta FECHA_FIN_WORLD."""
    precios = cortar(load_prices()["world"].dropna(), FECHA_FIN_WORLD, "MSCI World (EUR)").rename("world")
    efectivo = indice_efectivo(get_euro_overnight(), precios.index).rename("efectivo_world")
    return precios, efectivo


# --- Reglas y métricas ---------------------------------------------------------------


def senal_caida(precios: pd.Series, umbral: float) -> pd.Series:
    """True en la sesión d si el cierre de d−1 está un `umbral` o más por debajo del máximo
    de la serie hasta d−1 (incluido). Primera sesión: False.

    La comparación es P[d−1] <= max * (1 − umbral) * (1 + 1e-12) para que una caída de
    justo el umbral cuente pese al redondeo.
    """
    if not 0 < umbral < 1:
        raise ValueError("umbral debe estar entre 0 y 1")
    p = precios.astype(float)
    vispera = p.shift(1)
    maximo = p.cummax().shift(1)
    senal = vispera <= maximo * (1 - umbral) * (1 + TOLERANCIA)  # NaN -> False
    senal.iloc[0] = False
    return senal.astype(bool)


def primeras_sesiones(precios: pd.Series) -> pd.DatetimeIndex:
    """Primera sesión de cada mes (contribution_dates de inversion-lab), sin el primer mes si la
    serie empieza después de su primer día hábil."""
    idx = precios.dropna().index
    if len(idx) == 0:
        return pd.DatetimeIndex([])
    primeras = contribution_dates(precios.to_frame("p"), idx[0], idx[-1], ["p"])
    if idx[0] > pd.offsets.BMonthBegin().rollback(idx[0]):
        primeras = primeras[1:]
    return primeras


def ventanas(precios: pd.Series, anos: int) -> list[tuple[pd.DatetimeIndex, pd.Timestamp]]:
    """(fechas_aportacion, fin) de cada ventana de `anos` años, una por mes de inicio.

    fechas_aportacion: primera sesión de 12 * anos meses seguidos (primeras_sesiones).
    fin: primera sesión del mes siguiente a la última aportación.
    Se descarta el primer mes si la serie empieza después de su primer día hábil, y cualquier
    ventana a la que le falte un mes en la serie.
    """
    primeras = primeras_sesiones(precios)
    meses = primeras.year * 12 + primeras.month
    n = 12 * anos
    salida = []
    for i in range(len(primeras) - n):
        if meses[i + n] - meses[i] == n:
            salida.append((primeras[i:i + n], primeras[i + n]))
    return salida


def simular(precios: pd.Series, efectivo: pd.Series | None, senal: pd.Series,
            fechas: pd.DatetimeIndex, fin: pd.Timestamp) -> dict:
    """Aporta 1 en cada fecha de `fechas` y valora las dos estrategias en `fin`.

    efectivo: índice acumulado G con el mismo calendario que precios (None = efectivo al 0 %).
    senal: salida de senal_caida, con el mismo calendario que precios.

    W_dca    = Σ P_fin / P_t
    W_caídas = Σ G_s / G_t · P_fin / P_s, con s = primera sesión >= t con señal y s < fin;
               si no hay ninguna, G_fin / G_t (la aportación sigue en efectivo).

    Devuelve w_dca, w_caidas, exceso, pct_sin_invertir (fracción de aportaciones que llegan a fin
    sin invertir) y espera_media (meses de días naturales / 30,4375; las no invertidas esperan
    hasta fin).
    """
    idx = precios.index
    if not senal.index.equals(idx):
        raise ValueError("senal debe tener el mismo calendario que precios")
    if efectivo is None:
        g = np.ones(len(idx))
    else:
        if not efectivo.index.equals(idx):
            raise ValueError("efectivo debe tener el mismo calendario que precios")
        g = efectivo.to_numpy(dtype=float)
    p = precios.to_numpy(dtype=float)

    t = idx.get_indexer(pd.DatetimeIndex(fechas))
    f = idx.get_loc(pd.Timestamp(fin))
    if len(t) == 0 or (t < 0).any():
        raise ValueError("todas las fechas de aportación deben estar en precios")
    if (t >= f).any():
        raise ValueError("las aportaciones deben ser anteriores a fin")

    # s = primera sesión con señal >= t; f (= sin invertir) si no hay ninguna antes de fin.
    con_senal = np.append(np.flatnonzero(senal.to_numpy(dtype=bool)), f)
    s = np.minimum(con_senal[np.searchsorted(con_senal[:-1], t)], f)
    invertida = s < f

    w_dca = float(np.sum(p[f] / p[t]))
    por_aportacion = np.where(invertida, (g[s] / g[t]) * (p[f] / p[s]), g[f] / g[t])
    w_caidas = float(np.sum(por_aportacion))
    dias = (idx[s] - idx[t]).days.to_numpy()
    return {
        "w_dca": w_dca,
        "w_caidas": w_caidas,
        "exceso": w_caidas / w_dca - 1,
        "pct_sin_invertir": float(np.mean(~invertida)),
        "espera_media": float(np.mean(dias) / DIAS_MES),
    }


def analizar_ventanas(precios: pd.Series, efectivo: pd.Series | None, umbral: float,
                      anos: int) -> pd.DataFrame:
    """Una fila por ventana: inicio, fin y lo que devuelve simular.

    La señal se calcula una sola vez sobre la serie completa (máximo desde su inicio).
    """
    senal = senal_caida(precios, umbral)
    filas = []
    for fechas, fin in ventanas(precios, anos):
        filas.append({"inicio": fechas[0], "fin": fin,
                      **simular(precios, efectivo, senal, fechas, fin)})
    return pd.DataFrame(filas)


def resumen(df: pd.DataFrame) -> dict:
    """Resumen del exceso por ventana. Los empates (exceso == 0) se cuentan y se apartan:
    pct_gana (fracción), mediana, p5, p95, mejor y peor se calculan sin ellos."""
    empate = df["exceso"] == 0
    sin = df.loc[~empate]
    if sin.empty:
        raise ValueError("todas las ventanas son empates: no hay nada que resumir")
    exceso = sin["exceso"]
    i_mejor, i_peor = exceso.idxmax(), exceso.idxmin()
    return {
        "n_ventanas": len(df),
        "n_empates": int(empate.sum()),
        "pct_gana": int((exceso > 0).sum()) / len(exceso),
        "mediana": float(exceso.median()),
        "p5": float(exceso.quantile(0.05)),
        "p95": float(exceso.quantile(0.95)),
        "mejor": float(exceso[i_mejor]),
        "fecha_mejor": sin.at[i_mejor, "inicio"],
        "peor": float(exceso[i_peor]),
        "fecha_peor": sin.at[i_peor, "inicio"],
    }


def veredicto(res_eeuu: dict, res_world: dict) -> str:
    """Cierto / Mito / Depende con los umbrales del pre-registro (las dos series deben cumplir)."""
    def cierto(r):
        return r["pct_gana"] >= 0.6 and r["mediana"] > 0

    def mito(r):
        return r["pct_gana"] <= 0.4 and r["mediana"] < 0

    if cierto(res_eeuu) and cierto(res_world):
        return "Cierto"
    if mito(res_eeuu) and mito(res_world):
        return "Mito"
    return "Depende"


# --- Diagnósticos (se informan, no deciden) ------------------------------------------

def compras(precios: pd.Series, efectivo: pd.Series | None, senal: pd.Series,
            fechas: pd.DatetimeIndex, fin: pd.Timestamp) -> pd.DataFrame:
    """Compras de la estrategia Caídas en una ventana, de mayor a menor importe.

    importe: efectivo invertido ese día en unidades de aportación (Σ G_s / G_t de las aportaciones
    que se invierten en s); aportaciones: cuántas; espera_media: meses desde que se aportaron.
    Las aportaciones que llegan a fin sin invertir no aparecen.
    """
    idx = precios.index
    g = np.ones(len(idx)) if efectivo is None else efectivo.to_numpy(dtype=float)
    t = idx.get_indexer(pd.DatetimeIndex(fechas))
    f = idx.get_loc(pd.Timestamp(fin))
    con_senal = np.append(np.flatnonzero(senal.to_numpy(dtype=bool)), f)
    s = np.minimum(con_senal[np.searchsorted(con_senal[:-1], t)], f)
    inv = s < f
    df = pd.DataFrame({"fecha": idx[s[inv]], "importe": g[s[inv]] / g[t[inv]],
                       "espera": (idx[s[inv]] - idx[t[inv]]).days / DIAS_MES})
    out = df.groupby("fecha").agg(importe=("importe", "sum"), aportaciones=("importe", "size"),
                                  espera_media=("espera", "mean"))
    return out.sort_values("importe", ascending=False)


def por_decada(df: pd.DataFrame) -> pd.DataFrame:
    """Por década de inicio: ventanas, empates y, sin empates, % en que gana Caídas y mediana."""
    filas = []
    for dec, g in df.groupby((df["inicio"].dt.year // 10) * 10):
        sin = g.loc[g["exceso"] != 0, "exceso"]
        filas.append({"decada": f"{dec}s", "ventanas": len(g), "empates": int((g["exceso"] == 0).sum()),
                      "pct_gana": (sin > 0).mean() if len(sin) else np.nan,
                      "mediana": sin.median() if len(sin) else np.nan})
    return pd.DataFrame(filas).set_index("decada")


# --- Sensibilidad (pre-registrada: 18 variantes) --------------------------------------

UMBRALES = (0.05, 0.10, 0.20)
VARIANTES = ([("eeuu", u, a, e) for u in UMBRALES for a in (10, 20) for e in ("remunerado", "0%")]
             + [("world", u, 10, e) for u in UMBRALES for e in ("remunerado", "0%")])


def zona(pct_gana: float, mediana: float) -> str:
    """Los dos cortes del veredicto aplicados a una sola serie: cierto / mito / intermedia."""
    if pct_gana >= 0.6 and mediana > 0:
        return "cierto"
    if pct_gana <= 0.4 and mediana < 0:
        return "mito"
    return "intermedia"


def sensibilidad(series: dict[str, tuple[pd.Series, pd.Series]], variantes=VARIANTES) -> pd.DataFrame:
    """Una fila por variante (serie, umbral, años, efectivo): resumen sin empates y zona.

    series: {"eeuu": (precios, efectivo), "world": (...)}; efectivo "0%" usa None.
    """
    filas = []
    for clave, umbral, anos, ef in variantes:
        precios, efectivo = series[clave]
        df = analizar_ventanas(precios, efectivo if ef == "remunerado" else None, umbral, anos)
        r = resumen(df)
        filas.append({"serie": clave, "umbral": umbral, "anos": anos, "efectivo": ef,
                      "n_ventanas": r["n_ventanas"], "n_empates": r["n_empates"],
                      "pct_gana": r["pct_gana"], "mediana": r["mediana"], "p5": r["p5"], "p95": r["p95"],
                      "mediana_espera": df["espera_media"].median(),
                      "mediana_sin_invertir": df["pct_sin_invertir"].median(),
                      "zona": zona(r["pct_gana"], r["mediana"])})
    return pd.DataFrame(filas)


# --- La otra mitad de la frase (pre-registrada, informa) ------------------------------

def r12(precios: pd.Series) -> pd.Series:
    """r12_d = P[primera sesión >= d + 12 meses naturales] / P[d] − 1; NaN si esa sesión no existe.

    Mira al futuro a propósito: mide qué tal salió comprar el día d, no es una señal.
    """
    idx = precios.index
    pos = idx.searchsorted(idx + pd.DateOffset(months=12))
    ok = pos < len(idx)
    p = precios.to_numpy(dtype=float)
    out = np.full(len(idx), np.nan)
    out[ok] = p[pos[ok]] / p[ok] - 1
    return pd.Series(out, index=idx)


def estadisticas(r: pd.Series) -> dict:
    """n, media, mediana, % positivas y p5 de una serie de rentabilidades (sin NaN)."""
    r = r.dropna()
    return {"n": len(r), "media": r.mean(), "mediana": r.median(),
            "pct_positivas": (r > 0).mean(), "p5": r.quantile(0.05)}


def tabla_r12(r: pd.Series, senal: pd.Series) -> pd.DataFrame:
    """r12 de las sesiones con señal, sin señal y todas. Las sesiones se solapan: sin p-valores."""
    filas = {"con señal": r[senal], "sin señal": r[~senal], "todas": r}
    return pd.DataFrame({k: estadisticas(v) for k, v in filas.items()}).T


def otra_mitad(series: dict[str, tuple[pd.Series, pd.Series]], umbral: float = 0.10) -> pd.DataFrame:
    """Tabla larga: serie, periodo ("toda" o década, solo EE. UU.), grupo y estadísticas de r12."""
    filas = []
    for clave, (precios, _) in series.items():
        r = r12(precios)
        senal = senal_caida(precios, umbral)
        trozos = {"toda": slice(None)}
        if clave == "eeuu":
            decadas = (precios.index.year // 10) * 10
            trozos |= {f"{d}s": decadas == d for d in sorted(set(decadas))}
        for periodo, sel in trozos.items():
            t = tabla_r12(r[sel], senal[sel])
            for grupo, fila in t.iterrows():
                filas.append({"serie": clave, "periodo": periodo, "grupo": grupo, **fila.to_dict()})
    out = pd.DataFrame(filas)
    out["n"] = out["n"].astype(int)
    return out


# --- XIRR (pre-registrada, informa) ----------------------------------------------------

def dif_xirr(fechas: pd.DatetimeIndex, fin: pd.Timestamp, w_dca: float, w_caidas: float) -> float:
    """XIRR(Caídas) − XIRR(DCA) en tanto por uno al año, con los mismos flujos: −1 en cada
    aportación y la riqueza final en fin (inversion_lab.metrics.xirr)."""
    fechas_flujo = list(fechas) + [fin]
    aportes = [-1.0] * len(fechas)
    return xirr(fechas_flujo, aportes + [w_caidas]) - xirr(fechas_flujo, aportes + [w_dca])


def xirr_ventanas(precios: pd.Series, df: pd.DataFrame, anos: int) -> pd.Series:
    """dif_xirr de cada ventana de `df` (salida de analizar_ventanas), indexada por inicio."""
    v = {f[0]: (f, fin) for f, fin in ventanas(precios, anos)}
    return pd.Series([dif_xirr(*v[fila.inicio], fila.w_dca, fila.w_caidas) for fila in df.itertuples()],
                     index=df["inicio"])


# --- Diagnóstico añadido DESPUÉS de ver el resultado principal (no pre-registrado) -------
# ¿Se compra más barato? Mira cada aportación por separado, sin ventanas.

def ventaja_compra(precios: pd.Series, efectivo: pd.Series | None, senal: pd.Series) -> pd.DataFrame:
    """Una fila por mes de la serie completa: aportación en t (primera sesión del mes) y compra en
    s = primera sesión >= t con señal (hasta el final de la serie, sin ventana).

    ventaja = (G_s / G_t) / (P_s / P_t) − 1: positiva si esperar compró más barato, contando el interés.
    estado: "espera" (s > t), "mismo día" (s = t, ventaja 0) o "sin señal" (no hay señal hasta el
    final de la serie: ventaja y espera NaN).
    """
    idx = precios.index
    p = precios.to_numpy(dtype=float)
    g = np.ones(len(idx)) if efectivo is None else efectivo.to_numpy(dtype=float)
    t = idx.get_indexer(primeras_sesiones(precios))
    con_senal = np.flatnonzero(senal.to_numpy(dtype=bool))
    k = np.searchsorted(con_senal, t)
    hay = k < len(con_senal)
    s = np.where(hay, con_senal[np.minimum(k, len(con_senal) - 1)], -1)
    ventaja = np.full(len(t), np.nan)
    espera = np.full(len(t), np.nan)
    ventaja[hay] = (g[s[hay]] / g[t[hay]]) / (p[s[hay]] / p[t[hay]]) - 1
    espera[hay] = (idx[s[hay]] - idx[t[hay]]).days / DIAS_MES
    estado = np.where(~hay, "sin señal", np.where(s == t, "mismo día", "espera"))
    fecha_s = np.where(hay, idx.values[np.maximum(s, 0)], np.datetime64("NaT"))
    return pd.DataFrame({"t": idx[t], "s": pd.DatetimeIndex(fecha_s),
                         "espera_meses": espera, "ventaja": ventaja, "estado": estado})


TRAMOS_ESPERA = [(0, 3, "hasta 3 meses"), (3, 12, "3-12 meses"), (12, 24, "12-24 meses"),
                 (24, np.inf, "más de 24 meses")]


def resumen_ventaja(v: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Entre las que esperan: n, % con ventaja > 0, mediana, p5, p95 y mediana de la espera; aparte,
    las que invierten el mismo día y las que no encuentran señal. Y la tabla por tramos de espera
    (tramo (a, b]: más de a meses y hasta b)."""
    esp = v[v["estado"] == "espera"]
    res = {"meses": len(v), "mismo_dia": int((v["estado"] == "mismo día").sum()),
           "sin_senal": int((v["estado"] == "sin señal").sum()), "esperan": len(esp),
           "pct_ventaja_pos": (esp["ventaja"] > 0).mean(), "mediana": esp["ventaja"].median(),
           "p5": esp["ventaja"].quantile(0.05), "p95": esp["ventaja"].quantile(0.95),
           "mediana_espera": esp["espera_meses"].median()}
    filas = []
    for a, b, nombre in TRAMOS_ESPERA:
        tr = esp[(esp["espera_meses"] > a) & (esp["espera_meses"] <= b)]
        filas.append({"tramo": nombre, "n": len(tr),
                      "pct_ventaja_pos": (tr["ventaja"] > 0).mean() if len(tr) else np.nan,
                      "mediana": tr["ventaja"].median() if len(tr) else np.nan})
    return res, pd.DataFrame(filas)


def decadas_efectivo(precios: pd.Series, efectivo: pd.Series, umbral: float = 0.10,
                     anos: int = 10) -> pd.DataFrame:
    """Diagnóstico añadido después de ver el resultado: por década de inicio, con efectivo
    remunerado y al 0 %, para ver cuánto de las victorias viene del interés."""
    rem = por_decada(analizar_ventanas(precios, efectivo, umbral, anos))
    cero = por_decada(analizar_ventanas(precios, None, umbral, anos))
    return rem.add_suffix("_remunerado").join(cero.add_suffix("_0pct"))


# --- Caso principal -------------------------------------------------------------------

UMBRAL = 0.10
ANOS = 10
CARPETA = Path(__file__).parent
RESULTADOS = CARPETA / "resultados"


def _imprimir_resumen(nombre: str, res: dict, df: pd.DataFrame) -> None:
    print(f"## {nombre}")
    print(f"Ventanas: {res['n_ventanas']}  Empates: {res['n_empates']}  "
          f"Sin empates: {res['n_ventanas'] - res['n_empates']}")
    print(f"Caídas gana en: {res['pct_gana']:.1%}  Mediana del exceso: {res['mediana']:+.2%}")
    print(f"p5: {res['p5']:+.2%}  p95: {res['p95']:+.2%}")
    print(f"Mejor: {res['mejor']:+.2%} (inicio {res['fecha_mejor']:%Y-%m})  "
          f"Peor: {res['peor']:+.2%} (inicio {res['fecha_peor']:%Y-%m})")
    print(f"Mediana de espera_media: {df['espera_media'].median():.1f} meses  "
          f"Mediana de pct_sin_invertir: {df['pct_sin_invertir'].median():.1%}")
    print()


def _imprimir_extremos(nombre: str, precios, efectivo, senal, df: pd.DataFrame) -> None:
    print(f"### {nombre}: mejor y peor ventana")
    v = dict((fechas[0], (fechas, fin)) for fechas, fin in ventanas(precios, ANOS))
    sin = df[df["exceso"] != 0]
    for etiqueta, i in (("Mejor", sin["exceso"].idxmax()), ("Peor", sin["exceso"].idxmin())):
        fila = df.loc[i]
        fechas, fin = v[fila["inicio"]]
        c = compras(precios, efectivo, senal, fechas, fin)
        print(f"{etiqueta}: {fila['inicio']:%Y-%m-%d} -> {fila['fin']:%Y-%m-%d}  exceso {fila['exceso']:+.2%}  "
              f"espera media {fila['espera_media']:.1f} meses  sin invertir {fila['pct_sin_invertir']:.1%}  "
              f"días de compra {len(c)}")
        for fecha, compra in c.head(3).iterrows():
            print(f"    {fecha:%Y-%m-%d}: {compra['importe']:.1f} aportaciones de valor "
                  f"({int(compra['aportaciones'])} aportaciones, espera media {compra['espera_media']:.1f} meses)")
    print()


def _pct(x: float) -> str:
    return f"{x:+.2%}"


def _publicado_igual(path: Path, df: pd.DataFrame) -> bool | None:
    """¿El CSV ya publicado coincide con df (6 decimales)? None si aún no existe."""
    if not path.exists():
        return None
    antes = pd.read_csv(path, parse_dates=["inicio", "fin"])
    if antes.shape != df.shape or not antes[["inicio", "fin"]].equals(df[["inicio", "fin"]]):
        return False
    num = df.columns.drop(["inicio", "fin"])
    return bool(np.allclose(antes[num].to_numpy(), df[num].to_numpy(), rtol=0, atol=5e-7))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # en Windows, redirigido a un archivo, sería cp1252
    RESULTADOS.mkdir(exist_ok=True)
    series = {"EE. UU.": ("eeuu", *cargar_eeuu()), "World": ("world", *cargar_world())}
    resultados = {}
    for nombre, (clave, precios, efectivo) in series.items():
        df = analizar_ventanas(precios, efectivo, UMBRAL, ANOS)
        path = RESULTADOS / f"principal_{clave}.csv"
        igual = _publicado_igual(path, df)
        if igual is False:
            raise RuntimeError(f"{path.name} no coincide con el caso principal ya publicado")
        df.to_csv(path, index=False, float_format="%.6f")
        resultados[nombre] = (df, resumen(df))

    print(f"# Caso principal: caída >= {UMBRAL:.0%}, ventanas de {ANOS} años, efectivo remunerado\n")
    for nombre, (df, res) in resultados.items():
        _imprimir_resumen(nombre, res, df)

    print("# Diagnósticos (se informan, no deciden)\n")
    for nombre, (clave, precios, efectivo) in series.items():
        senal = senal_caida(precios, UMBRAL)
        print(f"{nombre}: sesiones con señal {senal.mean():.1%} ({int(senal.sum())} de {len(senal)})")
        _imprimir_extremos(nombre, precios, efectivo, senal, resultados[nombre][0])

    print("### EE. UU. por década de inicio")
    tabla = por_decada(resultados["EE. UU."][0])
    print(tabla.to_string(formatters={"pct_gana": "{:.0%}".format, "mediana": "{:+.2%}".format}))
    print()
    print(f"Veredicto según la regla: {veredicto(resultados['EE. UU.'][1], resultados['World'][1])}\n")

    datos = {clave: (precios, efectivo) for clave, precios, efectivo in series.values()}

    # Sensibilidad (pre-registrada)
    sens = sensibilidad(datos)
    sens.to_csv(RESULTADOS / "sensibilidad.csv", index=False, float_format="%.6f")
    for nombre, (clave, _, _) in series.items():
        fila = sens[(sens.serie == clave) & (sens.umbral == UMBRAL) & (sens.anos == ANOS)
                    & (sens.efectivo == "remunerado")].iloc[0]
        r = resultados[nombre][1]
        igual = (fila.n_ventanas, fila.n_empates, fila.pct_gana, fila.mediana) == (
            r["n_ventanas"], r["n_empates"], r["pct_gana"], r["mediana"])
        print(f"Caso principal de {nombre} en la sensibilidad idéntico al publicado: {igual}")
        if not igual:
            raise RuntimeError("La sensibilidad no reproduce el caso principal")
    print("\n# Sensibilidad (18 variantes pre-registradas)")
    print(sens.to_string(index=False, formatters={
        "umbral": "{:.0%}".format, "pct_gana": "{:.1%}".format, "mediana": _pct, "p5": _pct, "p95": _pct,
        "mediana_espera": "{:.1f}".format, "mediana_sin_invertir": "{:.1%}".format}))
    print(f"Zonas: {sens.zona.value_counts().to_dict()}\n")

    # La otra mitad de la frase (pre-registrada)
    om = otra_mitad(datos, UMBRAL)
    om.to_csv(RESULTADOS / "otra_mitad.csv", index=False, float_format="%.6f")
    print("# La otra mitad: rentabilidad a 12 meses tras cada sesión (sesiones solapadas: sin p-valores)")
    print(om.to_string(index=False, formatters={"media": _pct, "mediana": _pct, "p5": _pct,
                                                 "pct_positivas": "{:.1%}".format}))
    print()

    # XIRR (pre-registrada)
    print("# Diferencia de XIRR (Caídas − DCA), caso principal, sin empates, pp al año")
    for nombre, (clave, precios, _) in series.items():
        df = resultados[nombre][0]
        d = xirr_ventanas(precios, df[df["exceso"] != 0], ANOS) * 100
        print(f"{nombre}: ventanas {len(d)}  mediana {d.median():+.2f}  p5 {d.quantile(0.05):+.2f}  "
              f"p95 {d.quantile(0.95):+.2f}  (exceso > 0 y XIRR > 0 coinciden: "
              f"{bool(((df.loc[df['exceso'] != 0, 'exceso'] > 0).to_numpy() == (d > 0).to_numpy()).all())})")
    print()

    # Diagnósticos añadidos después de ver el resultado principal (no pre-registrados)
    print("# Diagnóstico añadido después de ver el resultado: ¿se compra más barato?")
    filas_res, filas_tramos = [], []
    for nombre, (clave, precios, efectivo) in series.items():
        res, tramos = resumen_ventaja(ventaja_compra(precios, efectivo, senal_caida(precios, UMBRAL)))
        filas_res.append({"serie": clave, **res})
        filas_tramos.append(tramos.assign(serie=clave))
    vres = pd.DataFrame(filas_res)
    vtramos = pd.concat(filas_tramos)[["serie", "tramo", "n", "pct_ventaja_pos", "mediana"]]
    vres.to_csv(RESULTADOS / "compra_mas_barata.csv", index=False, float_format="%.6f")
    vtramos.to_csv(RESULTADOS / "compra_por_espera.csv", index=False, float_format="%.6f")
    print(vres.to_string(index=False, formatters={"pct_ventaja_pos": "{:.1%}".format, "mediana": _pct,
                                                   "p5": _pct, "p95": _pct, "mediana_espera": "{:.1f}".format}))
    print(vtramos.to_string(index=False, formatters={"pct_ventaja_pos": "{:.1%}".format, "mediana": _pct}))
    print()

    print("# Diagnóstico añadido después de ver el resultado: EE. UU. por década, efectivo remunerado y al 0 %")
    _, precios_us, efectivo_us = series["EE. UU."]
    dec = decadas_efectivo(precios_us, efectivo_us, UMBRAL, ANOS)
    dec.to_csv(RESULTADOS / "decadas_efectivo.csv", float_format="%.6f")
    print(dec.to_string(formatters={c: ("{:.0%}".format if c.startswith("pct") else _pct)
                                    for c in dec.columns if c.startswith(("pct", "mediana"))}))


if __name__ == "__main__":
    main()
