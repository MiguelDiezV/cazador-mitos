"""Mito 03: análisis EXPLORATORIOS de robustez.

Todo lo de este archivo se definió el 27 dic 2026, DESPUÉS de ver el resultado principal y la
sensibilidad, y antes de calcularlo (informe.md, final de la sección 2). No decide el veredicto,
que ya fijó la regla pre-registrada (Mito). Se publica salga lo que salga.

A. Placebo: la señal desplazada en círculo.
B. Bootstrap estacionario por bloques de (rentabilidad del mercado, del efectivo).
C. Otros mercados de French: Japón, Europa y Asia-Pacífico sin Japón.
D. Superficie de parámetros: caída del 1 % al 40 % × años × efectivo.
E. Elegir la caída con el pasado (ventanas que acaban antes de 1976) y evaluarla después.
F. Espera con tope de M meses.
G. Otras definiciones de la señal: máximo de 252 sesiones, ^GSPC sin dividendos, compra tardía.
H. ¿Cuándo gana esperar? Exceso frente a la prima de la bolsa (usa el futuro a propósito).
I. Paradoja de la otra mitad (r12 usa el futuro a propósito).

Salvo que se diga otra cosa: caída del 10 %, ventanas de 10 años, efectivo remunerado y resumen
sin empates. Uso (desde la raíz del repo): python mitos/03_comprar_caidas/robustez.py
"""

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from analisis import (
    DIAS_MES,
    FECHA_FIN_EEUU,
    TOLERANCIA,
    cargar_eeuu,
    cargar_world,
    cortar,
    estadisticas,
    primeras_sesiones,
    r12,
    senal_caida,
    ventanas,
    zona,
)

SEMILLA = 20261227
UMBRAL = 0.10
ANOS = 10
CORTE = pd.Timestamp("1976-01-01")  # E y F: ventanas que acaban antes / empiezan desde esta fecha
RESULTADOS = Path(__file__).parent / "resultados"


# --- Núcleo vectorizado: todas las ventanas de una vez ----------------------------------

def matriz_ventanas(precios: pd.Series, anos: int) -> tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
    """Posiciones de las aportaciones (ventanas × 12·años), posición de fin de cada ventana e inicios.

    Mismas ventanas que analisis.ventanas.
    """
    idx = precios.index
    v = ventanas(precios, anos)
    if not v:
        return np.empty((0, 12 * anos), dtype=int), np.empty(0, dtype=int), pd.DatetimeIndex([])
    T = np.vstack([idx.get_indexer(f) for f, _ in v])
    F = idx.get_indexer(pd.DatetimeIndex([fin for _, fin in v]))
    return T, F, pd.DatetimeIndex([f[0] for f, _ in v])


def siguiente_senal(senal: np.ndarray) -> np.ndarray:
    """nxt[i] = primera posición j >= i con señal; len(senal) si no hay ninguna."""
    n = len(senal)
    pos = np.where(np.asarray(senal, dtype=bool), np.arange(n), n)
    return np.minimum.accumulate(pos[::-1])[::-1]


def simular_matriz(p: np.ndarray, g: np.ndarray | None, nxt: np.ndarray, T: np.ndarray, F: np.ndarray,
                   retraso: int = 0, tope: np.ndarray | None = None) -> dict:
    """simular() para todas las ventanas a la vez (mismas fórmulas).

    s = primera sesión >= t con señal (nxt), más `retraso` sesiones; si `tope` (misma forma que T)
    llega antes, s = tope. Si s >= fin, la aportación sigue en efectivo.
    Devuelve arrays por ventana: w_dca, w_caidas, exceso y pct_sin_invertir.
    """
    n = len(p)
    g = np.ones(n) if g is None else g
    Fc = F[:, None]
    s = nxt[T]
    if retraso:
        s = np.where(s < n, s + retraso, n)
    if tope is not None:
        s = np.minimum(s, tope)
    s = np.minimum(s, Fc)
    invertida = s < Fc
    w_dca = np.sum(p[Fc] / p[T], axis=1)
    terminos = np.where(invertida, (g[s] / g[T]) * (p[Fc] / p[s]), g[Fc] / g[T])
    w_caidas = np.sum(terminos, axis=1)
    return {"w_dca": w_dca, "w_caidas": w_caidas, "exceso": w_caidas / w_dca - 1,
            "pct_sin_invertir": np.mean(~invertida, axis=1)}


