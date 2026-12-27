"""Mito 02: "Si te pierdes los 10 mejores días, pierdes la mitad de la rentabilidad".

Sigue el pre-registro de informe.md, sección 2:
1. Series diarias (inversion_lab.data.get_series): ^SP500TR (principal), ^GSPC (robustez),
   EUNL.DE (EUR).
2. Ventanas de 20 años, una por mes de inicio (primera sesión del mes), solapadas.
3. En cada ventana se quitan los 10 mejores días DE ESA VENTANA (rentabilidad 0 % ese día).
4. Métrica: R = 1 − CAGR_sin10 / CAGR_todo, con CAGR en años naturales.
   Ventanas con CAGR_todo <= 0 (equivale a W_todo <= 1): R = NaN, se cuentan aparte.
5. Veredicto con la mediana de R:
   - Cierto: >= 45 % en ^SP500TR y en ^GSPC.
   - Mito: < 30 % en ^SP500TR y en ^GSPC.
   - Depende: cualquier otro caso.
6. La trampa (se informa, no decide): mejores días a <= 5 sesiones de alguno de los peores,
   y R al quitar los mejores y los peores.
7. Sensibilidad: días {5, 10, 20} × ventana {10, 20, 30 años} × lectura {CAGR, riqueza,
   ganancia} × 3 series (63 variantes existentes).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from inversion_lab.data import get_series, load_shiller
from inversion_lab.fmt import num, pct
from inversion_lab.report import COLOR_A, COLOR_B, INK, INK_2, NEUTRAL, _style

DIAS_ANO = 365.25
MODOS = ("mejores", "peores", "ambos")
INICIO_DATOS = "1927-01-01"
# Último cierre completo cuando se descargaron los datos (la descarga del 11 dic 2026 trae un precio
# de mitad de sesión). Fija las ventanas para quien reproduzca el análisis otro día.
FECHA_FIN = "2026-12-10"


def cargar(ticker: str) -> pd.Series:
    """Cierre diario de `ticker` (Yahoo, ajustado; caché de inversion-lab) hasta FECHA_FIN,
    sin NaN ni fechas repetidas y ordenado. La fuente queda en serie.attrs["fuente"]."""
    serie, fuente = get_series(ticker, start=INICIO_DATOS)
    serie = serie.dropna()
    serie = serie[~serie.index.duplicated(keep="last")].sort_index()
    serie = serie[serie.index <= pd.Timestamp(FECHA_FIN)]
    serie.attrs["fuente"] = fuente
    return serie


def cagr_natural(w: float, dias: float) -> float:
    """Rentabilidad anualizada en años naturales: w ** (365,25 / días naturales) − 1."""
    return w ** (DIAS_ANO / dias) - 1


def ventanas(precios: pd.Series, anos: int) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(inicio, fin) de cada ventana de `anos` años, una por mes de inicio.

    inicio = primera sesión de un mes; fin = primera sesión del mismo mes `anos` años después.
    Se descarta el primer mes si la serie empieza después de su primer día hábil (su "primera
    sesión" no sería la del mes), y cualquier ventana cuyo mes final no esté en la serie.
    """
    idx = precios.dropna().index
    primeras = pd.Series(idx, index=idx).groupby(idx.to_period("M")).first()
    if idx[0] > pd.offsets.BMonthBegin().rollback(idx[0]):
        primeras = primeras.iloc[1:]
    salida = []
    for mes, inicio in primeras.items():
        mes_fin = mes + 12 * anos
        if mes_fin in primeras.index:
            salida.append((inicio, primeras[mes_fin]))
    return salida


def _posiciones(r: np.ndarray, n: int, cuales: str) -> np.ndarray:
    """Posiciones de los n mejores, los n peores o ambos (sin repetir) en r."""
    if cuales not in MODOS:
        raise ValueError(f"cuales debe ser uno de {MODOS}")
    if not 0 <= n <= len(r):
        raise ValueError("n debe estar entre 0 y len(r)")
    if n == 0:
        return np.array([], dtype=int)
    mejores = np.argpartition(r, -n)[-n:]
    peores = np.argpartition(r, n - 1)[:n]
    if cuales == "mejores":
        return mejores
    if cuales == "peores":
        return peores
    return np.union1d(mejores, peores)


