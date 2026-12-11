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

import numpy as np
import pandas as pd

from inversion_lab.data import get_series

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
        red = reducciones(w_todo, quitar_dias(r, n, "mejores"), dias)
        red_ambos = reducciones(w_todo, quitar_dias(r, n, "ambos"), dias)
        filas.append({
            "inicio": inicio,
            "fin": fin,
            "W_todo": w_todo,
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