def resumen_rapido(exceso: np.ndarray) -> dict:
    """Como analisis.resumen, sin fechas: empates (exceso == 0) aparte; el resto sin empates."""
    exceso = np.asarray(exceso, dtype=float)
    sin = exceso[exceso != 0]
    if len(sin) == 0:
        return {"n_ventanas": len(exceso), "n_empates": len(exceso), "pct_gana": np.nan,
                "mediana": np.nan, "media": np.nan, "p5": np.nan, "p95": np.nan}
    return {"n_ventanas": len(exceso), "n_empates": int(len(exceso) - len(sin)),
            "pct_gana": int((sin > 0).sum()) / len(sin), "mediana": float(np.median(sin)),
            "media": float(np.mean(sin)), "p5": float(np.quantile(sin, 0.05)),
            "p95": float(np.quantile(sin, 0.95))}


def caso(precios: pd.Series, efectivo: pd.Series | None, umbral: float = UMBRAL, anos: int = ANOS,
         senal: pd.Series | None = None, **kw) -> dict:
    """Resumen de una variante con la regla del caso principal (señal propia si se pasa)."""
    T, F, _ = matriz_ventanas(precios, anos)
    s = senal_caida(precios, umbral) if senal is None else senal
    r = simular_matriz(precios.to_numpy(float), None if efectivo is None else efectivo.to_numpy(float),
                       siguiente_senal(s.to_numpy(bool)), T, F, **kw)
    res = resumen_rapido(r["exceso"])
    res["zona"] = zona(res["pct_gana"], res["mediana"]) if res["n_empates"] < res["n_ventanas"] else "sin datos"
    return res


# --- A. Placebo ---------------------------------------------------------------------------

def placebo(precios: pd.Series, efectivo: pd.Series, reps: int, rng: np.random.Generator,
            umbral: float = UMBRAL, anos: int = ANOS) -> tuple[dict, pd.DataFrame]:
    """La señal real frente a la misma señal desplazada en círculo k sesiones (k al azar entre
    252 y n − 252). Conserva cuántas sesiones hay en caída y cuánto duran los episodios, pero
    rompe su relación con el mercado: la "caída" del placebo ya no coincide con precios bajos.

    Límite de la costura: al desplazar en círculo, el final de la serie pasa al principio. Un
    episodio que cruza la costura queda partido en dos (uno al final y otro al principio), así que
    el placebo tiene a veces un episodio más y más corto. Con k >= 252 la costura nunca cae en
    el primer ni en el último año de la serie. No usa información futura: solo cambia qué días
    tienen señal.

    Devuelve (real, repeticiones): mediana, media y % en que gana, sin empates.
    """
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    T, F, _ = matriz_ventanas(precios, anos)
    senal = senal_caida(precios, umbral).to_numpy(bool)
    n = len(p)
    real = resumen_rapido(simular_matriz(p, g, siguiente_senal(senal), T, F)["exceso"])
    filas = []
    for k in rng.integers(252, n - 252, size=reps, endpoint=True):
        r = resumen_rapido(simular_matriz(p, g, siguiente_senal(np.roll(senal, k)), T, F)["exceso"])
        filas.append({"k": int(k), "mediana": r["mediana"], "media": r["media"], "pct_gana": r["pct_gana"],
                      "n_empates": r["n_empates"]})
    return real, pd.DataFrame(filas)


def percentil(valor: float, distribucion: np.ndarray) -> float:
    """% de la distribución con un valor menor o igual que `valor` (no es un p-valor)."""
    d = np.asarray(distribucion, dtype=float)
    d = d[~np.isnan(d)]
    return float(np.mean(d <= valor))


# --- B. Bootstrap estacionario -------------------------------------------------------------

