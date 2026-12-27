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

from pathlib import Path

import numpy as np
import pandas as pd

from inversion_lab.backtest import contribution_dates
from inversion_lab.data import cash_growth, get_euro_overnight, load_french_daily, load_prices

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


def ventanas(precios: pd.Series, anos: int) -> list[tuple[pd.DatetimeIndex, pd.Timestamp]]:
    """(fechas_aportacion, fin) de cada ventana de `anos` años, una por mes de inicio.

    fechas_aportacion: primera sesión de 12 * anos meses seguidos (contribution_dates de
    inversion-lab). fin: primera sesión del mes siguiente a la última aportación.
    Se descarta el primer mes si la serie empieza después de su primer día hábil, y cualquier
    ventana a la que le falte un mes en la serie.
    """
    idx = precios.dropna().index
    if len(idx) == 0:
        return []
    primeras = contribution_dates(precios.to_frame("p"), idx[0], idx[-1], ["p"])
    if idx[0] > pd.offsets.BMonthBegin().rollback(idx[0]):
        primeras = primeras[1:]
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


def main() -> None:
    RESULTADOS.mkdir(exist_ok=True)
    series = {"EE. UU.": ("eeuu", *cargar_eeuu()), "World": ("world", *cargar_world())}
    resultados = {}
    for nombre, (clave, precios, efectivo) in series.items():
        df = analizar_ventanas(precios, efectivo, UMBRAL, ANOS)
        df.to_csv(RESULTADOS / f"principal_{clave}.csv", index=False, float_format="%.6f")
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
    print(f"Veredicto según la regla: {veredicto(resultados['EE. UU.'][1], resultados['World'][1])}")


if __name__ == "__main__":
    main()