def quitar_dias(r: np.ndarray, n: int, cuales: str = "mejores") -> float:
    """W_sin: riqueza final si los días elegidos rinden 0 % (en liquidez sin interés).

    W_sin = W_todo / Π (1 + r_i) de los días quitados: quitar un día es deshacer su factor.
    """
    r = np.asarray(r, dtype=float)
    w_todo = np.prod(1 + r)
    return w_todo / np.prod(1 + r[_posiciones(r, n, cuales)])


def reducciones(w_todo: float, w_sin: float, dias: float) -> dict:
    """Las tres lecturas de "cuánto se pierde".

    R_cagr     = 1 − CAGR_sin / CAGR_todo        (NaN si CAGR_todo <= 0)
    R_riqueza  = 1 − W_sin / W_todo
    R_ganancia = 1 − (W_sin − 1) / (W_todo − 1)  (NaN si W_todo <= 1)
    CAGR_todo <= 0 y W_todo <= 1 son la misma condición: los dos NaN caen en las mismas ventanas.
    """
    c_todo = cagr_natural(w_todo, dias)
    c_sin = cagr_natural(w_sin, dias)
    return {
        "R_cagr": 1 - c_sin / c_todo if c_todo > 0 else np.nan,
        "R_riqueza": 1 - w_sin / w_todo,
        "R_ganancia": 1 - (w_sin - 1) / (w_todo - 1) if w_todo > 1 else np.nan,
    }


def pegados(r: np.ndarray, n: int, k: int = 5) -> int:
    """Cuántos de los n mejores días tienen alguno de los n peores a <= k sesiones."""
    r = np.asarray(r, dtype=float)
    mejores = _posiciones(r, n, "mejores")
    peores = _posiciones(r, n, "peores")
    if n == 0:
        return 0
    distancia = np.abs(mejores[:, None] - peores[None, :]).min(axis=1)
    return int((distancia <= k).sum())


def pegados_por_azar(sesiones: int, n: int, k: int = 5) -> float:
    """Valor esperado de `pegados` si los n peores días cayeran al azar entre las demás sesiones.

    Cada mejor día tiene 2k sesiones vecinas (se ignoran los bordes). La probabilidad de que
    ninguno de los n peores sea vecino es hipergeométrica: Π_j (N−1−2k−j) / (N−1−j).
    """
    j = np.arange(n)
    p_ninguno = np.prod((sesiones - 1 - 2 * k - j) / (sesiones - 1 - j))
    return float(n * (1 - p_ninguno))


def emparejar(precios: pd.Series, n: int, k: int = 5) -> pd.DataFrame:
    """Los n mejores días de la serie, cada uno con el más cercano de los n peores.

    `sesiones` = posición del peor − posición del mejor (negativo: el peor día fue antes).
    `pegado` = |sesiones| <= k, el mismo criterio que `pegados`.
    """
    r = precios.pct_change().dropna()
    v = r.to_numpy(dtype=float)
    mejores = _posiciones(v, n, "mejores")
    mejores = mejores[np.argsort(-v[mejores])]
    peores = _posiciones(v, n, "peores")
    dif = peores[None, :] - mejores[:, None]
    cercano = np.abs(dif).argmin(axis=1)
    sesiones = dif[np.arange(n), cercano]
    return pd.DataFrame({
        "mejor": r.index[mejores],
        "r_mejor": v[mejores],
        "peor": r.index[peores[cercano]],
        "r_peor": v[peores[cercano]],
        "sesiones": sesiones,
        "pegado": np.abs(sesiones) <= k,
    })