def indices_bootstrap(n_origen: int, n: int, bloque_medio: float, rng: np.random.Generator) -> np.ndarray:
    """Índices de un bootstrap estacionario (Politis y Romano, 1994), circular.

    Cada posición empieza un bloque nuevo con probabilidad 1 / bloque_medio (la primera siempre),
    en un punto al azar; si no, sigue con la sesión siguiente del bloque. Los bloques tienen
    longitud geométrica de media `bloque_medio`.
    """
    nuevo = rng.random(n) < 1 / bloque_medio
    nuevo[0] = True
    bloque = np.cumsum(nuevo) - 1
    inicio_bloque = np.flatnonzero(nuevo)
    desplazamiento = np.arange(n) - inicio_bloque[bloque]
    origen = rng.integers(0, n_origen, size=len(inicio_bloque))
    return (origen[bloque] + desplazamiento) % n_origen


def bootstrap(precios: pd.Series, efectivo: pd.Series, reps: int, bloque_medio: float,
              rng: np.random.Generator, umbral: float = UMBRAL, anos: int = ANOS) -> pd.DataFrame:
    """Historias inventadas con las mismas parejas diarias (r_mercado, r_efectivo) que la real,
    remuestreadas juntas en bloques, con la misma longitud y el mismo calendario. En cada una se
    recalculan la señal y el caso principal.

    Lo que destruye: cualquier dependencia más larga que los bloques. Con bloques de un año
    desaparecen las tendencias de varios años, la vuelta a la media de largo plazo y los
    regímenes de tipos de interés (las décadas de letras altas y bajas se mezclan); con bloques
    de cinco años se conservan en parte. Rangos descriptivos, no p-valores.
    """
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    r_m, r_e = p[1:] / p[:-1] - 1, g[1:] / g[:-1] - 1
    T, F, _ = matriz_ventanas(precios, anos)
    filas = []
    for _ in range(reps):
        i = indices_bootstrap(len(r_m), len(p) - 1, bloque_medio, rng)
        p_h = np.concatenate([[1.0], np.cumprod(1 + r_m[i])])
        g_h = np.concatenate([[1.0], np.cumprod(1 + r_e[i])])
        senal = senal_caida(pd.Series(p_h, index=precios.index), umbral).to_numpy(bool)
        r = resumen_rapido(simular_matriz(p_h, g_h, siguiente_senal(senal), T, F)["exceso"])
        filas.append({"pct_gana": r["pct_gana"], "mediana": r["mediana"], "n_empates": r["n_empates"],
                      "zona": zona(r["pct_gana"], r["mediana"])})
    return pd.DataFrame(filas)


def resumen_bootstrap(df: pd.DataFrame) -> dict:
    """p5, p50 y p95 del % en que gana y de la mediana, y % de historias en zona mito y cierto."""
    q = lambda col, x: float(np.nanquantile(df[col], x))  # noqa: E731
    return {"historias": len(df), "pct_gana_p5": q("pct_gana", 0.05), "pct_gana_p50": q("pct_gana", 0.5),
            "pct_gana_p95": q("pct_gana", 0.95), "mediana_p5": q("mediana", 0.05),
            "mediana_p50": q("mediana", 0.5), "mediana_p95": q("mediana", 0.95),
            "pct_mito": float((df["zona"] == "mito").mean()), "pct_cierto": float((df["zona"] == "cierto").mean())}


# --- D. Superficie de parámetros -------------------------------------------------------------

