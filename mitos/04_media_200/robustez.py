"""Mito 04: análisis EXPLORATORIOS de robustez.

Todo lo de este archivo se definió el 27 dic 2026, DESPUÉS de ver el resultado principal y la
sensibilidad, y antes de calcularlo (informe.md, final de la sección 2). No decide el veredicto,
que ya fijó la regla pre-registrada (Depende). Se publica salga lo que salga.

A. Placebo: la señal desplazada en círculo.
B. Bootstrap estacionario por bloques de (rentabilidad del mercado, del efectivo).
C. Otros mercados de French: Japón, Europa y Asia-Pacífico sin Japón.
D. Superficie: media de 20 a 400 sesiones × años.
E. Elegir la media con el pasado (ventanas que acaban antes de 1976) y evaluarla después.
F. Banda del 1, 2 y 3 % alrededor de la media.
G. Dependencia de las crisis: sin 1929–32, sin 2008 y por década de inicio.
H. Antes y después de publicarse Faber (2007).

Salvo que se diga otra cosa: media de 200, revisión diaria, coste del 0,10 %, efectivo remunerado,
ventanas de 10 años con al menos 300 sesiones anteriores. Todo usa analisis.simular.
Uso (desde la raíz del repo): python mitos/04_media_200/robustez.py
"""

import sys
import time

import numpy as np
import pandas as pd

from inversion_lab.data import cut_series, load_french_daily
from inversion_lab.resampling import percentile_leq as percentil
from inversion_lab.resampling import stationary_bootstrap_indices as indices_bootstrap

from analisis import (
    ANOS,
    CRISIS,
    FECHA_FIN_EEUU,
    MEDIA,
    RESULTADOS,
    analizar,
    cargar_eeuu,
    cargar_world,
    deseada,
    pierde_dinero,
    posicion,
    protege,
    resumen,
    veredicto,
    ventanas,
    zona_dinero,
)

SEMILLA = 20261227
METRICAS = ("pct_gana", "mediana", "pct_protege", "mediana_mejora")
MEDIAS_D = tuple(range(20, 401, 10))
PREVIAS_D = 400          # D y E: mismas ventanas para todas las medias
CORTE_E = pd.Timestamp("1976-01-01")
CORTE_H = pd.Timestamp("2007-01-01")
BANDAS = (0.0, 0.01, 0.02, 0.03)
REGIONES = (("japan", "Japón"), ("europe", "Europa"), ("asia_pacific_ex_japan", "Asia-Pacífico sin Japón"))


def resumen_corto(df: pd.DataFrame, anos: int = ANOS) -> dict:
    """Lo que hace falta para la regla, más tiempo fuera y operaciones; vacío si no hay ventanas."""
    if len(df) == 0:
        return {"n_ventanas": 0, "n_empates": 0, **{m: np.nan for m in METRICAS}, "mediana_fuera": np.nan,
                "mediana_operaciones_ano": np.nan, "zona": "sin datos", "protege": False}
    r = resumen(df, anos)
    sin_datos = r["n_empates"] == r["n_ventanas"]
    return {"n_ventanas": r["n_ventanas"], "n_empates": r["n_empates"], **{m: r[m] for m in METRICAS},
            "mediana_fuera": r["mediana_fuera"], "mediana_operaciones_ano": r["mediana_operaciones_ano"],
            "zona": "sin datos" if sin_datos else zona_dinero(r), "protege": bool(protege(r))}


def _rng(i: int) -> np.random.Generator:
    """Un generador propio por análisis: cambiar uno no cambia los números de los demás."""
    return np.random.default_rng([SEMILLA, i])


# --- A. Placebo ---------------------------------------------------------------------------------

def desplazar(d: np.ndarray, k: int) -> np.ndarray:
    """D desplazada en círculo k sesiones dentro del tramo en que hay media (los NaN del principio
    se quedan). Conserva el número de sesiones fuera y la duración de las salidas, salvo la que
    cruce la costura, que queda partida en dos."""
    d = np.asarray(d, dtype=float)
    ok = ~np.isnan(d)
    a = int(np.argmax(ok))
    if not ok[a:].all():
        raise ValueError("D tiene huecos dentro del tramo con media")
    out = d.copy()
    out[a:] = np.roll(d[a:], k)
    return out