def analizar_ventanas(precios: pd.Series, anos: int, n: int) -> pd.DataFrame:
    """Una fila por ventana: se entra al cierre de `inicio` y se sale al cierre de `fin`.

    Las rentabilidades diarias son las de las sesiones (inicio, fin]; W_todo = P_fin / P_inicio.
    """
    p = precios.dropna()
    valores = p.to_numpy(dtype=float)
    filas = []
    for inicio, fin in ventanas(p, anos):
        i, j = p.index.get_loc(inicio), p.index.get_loc(fin)
        tramo = valores[i : j + 1]
        r = tramo[1:] / tramo[:-1] - 1
        w_todo = tramo[-1] / tramo[0]
        dias = (fin - inicio).days
        w_sin = quitar_dias(r, n, "mejores")
        red = reducciones(w_todo, w_sin, dias)
        w_ambos = quitar_dias(r, n, "ambos")
        red_ambos = reducciones(w_todo, w_ambos, dias)
        filas.append({
            "inicio": inicio,
            "fin": fin,
            "W_todo": w_todo,
            "W_sin": w_sin,
            "CAGR_todo": cagr_natural(w_todo, dias),
            "CAGR_sin": cagr_natural(w_sin, dias),
            "CAGR_ambos": cagr_natural(w_ambos, dias),
            **red,
            "R_cagr_ambos": red_ambos["R_cagr"],
            "pegados": pegados(r, n),
        })
    return pd.DataFrame(filas)


def veredicto(med_sp500tr: float, med_gspc: float) -> str:
    """Regla pre-registrada (informe.md, sección 2), con la mediana de R_cagr:
      - Cierto: >= 0,45 en ^SP500TR y en ^GSPC.
      - Mito: < 0,30 en ^SP500TR y en ^GSPC.
      - Depende: cualquier otro caso.
    """
    if np.isnan(med_sp500tr) or np.isnan(med_gspc):
        raise ValueError("mediana NaN: no hay ventanas con CAGR_todo > 0")
    if med_sp500tr >= 0.45 and med_gspc >= 0.45:
        return "Cierto"
    if med_sp500tr < 0.30 and med_gspc < 0.30:
        return "Mito"
    return "Depende"


# ---------------------------------------------------------------------------
# Caso principal del pre-registro
# ---------------------------------------------------------------------------
RESULTADOS = Path(__file__).parent / "resultados"
SERIES_PRINCIPALES = {"sp500tr": "^SP500TR", "gspc": "^GSPC"}
ANOS_PRINCIPAL = 20
N_PRINCIPAL = 10
COLUMNAS_PRINCIPAL = ["inicio", "fin", "W_todo", "W_sin", "CAGR_todo", "CAGR_sin", "R_cagr"]


def _fecha(t: pd.Timestamp) -> str:
    return str(t.date())


def resumen_principal(df: pd.DataFrame) -> dict:
    """Mediana, cuartiles y extremos de R_cagr sobre las ventanas válidas (W_todo > 1)."""
    excluidas = df[df["W_todo"] <= 1]
    validas = df[df["W_todo"] > 1]
    r = validas["R_cagr"]
    return {
        "n_ventanas": len(df),
        "n_excluidas": len(excluidas),
        "excluidas_primera": excluidas["inicio"].min() if len(excluidas) else None,
        "excluidas_ultima": excluidas["inicio"].max() if len(excluidas) else None,
        "mediana": r.median(),
        "p25": r.quantile(0.25),
        "p75": r.quantile(0.75),
        "min": r.min(),
        "inicio_min": validas.loc[r.idxmin(), "inicio"],
        "max": r.max(),
        "inicio_max": validas.loc[r.idxmax(), "inicio"],
        "med_cagr_todo": validas["CAGR_todo"].median(),
        "med_cagr_sin": validas["CAGR_sin"].median(),
    }


def imprimir_resumen(ticker: str, s: dict, df: pd.DataFrame) -> None:
    print(f"\n{ticker}: ventanas de {ANOS_PRINCIPAL} años, n = {N_PRINCIPAL}")
    print(f"  Ventanas: {s['n_ventanas']}  (inicios {_fecha(df['inicio'].iloc[0])} … {_fecha(df['inicio'].iloc[-1])})")
    if s["n_excluidas"]:
        print(
            f"  Excluidas por W_todo <= 1: {s['n_excluidas']} "
            f"(inicios de {_fecha(s['excluidas_primera'])} a {_fecha(s['excluidas_ultima'])})"
        )
    else:
        print("  Excluidas por W_todo <= 1: 0")
    print(f"  R_cagr (válidas): mediana {s['mediana']:.1%}   p25 {s['p25']:.1%}   p75 {s['p75']:.1%}")
    print(f"    mín {s['min']:.1%} (inicio {_fecha(s['inicio_min'])})   máx {s['max']:.1%} (inicio {_fecha(s['inicio_max'])})")
    print(f"  Mediana CAGR_todo {s['med_cagr_todo']:.2%}   mediana CAGR_sin10 {s['med_cagr_sin']:.2%}")