def superficie(precios: pd.Series, efectivo: pd.Series, umbrales, anos_lista) -> pd.DataFrame:
    """Una fila por (caída, años, efectivo): % en que gana, mediana, p5, p95 y zona."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    filas = []
    matrices = {a: matriz_ventanas(precios, a)[:2] for a in anos_lista}
    for u in umbrales:
        nxt = siguiente_senal(senal_caida(precios, u).to_numpy(bool))
        for a in anos_lista:
            T, F = matrices[a]
            for ef, gg in (("remunerado", g), ("0%", None)):
                r = resumen_rapido(simular_matriz(p, gg, nxt, T, F)["exceso"])
                filas.append({"umbral": u, "anos": a, "efectivo": ef, **r, "zona": zona(r["pct_gana"], r["mediana"])})
    return pd.DataFrame(filas)


# --- E. Elegir con el pasado ---------------------------------------------------------------

def elegir_con_pasado(precios: pd.Series, efectivo: pd.Series, umbrales, corte: pd.Timestamp = CORTE,
                      anos: int = ANOS) -> pd.DataFrame:
    """Elige la caída con mayor mediana del exceso en las ventanas que ACABAN antes de `corte` y la
    evalúa, junto al 10 %, en las que EMPIEZAN desde `corte`. Las señales solo usan el pasado de
    cada día, así que elegir con las primeras ventanas no mira las segundas (no se solapan)."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    T, F, inicios = matriz_ventanas(precios, anos)
    fines = precios.index[F]
    antes, despues = fines < corte, inicios >= corte
    excesos = {u: simular_matriz(p, g, siguiente_senal(senal_caida(precios, u).to_numpy(bool)), T, F)["exceso"]
               for u in sorted(set(umbrales) | {UMBRAL})}
    medianas_antes = {u: resumen_rapido(excesos[u][antes])["mediana"] for u in umbrales}
    elegido = max(medianas_antes, key=medianas_antes.get)
    filas = []
    for etiqueta, u in (("elegido con el pasado", elegido), ("10 % fijo", UMBRAL)):
        for tramo, sel in (("acaban antes de 1976", antes), ("empiezan desde 1976", despues)):
            r = resumen_rapido(excesos[u][sel])
            filas.append({"regla": etiqueta, "umbral": u, "tramo": tramo, **r, "zona": zona(r["pct_gana"], r["mediana"])})
    return pd.DataFrame(filas)


# --- F. Espera con tope ----------------------------------------------------------------------

def posiciones_tope(precios: pd.Series, T: np.ndarray, meses: int) -> np.ndarray:
    """Para cada aportación, la primera sesión >= su fecha + `meses` meses naturales (len si no hay)."""
    idx = precios.index
    fechas = idx[T.ravel()]
    return idx.searchsorted(fechas + pd.DateOffset(months=meses)).reshape(T.shape)