def placebo(precios: pd.Series, efectivo: pd.Series, reps: int, rng: np.random.Generator,
            n: int = MEDIA) -> tuple[dict, pd.DataFrame]:
    """Señal real frente a la misma señal desplazada k sesiones (k al azar entre 252 y m − 252,
    con m las sesiones con media). Mismo desfase de un día, mismas ventanas y mismo coste."""
    d = deseada(precios, n)
    v = ventanas(precios)
    real = resumen_corto(analizar(precios, efectivo, posicion(precios, n, d=d), v=v))
    m = int((~np.isnan(d)).sum())
    filas = []
    for k in rng.integers(252, m - 252, size=reps, endpoint=True):
        r = resumen_corto(analizar(precios, efectivo, posicion(precios, n, d=desplazar(d, int(k))), v=v))
        filas.append({"k": int(k), **{c: r[c] for c in (*METRICAS, "mediana_fuera", "n_empates")}})
    return real, pd.DataFrame(filas)


def tabla_placebo(nombre: str, real: dict, reps: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for c in (*METRICAS, "mediana_fuera"):
        d = reps[c].to_numpy(float)
        filas.append({"serie": nombre, "metrica": c, "real": real[c], "placebo_p5": np.nanquantile(d, 0.05),
                      "placebo_p50": np.nanquantile(d, 0.5), "placebo_p95": np.nanquantile(d, 0.95),
                      "pct_placebo_menor_o_igual": percentil(real[c], d), "repeticiones": len(d)})
    return pd.DataFrame(filas)


# --- B. Bootstrap estacionario -----------------------------------------------------------------

def historia(precios: pd.Series, efectivo: pd.Series, i: np.ndarray) -> tuple[pd.Series, pd.Series]:
    """Índices de mercado y efectivo rehechos con las parejas diarias de rentabilidad i (juntas),
    con el calendario original."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    r_m, r_e = p[1:] / p[:-1], g[1:] / g[:-1]
    p_h = np.concatenate([[1.0], np.cumprod(r_m[i])])
    g_h = np.concatenate([[1.0], np.cumprod(r_e[i])])
    return pd.Series(p_h, index=precios.index), pd.Series(g_h, index=precios.index)


def bootstrap(precios: pd.Series, efectivo: pd.Series, reps: int, bloque_medio: float,
              rng: np.random.Generator) -> pd.DataFrame:
    """Historias inventadas con las mismas parejas diarias (mercado, efectivo) remuestreadas en
    bloques. En cada una se recalculan la media, la señal y el caso principal. Destruye cualquier
    dependencia más larga que los bloques (tendencias de varios años, regímenes de tipos)."""
    v = ventanas(precios)
    n_r = len(precios) - 1
    filas = []
    for _ in range(reps):
        p_h, g_h = historia(precios, efectivo, indices_bootstrap(n_r, n_r, bloque_medio, rng))
        r = resumen_corto(analizar(p_h, g_h, posicion(p_h, MEDIA), v=v))
        filas.append({c: r[c] for c in (*METRICAS, "n_empates", "zona", "protege")})
    return pd.DataFrame(filas)


def resumen_bootstrap(df: pd.DataFrame) -> dict:
    out = {"historias": len(df)}
    for c in METRICAS:
        for q in (0.05, 0.5, 0.95):
            out[f"{c}_p{int(q * 100)}"] = float(np.nanquantile(df[c], q))
    out |= {"pct_historias_gana": float((df["zona"] == "gana").mean()),
            "pct_historias_pierde": float((df["zona"] == "pierde").mean()),
            "pct_historias_protege": float(df["protege"].mean()),
            "pct_historias_pierde_y_protege": float(((df["zona"] == "pierde") & df["protege"]).mean())}
    return out


# --- C. Otros mercados ----------------------------------------------------------------------------

def cargar_region(region: str, fin: str = FECHA_FIN_EEUU) -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de una región de French (USD, con dividendos; letra de EE. UU.).
    Mismo envoltorio que en el Mito 03, sobre funciones del motor."""
    d = load_french_daily(region=region)
    precios = cut_series(d["tr_mkt"], fin, f"French ({region})").rename(region)
    return precios, d["cash"].loc[precios.index].rename(f"efectivo_{region}")


def caso_solo(r: dict) -> str:
    """Qué diría la regla si esta fuera la única serie (las dos series iguales)."""
    return veredicto(r, r)


# --- D y E. Superficie y elegir con el pasado -------------------------------------------------------

def por_ventana(precios: pd.Series, efectivo: pd.Series, medias, anos: int,
                previas: int = PREVIAS_D) -> dict[int, pd.DataFrame]:
    """analizar() de cada media en las mismas ventanas (con `previas` sesiones anteriores)."""
    v = ventanas(precios, anos, previas)
    return {n: analizar(precios, efectivo, posicion(precios, n), anos, v=v) for n in medias}


def superficie(dfs: dict[int, pd.DataFrame], anos: int) -> pd.DataFrame:
    filas = [{"media": n, "anos": anos, **resumen_corto(df, anos)} for n, df in dfs.items()]
    t = pd.DataFrame(filas)
    t["puesto_mediana"] = t["mediana"].rank(ascending=False, method="min").astype(int)
    t["puesto_pct_gana"] = t["pct_gana"].rank(ascending=False, method="min").astype(int)
    return t


def elegir_con_pasado(dfs: dict[int, pd.DataFrame], corte: pd.Timestamp = CORTE_E,
                      comparar: int = MEDIA) -> pd.DataFrame:
    """Elige la media con mayor mediana del exceso en las ventanas que acaban antes de `corte`
    (empates de mediana: la más corta) y la evalúa en las que empiezan desde `corte`, junto a
    `comparar`."""
    pasado = {n: resumen_corto(df[df["fin"] < corte]) for n, df in dfs.items()}
    validas = {n: r["mediana"] for n, r in pasado.items() if not np.isnan(r["mediana"])}
    elegida = max(validas, key=lambda n: (validas[n], -n))
    filas = []
    for papel, n in (("elegida con el pasado", elegida), (f"media de {comparar}", comparar)):
        for tramo, df in (("antes (fin < corte)", dfs[n][dfs[n]["fin"] < corte]),
                          ("después (inicio >= corte)", dfs[n][dfs[n]["inicio"] >= corte])):
            filas.append({"papel": papel, "media": n, "tramo": tramo, **resumen_corto(df)})
    return pd.DataFrame(filas)


# --- F. Banda ---------------------------------------------------------------------------------------

def deseada_banda(precios: pd.Series, n: int, b: float) -> np.ndarray:
    """Con banda b: dentro → fuera si cierre < media · (1 − b); fuera → dentro si cierre >=
    media · (1 + b); si no, sigue igual. El primer día con media usa la regla sin banda. Solo usa
    cierres hasta x. Con b = 0 es analisis.deseada."""
    p = precios.astype(float)
    m = p.rolling(n, min_periods=n).mean().to_numpy()
    v = p.to_numpy()
    d = np.full(len(v), np.nan)
    estado = np.nan
    for x in range(len(v)):
        if np.isnan(m[x]):
            continue
        if np.isnan(estado):
            estado = 1.0 if v[x] >= m[x] else 0.0
        elif estado == 1.0 and v[x] < m[x] * (1 - b):
            estado = 0.0
        elif estado == 0.0 and v[x] >= m[x] * (1 + b):
            estado = 1.0
        d[x] = estado
    return d


# --- G y H. Subconjuntos de ventanas -------------------------------------------------------------------

def se_solapa(df: pd.DataFrame, desde: str, hasta: str) -> pd.Series:
    """True si la ventana [inicio, fin] comparte algún día con [desde, hasta]."""
    return (df["inicio"] <= pd.Timestamp(hasta)) & (df["fin"] >= pd.Timestamp(desde))


def dependencia_crisis(nombre: str, df: pd.DataFrame) -> pd.DataFrame:
    grupos = [("todas", df)]
    for crisis in ("1929–32", "2008"):
        sol = se_solapa(df, *CRISIS[crisis])
        if sol.any():
            grupos.append((f"sin las que se solapan con {crisis}", df[~sol]))
    decada = (df["inicio"].dt.year // 10) * 10
    grupos += [(f"inicio en los {d}", df[decada == d]) for d in sorted(decada.unique())]
    return pd.DataFrame([{"serie": nombre, "grupo": g, **resumen_corto(x)} for g, x in grupos])


def antes_y_despues(nombre: str, df: pd.DataFrame, corte: pd.Timestamp = CORTE_H) -> pd.DataFrame:
    grupos = [("terminan antes de 2007", df[df["fin"] < corte]), ("empiezan desde 2007", df[df["inicio"] >= corte])]
    return pd.DataFrame([{"serie": nombre, "grupo": g, **resumen_corto(x)} for g, x in grupos])


# --- Ejecución -------------------------------------------------------------------------------------------

def _guardar(df: pd.DataFrame, nombre: str, escribir: bool) -> None:
    if escribir:
        df.to_csv(RESULTADOS / f"robustez_{nombre}.csv", index=False, float_format="%.6f")


def _fmt(df: pd.DataFrame) -> str:
    f = {c: "{:.1%}".format for c in df.columns if c.startswith("pct") or c == "mediana_fuera"}
    f |= {c: "{:+.2%}".format for c in df.columns if c in ("mediana", "mediana_mejora") or c.endswith(("_p5", "_p50", "_p95"))
          and not c.startswith("pct")}
    return df.to_string(index=False, formatters=f)


def main(reps_placebo: int = 2000, reps_bootstrap: int = 1000, escribir: bool = True) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    t_ini = time.perf_counter()
    RESULTADOS.mkdir(exist_ok=True)
    series = {"EE. UU.": cargar_eeuu(), "World": cargar_world()}
    print("# Análisis EXPLORATORIOS (definidos después de ver el resultado; no deciden el veredicto)\n")

    print("## A. Placebo: la señal desplazada en círculo\n")
    tablas = []
    for i, (nombre, (p, g)) in enumerate(series.items()):
        real, reps = placebo(p, g, reps_placebo, _rng(10 + i))
        tablas.append(tabla_placebo(nombre, real, reps))
    a = pd.concat(tablas, ignore_index=True)
    _guardar(a, "placebo", escribir)
    print(a.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")

    print("## B. Bootstrap estacionario\n")
    filas = []
    for i, (nombre, (p, g)) in enumerate(series.items()):
        for j, bloque in enumerate((252, 1260)):
            df = bootstrap(p, g, reps_bootstrap, bloque, _rng(20 + 2 * i + j))
            filas.append({"serie": nombre, "bloque_medio": bloque, **resumen_bootstrap(df)})
    b = pd.DataFrame(filas)
    _guardar(b, "bootstrap", escribir)
    print(b.T.to_string(header=False, float_format=lambda x: f"{x:.4f}"), "\n")

    print("## C. Otros mercados (French, desde 1990, USD; efectivo: letra de EE. UU.)\n")
    filas = []
    for region, nombre in REGIONES:
        p, g = cargar_region(region)
        v = ventanas(p)
        r = resumen_corto(analizar(p, g, posicion(p, MEDIA), v=v))
        filas.append({"mercado": nombre, "desde": p.index[0].date(), "primer_inicio": v["inicio"].iloc[0].date(),
                      "ultimo_inicio": v["inicio"].iloc[-1].date(), **r, "caso_si_fuera_la_unica": caso_solo(r)})
    p, g = series["EE. UU."]
    df = analizar(p, g, posicion(p, MEDIA))
    mismos = df[(df["inicio"] >= v["inicio"].iloc[0]) & (df["inicio"] <= v["inicio"].iloc[-1])]
    r = resumen_corto(mismos)
    filas.append({"mercado": "EE. UU. (mismos inicios, para comparar)", "desde": p.index[0].date(),
                  "primer_inicio": mismos["inicio"].iloc[0].date(), "ultimo_inicio": mismos["inicio"].iloc[-1].date(),
                  **r, "caso_si_fuera_la_unica": caso_solo(r)})
    c = pd.DataFrame(filas)
    _guardar(c, "regiones", escribir)
    print(_fmt(c), "\n")

    print("## D. Superficie (ventanas con al menos 400 sesiones anteriores) y E. Elegir con el pasado\n")
    tablas, dfs_e = [], None
    for nombre, (p, g) in series.items():
        for anos in ((5, 10, 20) if nombre == "EE. UU." else (5, 10)):
            dfs = por_ventana(p, g, MEDIAS_D, anos)
            if nombre == "EE. UU." and anos == 10:
                dfs_e = dfs
            t = superficie(dfs, anos)
            t.insert(0, "serie", nombre)
            tablas.append(t)
    d = pd.concat(tablas, ignore_index=True)
    _guardar(d, "superficie", escribir)
    cols = ["serie", "anos", "n_ventanas", "pct_gana", "mediana", "pct_protege", "mediana_mejora", "zona", "protege",
            "puesto_mediana", "puesto_pct_gana"]
    print("La media de 200 en cada superficie (puesto entre 39 medias; 1 = mayor):")
    print(_fmt(d.loc[d["media"] == MEDIA, cols]))
    print("\nZonas de dinero por superficie:")
    print(d.groupby(["serie", "anos"])["zona"].value_counts().unstack(fill_value=0).to_string())
    print("\nProtege por superficie (nº de medias de 39):")
    print(d.groupby(["serie", "anos"])["protege"].sum().to_string())
    print("\nMedia con mayor mediana del exceso en cada superficie:")
    mejor = d.loc[d.groupby(["serie", "anos"])["mediana"].idxmax(), ["serie", "anos", "media", "pct_gana", "mediana", "zona"]]
    print(_fmt(mejor), "\n")
    e = elegir_con_pasado(dfs_e)
    _guardar(e, "elegir_con_pasado", escribir)
    print(_fmt(e[["papel", "media", "tramo", "n_ventanas", "pct_gana", "mediana", "pct_protege", "mediana_mejora", "zona",
                  "protege"]]), "\n")

    print("## F. Banda alrededor de la media\n")
    filas = []
    for nombre, (p, g) in series.items():
        v = ventanas(p)
        for bnd in BANDAS:
            pos = posicion(p, MEDIA, d=deseada_banda(p, MEDIA, bnd))
            filas.append({"serie": nombre, "banda": bnd, **resumen_corto(analizar(p, g, pos, v=v))})
    f = pd.DataFrame(filas)
    _guardar(f, "banda", escribir)
    print(_fmt(f), "\n")

    print("## G. Dependencia de las crisis y H. Antes y después de 2007\n")
    g_tab, h_tab = [], []
    for nombre, (p, g) in series.items():
        df = analizar(p, g, posicion(p, MEDIA))
        g_tab.append(dependencia_crisis(nombre, df))
        h_tab.append(antes_y_despues(nombre, df))
    gg, hh = pd.concat(g_tab, ignore_index=True), pd.concat(h_tab, ignore_index=True)
    _guardar(gg, "crisis", escribir)
    _guardar(hh, "publicacion", escribir)
    cols = ["serie", "grupo", "n_ventanas", "pct_gana", "mediana", "pct_protege", "mediana_mejora", "zona", "protege"]
    print(_fmt(gg[cols]), "\n")
    print(_fmt(hh[cols]), "\n")
    print(f"Tiempo: {time.perf_counter() - t_ini:.0f} s")


if __name__ == "__main__":
    main()