# ---------------------------------------------------------------------------
# Sensibilidad, trampa y diagnósticos (no cambian el veredicto)
# ---------------------------------------------------------------------------
SERIES = {"^SP500TR": (10, 20, 30), "^GSPC": (10, 20, 30), "EUNL.DE": (10,)}  # ventanas que existen
DIAS_QUITADOS = (5, 10, 20)
LECTURAS = {"cagr": "R_cagr", "riqueza": "R_riqueza", "ganancia": "R_ganancia"}


def tramo(mediana: float) -> str:
    """En qué lado de los umbrales del pre-registro cae la mediana."""
    if np.isnan(mediana):
        raise ValueError("mediana NaN")
    if mediana >= 0.45:
        return ">=45"
    return "<30" if mediana < 0.30 else "30-45"


def sensibilidad(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Una fila por variante: serie × ventana × días quitados × lectura.

    R_cagr y R_ganancia no existen si W_todo <= 1 (NaN: excluidas). R_riqueza existe siempre,
    así que usa todas las ventanas.
    """
    filas = []
    for ticker, lista_anos in SERIES.items():
        for anos in lista_anos:
            for n in DIAS_QUITADOS:
                df = analizar_ventanas(series[ticker], anos, n)
                for lectura, columna in LECTURAS.items():
                    x = df[columna].dropna()
                    filas.append({
                        "serie": ticker,
                        "anos": anos,
                        "n": n,
                        "lectura": lectura,
                        "ventanas": len(df),
                        "excluidas": len(df) - len(x),
                        "mediana": x.median(),
                        "p25": x.quantile(0.25),
                        "p75": x.quantile(0.75),
                        "tramo": tramo(x.median()),
                    })
    return pd.DataFrame(filas)


def imprimir_sensibilidad(sens: pd.DataFrame) -> None:
    print(f"\n=== Sensibilidad: {len(sens)} variantes. Medianas con n = {N_PRINCIPAL} ===")
    print(f"{'serie':<10}{'años':>5}{'ventanas':>10}{'excl.':>7}" + "".join(f"{x:>18}" for x in LECTURAS))
    for (ticker, anos), g in sens[sens["n"] == N_PRINCIPAL].groupby(["serie", "anos"], sort=False):
        g = g.set_index("lectura")
        celdas = "".join(f"{g.loc[x, 'mediana']:>10.1%} {g.loc[x, 'tramo']:<7}" for x in LECTURAS)
        print(f"{ticker:<10}{anos:>5}{g['ventanas'].iloc[0]:>10}{g.loc['cagr', 'excluidas']:>7}{celdas}")
    print("(excl.: ventanas con W_todo <= 1, fuera de cagr y ganancia; riqueza usa todas)")
    print("\nVariantes por tramo de la mediana:")
    print(pd.crosstab([sens["lectura"], sens["n"]], sens["tramo"]).to_string())


def resumen_trampa(ticker: str, precios: pd.Series, df: pd.DataFrame) -> dict:
    """Una fila de trampa.csv. Los pegados usan todas las ventanas; los CAGR, solo las válidas
    (W_todo > 1), igual que `resumen_principal`."""
    validas = df[df["W_todo"] > 1]
    sesiones = precios.index.searchsorted(df["fin"]) - precios.index.searchsorted(df["inicio"])
    return {
        "serie": ticker,
        "ventanas": len(df),
        "validas": len(validas),
        "pegados_mediana": df["pegados"].median(),
        "pegados_azar": pegados_por_azar(int(np.median(sesiones)), N_PRINCIPAL),
        "pct_ventanas_5_o_mas": (df["pegados"] >= 5).mean() * 100,
        "med_cagr_todo": validas["CAGR_todo"].median(),
        "med_cagr_sin_mejores": validas["CAGR_sin"].median(),
        "med_cagr_sin_ambos": validas["CAGR_ambos"].median(),
    }


def imprimir_trampa(ticker: str, precios: pd.Series, df: pd.DataFrame) -> None:
    validas = df[df["W_todo"] > 1]
    print(f"\n=== Trampa: {ticker}, {ANOS_PRINCIPAL} años, n = {N_PRINCIPAL} ===")
    print(f"  Pegados por ventana: mediana {df['pegados'].median():.0f} de {N_PRINCIPAL}; "
          f"ventanas con >= 5: {(df['pegados'] >= 5).mean():.1%} de {len(df)}")
    sesiones = precios.index.searchsorted(df["fin"]) - precios.index.searchsorted(df["inicio"])
    print(f"    por azar: {pegados_por_azar(int(np.median(sesiones)), N_PRINCIPAL):.2f} de {N_PRINCIPAL} "
          f"(mediana de {np.median(sesiones):.0f} sesiones por ventana)")
    print(f"  Mediana de R_cagr sin mejores NI peores: {validas['R_cagr_ambos'].median():.1%} "
          f"({len(validas)} válidas; solo sin mejores: {validas['R_cagr'].median():.1%})")
    dif = (validas["CAGR_ambos"] - validas["CAGR_todo"]) * 100
    print(f"    CAGR sin ambos − CAGR siempre dentro: >= 0 en {(dif >= 0).mean():.1%} de las válidas; "
          f"mín {dif.min():+.2f} pp, mediana {dif.median():+.2f} pp, máx {dif.max():+.2f} pp")
    pares = emparejar(precios, N_PRINCIPAL)
    print(f"  Serie completa ({_fecha(precios.index[0])} … {_fecha(precios.index[-1])}): "
          f"{pares['pegado'].sum()} de {N_PRINCIPAL} mejores días a <= 5 sesiones de uno de los {N_PRINCIPAL} peores "
          f"(por azar: {pegados_por_azar(len(precios) - 1, N_PRINCIPAL):.2f})")
    for f in pares.itertuples():
        print(f"    {_fecha(f.mejor)} {f.r_mejor:+7.2%}   peor más cercano {_fecha(f.peor)} {f.r_peor:+7.2%}   "
              f"{f.sesiones:+6d} sesiones{'   PEGADO' if f.pegado else ''}")


def cagr_shiller(columna: pd.Series, desde: str, hasta: str, anos: int) -> pd.Series:
    """CAGR de las ventanas mensuales de `anos` años que empiezan entre `desde` y `hasta` (AAAA-MM)."""
    s = columna.copy()
    s.index = s.index.to_period("M")
    inicios = pd.period_range(desde, hasta, freq="M")
    fines = inicios + 12 * anos
    w = s.loc[fines].to_numpy() / s.loc[inicios].to_numpy()
    return pd.Series(w ** (1 / anos) - 1, index=inicios)


def imprimir_diagnosticos(principal: dict[str, pd.DataFrame]) -> None:
    sp, gs = principal["^SP500TR"], principal["^GSPC"]
    mismas = gs[gs["inicio"].between(sp["inicio"].min(), sp["inicio"].max())]
    print("\n=== Diagnóstico: ¿dividendos o periodo? (mediana de R_cagr) ===")
    print(f"  ^SP500TR, inicios 1988-02 … 2006-12:          {sp['R_cagr'].median():.1%}  ({len(sp)} ventanas)")
    print(f"  ^GSPC, los mismos inicios:                    {mismas['R_cagr'].median():.1%}  "
          f"({len(mismas)} ventanas, {mismas['R_cagr'].isna().sum()} excluidas)")
    print(f"  ^GSPC, todos los inicios:                     {gs['R_cagr'].median():.1%}  ({gs['R_cagr'].notna().sum()} válidas)")
    print(f"  Ventana a ventana, R(^GSPC) > R(^SP500TR) en: "
          f"{(mismas['R_cagr'].to_numpy() > sp['R_cagr'].to_numpy()).mean():.1%}")

    excluidas = gs.loc[gs["W_todo"] <= 1, "inicio"].dt.to_period("M")
    desde, hasta = str(excluidas.min()), str(excluidas.max())
    shiller = load_shiller()
    print(f"\n=== Diagnóstico: las {len(excluidas)} excluidas de ^GSPC con Shiller (nominal, {desde} … {hasta}) ===")
    for nombre, col in (("con dividendos", "tr_nominal"), ("solo precio (control)", "price")):
        c = cagr_shiller(shiller[col], desde, hasta, ANOS_PRINCIPAL)
        print(f"  {nombre:<22} CAGR > 0 en {(c > 0).sum()} de {len(c)}   "
              f"mín {c.min():.2%} ({c.idxmin()})   mediana {c.median():.2%}   máx {c.max():.2%} ({c.idxmax()})")


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
FIGURAS = Path(__file__).parent / "figuras"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _mes(t: pd.Timestamp) -> str:
    return f"{MESES[t.month - 1]} {t.year}"


def _periodo(df: pd.DataFrame) -> str:
    return f"inicios {_mes(df['inicio'].iloc[0])} – {_mes(df['inicio'].iloc[-1])}"


def _guardar(fig, pie: str, path: Path) -> None:
    fig.tight_layout()
    fig.text(0.01, -0.01, pie, ha="left", va="top", fontsize=8, color=INK_2, linespacing=1.4)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_distribucion(sp: pd.DataFrame, gs: pd.DataFrame, path: Path) -> None:
    """Histograma de R_cagr. En % de las ventanas válidas de cada serie: ^GSPC tiene 4 veces más."""
    x_sp, x_gs = (df["R_cagr"].dropna().to_numpy() * 100 for df in (sp, gs))
    fuera_sp, fuera_gs = (int(((x < 0) | (x > 100)).sum()) for x in (x_sp, x_gs))
    mediana = np.median(x_sp)
    bins = np.arange(0, 100.1, 2.5)   # 30 y 45 son bordes: ninguna barra mezcla dos veredictos
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.hist(x_gs, bins=bins, weights=np.full(len(x_gs), 100 / len(x_gs)), color=NEUTRAL, alpha=0.45,
            edgecolor="white", linewidth=1, label="^GSPC, sin dividendos (referencia)")
    ax.hist(x_sp, bins=bins, weights=np.full(len(x_sp), 100 / len(x_sp)), color=COLOR_A,
            edgecolor="white", linewidth=1, label="^SP500TR, con dividendos (principal)")
    # contorno de ^GSPC por encima: donde ^SP500TR es más alto, su barra taparía la gris
    ax.hist(x_gs, bins=bins, weights=np.full(len(x_gs), 100 / len(x_gs)), histtype="step", color=NEUTRAL, lw=1.2)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
    for x, texto, lado in ((30, "Mito: < 30 %", "right"), (45, "Cierto: ≥ 45 %", "left")):
        ax.axvline(x, color=INK_2, lw=1.2, ls=(0, (4, 2)))
        ax.annotate(texto, (x, 1), xycoords=("data", "axes fraction"), textcoords="offset points",
                    xytext=(-5 if lado == "right" else 5, -2), ha=lado, va="top", fontsize=9, color=INK)
    ax.axvline(mediana, color=COLOR_B, lw=2)
    ax.annotate(f"mediana\n{num(mediana, 1)} %", (mediana, 1), xycoords=("data", "axes fraction"),
                xytext=(-5, -2), textcoords="offset points", ha="right", va="top", fontsize=9, color=INK)
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{num(v, 0)} %"))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{num(v, 0)} %"))
    ax.set_xlabel("parte de la rentabilidad anualizada que se pierde sin los 10 mejores días (R)", color=INK_2, fontsize=9)
    ax.set_ylabel("% de las ventanas de cada serie", color=INK_2, fontsize=9)
    _style(ax, f"Sin los 10 mejores días se pierde un {num(mediana, 1)} % (mediana) de la rentabilidad anual: "
               f"no llega a «Cierto»")
    ax.legend(frameon=False, fontsize=9, loc="center right", labelcolor=INK)
    _guardar(fig, (
        f"Ventanas de {ANOS_PRINCIPAL} años, una por mes. ^SP500TR: {len(x_sp)}, {_periodo(sp)}. "
        f"^GSPC: {len(x_gs)} válidas, {_periodo(gs[gs['W_todo'] > 1])}.\n"
        f"Fuera del eje (R > 100 %): {fuera_gs} ventanas de ^GSPC y {fuera_sp} de ^SP500TR. "
        f"Otras {int((gs['W_todo'] <= 1).sum())} de ^GSPC no tienen R (acabaron en pérdidas, sin contar dividendos).\n"
        f"Fuente: Yahoo Finance, cierres diarios en USD hasta el 10 dic 2026. Sin costes ni impuestos."), path)


def fig_mejores_y_peores(sp: pd.DataFrame, path: Path) -> None:
    """CAGR de cada ventana de ^SP500TR: con todos los días, sin los mejores y sin mejores ni peores."""
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    lineas = (
        ("CAGR_ambos", "sin los 10 mejores ni los 10 peores", INK_2, 1.6),
        ("CAGR_todo", "siempre invertido", COLOR_A, 2),
        ("CAGR_sin", "sin los 10 mejores", COLOR_B, 2),
    )
    for columna, etiqueta, color, lw in lineas:
        ax.plot(sp["inicio"], sp[columna] * 100, color=color, lw=lw, 
                label=f"{etiqueta} (mediana {pct(sp[columna].median(), 1)})")
    ax.set_ylim(0, None)
    ax.margins(x=0.01)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{num(v, 0)} %"))
    ax.set_xlabel("mes en que empieza la ventana de 20 años", color=INK_2, fontsize=9)
    ax.set_ylabel("rentabilidad anualizada (CAGR)", color=INK_2, fontsize=9)
    _style(ax, "Sin los 10 mejores días, la rentabilidad anual cae casi a la mitad.\n"
               "Sin los mejores y los peores, apenas cambia")
    ax.legend(frameon=False, fontsize=9, loc="lower left", labelcolor=INK)
    _guardar(fig, (
        f"S&P 500 con dividendos (^SP500TR), {len(sp)} ventanas de {ANOS_PRINCIPAL} años, {_periodo(sp)}. "
        f"Perderse un día = 0 % ese día.\n"
        f"Fuente: Yahoo Finance, cierres diarios en USD hasta el 10 dic 2026. Sin costes ni impuestos."), path)


def main() -> None:
    RESULTADOS.mkdir(exist_ok=True)
    series = {ticker: cargar(ticker) for ticker in SERIES}
    principal, resumenes = {}, {}
    for nombre, ticker in SERIES_PRINCIPALES.items():
        df = principal[ticker] = analizar_ventanas(series[ticker], ANOS_PRINCIPAL, N_PRINCIPAL)
        df[COLUMNAS_PRINCIPAL].to_csv(RESULTADOS / f"principal_{nombre}.csv", index=False, float_format="%.10g")
        resumenes[nombre] = resumen_principal(df)
        imprimir_resumen(ticker, resumenes[nombre], df)

    v = veredicto(resumenes["sp500tr"]["mediana"], resumenes["gspc"]["mediana"])
    print(f"\nVeredicto (pre-registro): {v}")

    sens = sensibilidad(series)
    sens.to_csv(RESULTADOS / "sensibilidad.csv", index=False, float_format="%.10g")
    imprimir_sensibilidad(sens)
    trampa = pd.DataFrame([resumen_trampa(t, series[t], df) for t, df in principal.items()])
    trampa.to_csv(RESULTADOS / "trampa.csv", index=False, float_format="%.10g")
    for ticker, df in principal.items():
        imprimir_trampa(ticker, series[ticker], df)
    imprimir_diagnosticos(principal)

    FIGURAS.mkdir(exist_ok=True)
    fig_distribucion(principal["^SP500TR"], principal["^GSPC"], FIGURAS / "distribucion_r.png")
    fig_mejores_y_peores(principal["^SP500TR"], FIGURAS / "mejores_y_peores.png")


if __name__ == "__main__":
    main()