def espera_con_tope(precios: pd.Series, efectivo: pd.Series, meses_lista, por_tramos: bool,
                    corte: pd.Timestamp = CORTE, anos: int = ANOS) -> pd.DataFrame:
    """Comprar en la caída del 10 % o a los M meses, lo que llegue antes. Sin información futura:
    el tope solo depende de la fecha de la aportación."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    T, F, inicios = matriz_ventanas(precios, anos)
    nxt = siguiente_senal(senal_caida(precios, UMBRAL).to_numpy(bool))
    tramos = {"todas": np.ones(len(F), dtype=bool)}
    if por_tramos:
        tramos |= {"acaban antes de 1976": precios.index[F] < corte, "empiezan desde 1976": inicios >= corte}
    filas = []
    for m in [None, *meses_lista]:
        tope = None if m is None else posiciones_tope(precios, T, m)
        ex = simular_matriz(p, g, nxt, T, F, tope=tope)["exceso"]
        for tramo, sel in tramos.items():
            r = resumen_rapido(ex[sel])
            filas.append({"tope_meses": "sin tope" if m is None else m, "tramo": tramo, **r,
                          "zona": zona(r["pct_gana"], r["mediana"])})
    return pd.DataFrame(filas)


# --- G. Otras definiciones de la señal -------------------------------------------------------

def senal_maximo_movil(precios: pd.Series, umbral: float, sesiones: int = 252) -> pd.Series:
    """Como senal_caida, pero contra el máximo de las últimas `sesiones` sesiones hasta la víspera
    (mientras no hay tantas, con las que haya). Sin información futura."""
    p = precios.astype(float)
    vispera = p.shift(1)
    maximo = p.rolling(sesiones, min_periods=1).max().shift(1)
    senal = vispera <= maximo * (1 - umbral) * (1 + TOLERANCIA)
    senal.iloc[0] = False
    return senal.astype(bool)


def senal_otra_serie(calendario: pd.DatetimeIndex, otra: pd.Series, umbral: float) -> pd.Series:
    """Señal en el calendario de la estrategia medida con otra serie (p. ej. ^GSPC sin dividendos).

    Para cada sesión d del calendario se usa el último cierre de `otra` ANTERIOR a d (estrictamente)
    y su máximo hasta ese cierre: la señal es True si ese cierre está un `umbral` o más por debajo.
    Así nunca se usa un cierre del mismo día ni posterior. Los sábados en que abría Nueva York (hasta
    1952) no están en ^GSPC: esa sesión usa el cierre del viernes. Si no hay ningún cierre anterior,
    False.
    """
    o = otra.dropna().astype(float).sort_index()
    caida = o / o.cummax() - 1
    pos = o.index.searchsorted(calendario, side="left") - 1  # último cierre con fecha < d
    valida = pos >= 0
    out = np.zeros(len(calendario), dtype=bool)
    # Misma comparación que senal_caida: P <= max·(1 − u)·(1 + tol)  <=>  P/max − 1 <= (1 − u)(1 + tol) − 1
    umbral_rel = (1 - umbral) * (1 + TOLERANCIA) - 1
    out[valida] = caida.to_numpy()[pos[valida]] <= umbral_rel
    return pd.Series(out, index=calendario)


# --- H. ¿Cuándo gana esperar? ---------------------------------------------------------------

def prima_por_ventana(precios: pd.Series, efectivo: pd.Series, anos: int = ANOS) -> pd.DataFrame:
    """Prima anualizada de la bolsa sobre el efectivo en cada ventana, de la primera aportación a
    fin: (P_fin/P_ini)^(365,25/días) / (G_fin/G_ini)^(365,25/días) − 1. USA EL FUTURO a propósito
    (toda la ventana): explica a posteriori, no sirve como señal."""
    T, F, inicios = matriz_ventanas(precios, anos)
    i0 = T[:, 0]
    dias = (precios.index[F] - precios.index[i0]).days.to_numpy()
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    bolsa = (p[F] / p[i0]) ** (365.25 / dias)
    caja = (g[F] / g[i0]) ** (365.25 / dias)
    return pd.DataFrame({"inicio": inicios, "prima": bolsa / caja - 1})


def explicar_por_prima(prima: pd.Series, exceso: pd.Series, quintiles: int = 5) -> tuple[float, pd.DataFrame]:
    """Spearman entre prima y exceso, y % en que gana y mediana por quintil de la prima (sin empates)."""
    sin = exceso != 0
    x, y = prima[sin].to_numpy(), exceso[sin].to_numpy()
    rho = float(spearmanr(x, y).statistic)
    q = pd.qcut(x, quintiles, labels=[f"Q{i + 1}" for i in range(quintiles)])
    filas = []
    for etiqueta in q.categories:
        sel = np.asarray(q == etiqueta)
        filas.append({"quintil": etiqueta, "n": int(sel.sum()), "prima_min": x[sel].min(), "prima_max": x[sel].max(),
                      "pct_gana": float((y[sel] > 0).mean()), "mediana": float(np.median(y[sel]))})
    return rho, pd.DataFrame(filas)


# --- I. Paradoja de la otra mitad -------------------------------------------------------------

def paradoja(precios: pd.Series, umbral: float = UMBRAL) -> tuple[pd.DataFrame, dict]:
    """tabla_paradoja con r12 (USA EL FUTURO a propósito) y la señal de la caída del 10 %."""
    return tabla_paradoja(r12(precios), senal_caida(precios, umbral))


def tabla_paradoja(r: pd.Series, senal: pd.Series) -> tuple[pd.DataFrame, dict]:
    """r12 tras sesiones con y sin señal por década, y tres formas de agregar.

    Década comparable: tiene sesiones con señal y sin señal con r12.
    Devuelve la tabla por década y un dict con: décadas comparables, en cuántas gana la mediana (y
    la media) con señal, total con y sin los años 30, y la media con el mismo peso por década
    comparable (de las medias y de las medianas).
    """
    ok = r.notna()
    decada = (r.index.year // 10) * 10
    filas = []
    for d in sorted(set(decada)):
        sel = (decada == d) & ok
        con, sin = r[sel & senal], r[sel & ~senal]
        filas.append({"decada": f"{d}s", "sesiones_con_senal": len(con), "sesiones_sin_senal": len(sin),
                      "pct_de_las_sesiones_con_senal": np.nan,
                      "media_con": con.mean(), "media_sin": sin.mean(),
                      "mediana_con": con.median(), "mediana_sin": sin.median()})
    t = pd.DataFrame(filas).set_index("decada")
    t["pct_de_las_sesiones_con_senal"] = t["sesiones_con_senal"] / t["sesiones_con_senal"].sum()
    comparables = t[(t["sesiones_con_senal"] > 0) & (t["sesiones_sin_senal"] > 0)]
    sin30 = ok & (decada != 1930)
    res = {
        "decadas_comparables": len(comparables),
        "gana_mediana_con_senal": int((comparables["mediana_con"] > comparables["mediana_sin"]).sum()),
        "gana_media_con_senal": int((comparables["media_con"] > comparables["media_sin"]).sum()),
        "total_media_con": r[ok & senal].mean(), "total_media_sin": r[ok & ~senal].mean(),
        "total_mediana_con": r[ok & senal].median(), "total_mediana_sin": r[ok & ~senal].median(),
        "sin30_media_con": r[sin30 & senal].mean(), "sin30_media_sin": r[sin30 & ~senal].mean(),
        "sin30_mediana_con": r[sin30 & senal].median(), "sin30_mediana_sin": r[sin30 & ~senal].median(),
        "igual_peso_media_con": comparables["media_con"].mean(), "igual_peso_media_sin": comparables["media_sin"].mean(),
        "igual_peso_mediana_con": comparables["mediana_con"].mean(),
        "igual_peso_mediana_sin": comparables["mediana_sin"].mean(),
    }
    return t, res


# --- Asimetría del caso principal (descriptivo, para el informe) ------------------------------

def asimetria(inicios: pd.DatetimeIndex, exceso: np.ndarray, perdida: float = -0.10,
              excluir: tuple[int, int] = (1983, 1997)) -> dict:
    """Cuántas ventanas pierden más de `perdida`, entre qué años empiezan, y el resumen sin las
    que empiezan en los años `excluir` (ambos incluidos). Descriptivo: se eligió viendo el resultado."""
    exceso = np.asarray(exceso, dtype=float)
    anos = np.asarray(inicios.year)
    grandes = exceso < perdida
    fuera = (anos >= excluir[0]) & (anos <= excluir[1])
    sin = resumen_rapido(exceso[~fuera])
    return {"n_pierden_mas": int(grandes.sum()),
            "ano_min": int(anos[grandes].min()) if grandes.any() else None,
            "ano_max": int(anos[grandes].max()) if grandes.any() else None,
            "n_sin_tramo": sin["n_ventanas"], "pct_gana_sin_tramo": sin["pct_gana"],
            "mediana_sin_tramo": sin["mediana"]}


# --- Ejecución -----------------------------------------------------------------------------------

def _rng(i: int) -> np.random.Generator:
    """Un generador propio por análisis: cambiar uno no cambia los números de los demás."""
    return np.random.default_rng([SEMILLA, i])


def cargar_region(region: str, fin: str = FECHA_FIN_EEUU) -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de una región de French (USD, con dividendos; letra de EE. UU.)."""
    from inversion_lab.data import load_french_daily
    d = load_french_daily(region=region)
    precios = cortar(d["tr_mkt"], fin, f"French ({region})").rename(region)
    return precios, d["cash"].loc[precios.index].rename(f"efectivo_{region}")


def _guardar(df: pd.DataFrame, nombre: str, escribir: bool) -> None:
    if escribir:
        df.to_csv(RESULTADOS / f"robustez_{nombre}.csv", index=False, float_format="%.6f")


def _fmt(df: pd.DataFrame) -> str:
    f = {c: "{:.1%}".format for c in df.columns if c.startswith("pct")}
    f |= {c: "{:+.2%}".format for c in df.columns
          if c in ("mediana", "media", "p5", "p95") or c.startswith(("mediana_", "media_", "prima_", "total_",
                                                                     "sin30_", "igual_peso_"))}
    return df.to_string(index=False, formatters=f)


def main(reps_placebo: int = 2000, reps_bootstrap: int = 1000, escribir: bool = True) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.perf_counter()
    RESULTADOS.mkdir(exist_ok=True)
    series = {"EE. UU.": cargar_eeuu(), "World": cargar_world()}
    print("# Análisis EXPLORATORIOS (definidos después de ver el resultado; no deciden el veredicto)\n")

    # Asimetría y prima (descriptivos del caso principal)
    filas, filas_q, filas_rho = [], [], []
    for nombre, (p, g) in series.items():
        T, F, inicios = matriz_ventanas(p, ANOS)
        ex = simular_matriz(p.to_numpy(float), g.to_numpy(float),
                            siguiente_senal(senal_caida(p, UMBRAL).to_numpy(bool)), T, F)["exceso"]
        filas.append({"serie": nombre, **asimetria(inicios, ex)})
        prima = prima_por_ventana(p, g)
        rho, q = explicar_por_prima(prima["prima"], pd.Series(ex))
        filas_rho.append({"serie": nombre, "spearman": rho})
        filas_q.append(q.assign(serie=nombre))
    asim = pd.DataFrame(filas)
    print("## Asimetría (descriptivo): ventanas que pierden más de un 10 % y resumen sin inicios 1983–1997")
    print(_fmt(asim), "\n")
    _guardar(asim, "asimetria", escribir)
    h = pd.concat(filas_q)[["serie", "quintil", "n", "prima_min", "prima_max", "pct_gana", "mediana"]]
    print("## H. Exceso frente a la prima anualizada de la bolsa sobre el efectivo (USA EL FUTURO)")
    print(_fmt(pd.DataFrame(filas_rho)))
    print(_fmt(h), "\n")
    _guardar(h.merge(pd.DataFrame(filas_rho), on="serie"), "prima", escribir)

    # A. Placebo
    filas, reps_todas = [], []
    for i, (nombre, (p, g)) in enumerate(series.items()):
        real, reps = placebo(p, g, reps_placebo, _rng(10 + i))
        reps_todas.append(reps.assign(serie=nombre))
        for m in ("mediana", "media", "pct_gana"):
            d = reps[m].to_numpy()
            filas.append({"serie": nombre, "metrica": m, "real": real[m], "placebo_p5": np.nanquantile(d, 0.05),
                          "placebo_p50": np.nanquantile(d, 0.5), "placebo_p95": np.nanquantile(d, 0.95),
                          "pct_placebo_menor_o_igual": percentil(real[m], d), "repeticiones": len(d)})
    a = pd.DataFrame(filas)
    print(f"## A. Placebo: señal desplazada en círculo ({reps_placebo} repeticiones por serie)")
    print(a.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")
    _guardar(a, "placebo", escribir)
    _guardar(pd.concat(reps_todas), "placebo_repeticiones", escribir)

    # B. Bootstrap
    filas = []
    for i, (nombre, (p, g)) in enumerate(series.items()):
        for j, bloque in enumerate((252, 1260)):
            df = bootstrap(p, g, reps_bootstrap, bloque, _rng(20 + 2 * i + j))
            filas.append({"serie": nombre, "bloque_medio": bloque, **resumen_bootstrap(df)})
    b = pd.DataFrame(filas)
    print(f"## B. Bootstrap estacionario ({reps_bootstrap} historias por serie y bloque)")
    print(_fmt(b), "\n")
    _guardar(b, "bootstrap", escribir)

    # C. Otros mercados (y EE. UU. en el mismo periodo, como referencia)
    filas = []
    p_us, g_us = series["EE. UU."]
    desde = None
    for region, nombre in (("japan", "Japón"), ("europe", "Europa"), ("asia_pacific_ex_japan", "Asia-Pacífico sin Japón")):
        p, g = cargar_region(region)
        desde = p.index[0]
        filas.append({"mercado": nombre, "desde": p.index[0].date(), "hasta": p.index[-1].date(),
                      **caso(p, g)})
    p_mp = p_us[p_us.index >= desde]
    filas.append({"mercado": "EE. UU. mismo periodo", "desde": p_mp.index[0].date(), "hasta": p_mp.index[-1].date(),
                  **caso(p_mp, g_us.loc[p_mp.index])})
    c = pd.DataFrame(filas)
    print("## C. Otros mercados de French (USD, con dividendos, letra de EE. UU.)")
    print(_fmt(c), "\n")
    _guardar(c, "mercados", escribir)

    # D. Superficie
    umbrales = [round(u / 100, 2) for u in range(1, 41)]
    d_us = superficie(p_us, g_us, umbrales, [5, 10, 15, 20, 30]).assign(serie="EE. UU.")
    d_w = superficie(*series["World"], umbrales, [5, 10]).assign(serie="World")
    d = pd.concat([d_us, d_w])
    print("## D. Superficie: combinaciones por zona")
    print(d.groupby(["serie", "anos", "efectivo"])["zona"].value_counts().unstack(fill_value=0).to_string())
    print(d.groupby("serie")["zona"].value_counts().unstack(fill_value=0).to_string(), "\n")
    _guardar(d, "superficie", escribir)

    # E. Elegir con el pasado
    e = elegir_con_pasado(p_us, g_us, umbrales)
    print("## E. Caída elegida con las ventanas de EE. UU. que acaban antes de 1976")
    print(_fmt(e), "\n")
    _guardar(e, "elegir_con_pasado", escribir)

    # F. Espera con tope
    f = pd.concat([espera_con_tope(p_us, g_us, [3, 6, 12, 24], por_tramos=True).assign(serie="EE. UU."),
                   espera_con_tope(*series["World"], [3, 6, 12, 24], por_tramos=False).assign(serie="World")])
    print("## F. Espera con tope de M meses (la idea nace de haber visto el resultado)")
    print(_fmt(f), "\n")
    _guardar(f, "espera_con_tope", escribir)

    # G. Otras definiciones de la señal
    filas = []
    for nombre, (p, g) in series.items():
        filas.append({"serie": nombre, "variante": "caso principal", **caso(p, g)})
        filas.append({"serie": nombre, "variante": "máximo de 252 sesiones",
                      **caso(p, g, senal=senal_maximo_movil(p, UMBRAL))})
        for r in (1, 5):
            filas.append({"serie": nombre, "variante": f"compra {r} sesión(es) tarde", **caso(p, g, retraso=r)})
    from inversion_lab.data import get_series
    gspc, fuente = get_series("^GSPC", start="1928-01-01")
    p28 = p_us[p_us.index >= pd.Timestamp("1928-01-01")]
    g28 = g_us.loc[p28.index]
    filas.append({"serie": "EE. UU. desde 1928", "variante": "caída de French (con dividendos)", **caso(p28, g28)})
    filas.append({"serie": "EE. UU. desde 1928", "variante": f"caída de ^GSPC sin dividendos ({fuente})",
                  **caso(p28, g28, senal=senal_otra_serie(p28.index, gspc, UMBRAL))})
    g_ = pd.DataFrame(filas)
    print("## G. Otras definiciones de la señal")
    print(_fmt(g_), "\n")
    _guardar(g_, "senales", escribir)
    s_fr = senal_caida(p28, UMBRAL)
    s_sp = senal_otra_serie(p28.index, gspc, UMBRAL)
    print(f"   Sesiones con señal desde 1928: French {s_fr.mean():.1%}, ^GSPC {s_sp.mean():.1%}; "
          f"coinciden {np.mean(s_fr.to_numpy() == s_sp.to_numpy()):.1%}\n")

    # I. Paradoja
    t, res = paradoja(p_us)
    print("## I. Paradoja de la otra mitad, EE. UU. (r12 USA EL FUTURO)")
    print(t.to_string(float_format=lambda x: f"{x:.4f}"))
    print(pd.Series(res).to_string(), "\n")
    _guardar(t.reset_index(), "paradoja_decadas", escribir)
    _guardar(pd.DataFrame([res]), "paradoja", escribir)

    print(f"Tiempo: {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    if "--rapido" in sys.argv:  # prueba con pocas repeticiones; no escribe resultados
        main(reps_placebo=20, reps_bootstrap=10, escribir=False)
    else:
        main()
