"""Mito 04: "Sal del mercado cuando pierda la media de 200 sesiones".

Sigue el pre-registro de informe.md, sección 2 (commit 7697740, 27 dic 2026, antes de calcular nada):
1. Quién: un capital ya invertido, una sola cantidad al inicio de la ventana, sin aportaciones.
   - Quedarse (referencia): 100 % bolsa toda la ventana.
   - Media200: en la sesión d está en efectivo si el cierre de d−1 es menor que la media simple de
     los 200 cierres hasta d−1 (incluido); si no, en bolsa. El cambio se ejecuta al cierre de d y la
     posición decidida al cierre de d gana la rentabilidad de d+1.
   - Mezcla fija: w en bolsa y 1 − w en efectivo, rebalanceada a diario y sin costes, con w = fracción
     de la ventana en que Media200 está en bolsa (se conoce al final: juega a favor de la mezcla).
2. Coste del 0,10 % en cada compra y venta (también la compra inicial); sin coste de salida al final.
   Sin impuestos en el caso principal (traspasos entre fondos); ETF con impuestos en la sensibilidad.
3. Efectivo remunerado: letra a 1 mes (EE. UU.) o EONIA/€STR (World).
4. Ventanas de 10 años, una por mes de inicio, con al menos 300 sesiones anteriores.
5. Métricas: exceso = W_media200 / W_quedarse − 1 (empates aparte) y mejora = caída máxima de la
   mezcla − caída máxima de Media200 (todas las ventanas).
6. Veredicto: Cierto si gana dinero en las dos series; Mito si pierde dinero en las dos y no protege
   en ninguna; Depende en cualquier otro caso.

Notación de posiciones: pos[d] = posición mantenida desde el cierre de d hasta el de d+1 (1 bolsa,
0 efectivo). La rentabilidad de la sesión d la gana pos[d−1].
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from inversion_lab.backtest import first_month_sessions
from inversion_lab.data import cash_index, cut_series, get_euro_overnight, load_french_daily, load_prices
from inversion_lab.fiscal import savings_tax

FECHA_FIN_EEUU = "2026-10-30"  # las mismas fechas de fin que el Mito 03
FECHA_FIN_WORLD = "2026-12-09"
MEDIA = 200
ANOS = 10
COSTE = 0.001
MIN_PREVIAS = 300
CAPITAL = 10_000.0
CARPETA = Path(__file__).parent
RESULTADOS = CARPETA / "resultados"


# --- Datos ---------------------------------------------------------------------------------

def cargar_eeuu() -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de EE. UU.: tr_mkt y cash de French, hasta FECHA_FIN_EEUU."""
    d = load_french_daily()
    precios = cut_series(d["tr_mkt"], FECHA_FIN_EEUU, "French (EE. UU.)").rename("eeuu")
    return precios, d["cash"].loc[precios.index].rename("efectivo_eeuu")


def cargar_world() -> tuple[pd.Series, pd.Series]:
    """(precios, efectivo) de World: MSCI World en EUR y EONIA/€STR, hasta FECHA_FIN_WORLD."""
    precios = cut_series(load_prices()["world"].dropna(), FECHA_FIN_WORLD, "MSCI World (EUR)").rename("world")
    return precios, cash_index(get_euro_overnight(), precios.index).rename("efectivo_world")


# --- Señal y posición -------------------------------------------------------------------------

def deseada(precios: pd.Series, n: int = MEDIA) -> np.ndarray:
    """D[x] = 1 si el cierre de x es >= la media simple de los n cierres hasta x (incluido), 0 si es
    menor, NaN si aún no hay n cierres. Solo usa cierres hasta x."""
    p = precios.astype(float)
    media = p.rolling(n, min_periods=n).mean().to_numpy()
    v = p.to_numpy()
    d = np.where(v >= media, 1.0, 0.0)
    d[np.isnan(media)] = np.nan
    return d


def posicion(precios: pd.Series, n: int = MEDIA, revision: str = "diaria", retraso: int = 0,
             d: np.ndarray | None = None) -> np.ndarray:
    """pos[k]: posición desde el cierre de k (1 bolsa, 0 efectivo, NaN sin definir).

    - diaria: pos[k] = D[k−1] (señal con el cierre de la víspera, ejecución al cierre de k).
    - mensual: pos[k] = D[e], con e la última sesión de fin de mes anterior a k: se mira el cierre
      de fin de mes y se ejecuta en la sesión siguiente.
    - retraso: la posición del cierre de k es la que la regla habría tomado al cierre de k − retraso.
    `d` permite pasar una D ya calculada (p. ej., de otra serie alineada).
    """
    d = deseada(precios, n) if d is None else np.asarray(d, dtype=float)
    s = pd.Series(d, index=precios.index)
    if revision == "mensual":
        idx = precios.index
        fin_de_mes = np.r_[idx.month[1:] != idx.month[:-1], True]
        s = s.where(fin_de_mes).ffill()
    elif revision != "diaria":
        raise ValueError(f"revisión desconocida: {revision}")
    return s.shift(1 + retraso).to_numpy()


def deseada_otra_serie(calendario: pd.DatetimeIndex, otra: pd.Series, n: int = MEDIA) -> np.ndarray:
    """D alineada al calendario de la estrategia y medida con otra serie (p. ej. ^GSPC):
    Dx[k] = D_otra en el último cierre de `otra` con fecha <= calendario[k]. Con posicion(), la
    posición del cierre de k usa Dx[k−1], es decir, el último cierre de `otra` anterior a k.
    NaN si aún no hay n cierres de `otra`."""
    o = otra.dropna().astype(float).sort_index()
    d_otra = deseada(o, n)
    pos = o.index.searchsorted(calendario, side="right") - 1
    out = np.full(len(calendario), np.nan)
    ok = pos >= 0
    out[ok] = d_otra[pos[ok]]
    return out


# --- Ventanas y simulación ----------------------------------------------------------------------

def ventanas(precios: pd.Series, anos: int = ANOS, min_previas: int = MIN_PREVIAS) -> pd.DataFrame:
    """Una fila por ventana: posiciones t0 (primera sesión de un mes con >= min_previas sesiones
    anteriores) y f (primera sesión del mismo mes `anos` años después), y sus fechas."""
    idx = precios.index
    primeras = first_month_sessions(precios)
    pos = idx.get_indexer(primeras)
    meses = primeras.year * 12 + primeras.month
    n = 12 * anos
    filas = [(pos[i], pos[i + n]) for i in range(len(primeras) - n)
             if meses[i + n] - meses[i] == n and pos[i] >= min_previas]
    t0 = np.array([a for a, _ in filas], dtype=int)
    f = np.array([b for _, b in filas], dtype=int)
    return pd.DataFrame({"t0": t0, "f": f, "inicio": idx[t0], "fin": idx[f]})


def caida_maxima(camino: np.ndarray) -> float:
    """Mayor caída desde un máximo anterior, en tanto por uno positivo (0 si nunca cae)."""
    camino = np.asarray(camino, dtype=float)
    return float(np.max(1 - camino / np.maximum.accumulate(camino)))


def simular(p: np.ndarray, g: np.ndarray, pos: np.ndarray, t0: int, f: int, coste: float = COSTE) -> dict:
    """Una ventana [t0, f] con capital 1.

    Media200: compra al cierre de t0 si pos[t0] = 1 (pagando coste); en cada sesión d de t0+1 a f
    gana P[d]/P[d−1] si pos[d−1] = 1 o G[d]/G[d−1] si no; al cierre de d < f, si pos[d] != pos[d−1]
    opera y paga coste. En f solo se valora. Quedarse: (1 − coste) · P[f]/P[t0].
    Caminos para la caída máxima: [1 (capital antes de comprar), valor al cierre de t0, ..., f].
    Mezcla: [1, Π (w·rm + (1 − w)·rc)] con w = media de pos[t0..f−1].
    """
    q = np.asarray(pos[t0:f], dtype=float)
    if np.isnan(q).any():
        raise ValueError("posición sin definir dentro de la ventana")
    rm = p[t0 + 1:f + 1] / p[t0:f]
    rc = g[t0 + 1:f + 1] / g[t0:f]
    k0 = (1 - coste) if q[0] == 1 else 1.0
    camino_q = np.concatenate([[1.0], (1 - coste) * (p[t0:f + 1] / p[t0])])
    w_quedarse = camino_q[-1]
    if (q == 1).all():  # empate exacto: Media200 hace lo mismo que Quedarse
        camino_m, w_media, operaciones = camino_q, w_quedarse, 1
    else:
        cambios = np.r_[q[1:] != q[:-1], False]  # al cierre de t0+1 .. f (en f no se opera)
        factores = np.where(q == 1, rm, rc) * np.where(cambios, 1 - coste, 1.0)
        camino_m = np.concatenate([[1.0, k0], k0 * np.cumprod(factores)])
        w_media = camino_m[-1]
        operaciones = int(q[0] == 1) + int(cambios.sum())
    w = float(q.mean())
    camino_x = np.concatenate([[1.0], np.cumprod(w * rm + (1 - w) * rc)])
    dd_m, dd_x = caida_maxima(camino_m), caida_maxima(camino_x)
    return {"w_media": float(w_media), "w_quedarse": float(w_quedarse), "w_mezcla": float(camino_x[-1]),
            "exceso": float(w_media / w_quedarse - 1), "dd_media": dd_m, "dd_quedarse": caida_maxima(camino_q),
            "dd_mezcla": dd_x, "mejora": dd_x - dd_m, "en_bolsa": w, "operaciones": operaciones}


def analizar(precios: pd.Series, efectivo: pd.Series | None, pos: np.ndarray, anos: int = ANOS,
             coste: float = COSTE, v: pd.DataFrame | None = None) -> pd.DataFrame:
    """simular() en todas las ventanas. efectivo None = efectivo al 0 %."""
    p = precios.to_numpy(dtype=float)
    g = np.ones(len(p)) if efectivo is None else efectivo.to_numpy(dtype=float)
    v = ventanas(precios, anos) if v is None else v
    filas = [simular(p, g, pos, t0, f, coste) for t0, f in zip(v["t0"], v["f"])]
    return pd.concat([v[["inicio", "fin"]].reset_index(drop=True), pd.DataFrame(filas)], axis=1)


# --- Resumen y veredicto ----------------------------------------------------------------------------

def resumen(df: pd.DataFrame, anos: int = ANOS) -> dict:
    """Dinero sin empates (exceso == 0); protección con todas las ventanas."""
    empate = df["exceso"] == 0
    sin = df.loc[~empate]
    res = {"n_ventanas": len(df), "n_empates": int(empate.sum())}
    if len(sin):
        i_mejor, i_peor = sin["exceso"].idxmax(), sin["exceso"].idxmin()
        res |= {"pct_gana": float((sin["exceso"] > 0).mean()), "mediana": float(sin["exceso"].median()),
                "p5": float(sin["exceso"].quantile(0.05)), "p95": float(sin["exceso"].quantile(0.95)),
                "mejor": float(sin.loc[i_mejor, "exceso"]), "inicio_mejor": sin.loc[i_mejor, "inicio"],
                "peor": float(sin.loc[i_peor, "exceso"]), "inicio_peor": sin.loc[i_peor, "inicio"]}
    else:
        res |= {k: np.nan for k in ("pct_gana", "mediana", "p5", "p95", "mejor", "peor")}
        res |= {"inicio_mejor": pd.NaT, "inicio_peor": pd.NaT}
    res |= {"pct_protege": float((df["mejora"] > 0).mean()), "mediana_mejora": float(df["mejora"].median()),
            "p5_mejora": float(df["mejora"].quantile(0.05)), "p95_mejora": float(df["mejora"].quantile(0.95)),
            "mediana_dd_media": float(df["dd_media"].median()), "mediana_dd_mezcla": float(df["dd_mezcla"].median()),
            "mediana_dd_quedarse": float(df["dd_quedarse"].median()),
            "mediana_fuera": float(1 - df["en_bolsa"].median()),
            "mediana_operaciones_ano": float(df["operaciones"].median() / anos)}
    return res


def gana_dinero(res: dict) -> bool:
    return res["pct_gana"] >= 0.6 and res["mediana"] > 0


def pierde_dinero(res: dict) -> bool:
    return res["pct_gana"] <= 0.4 and res["mediana"] < 0


def protege(res: dict) -> bool:
    return res["pct_protege"] >= 0.6 and res["mediana_mejora"] > 0


def zona_dinero(res: dict) -> str:
    return "gana" if gana_dinero(res) else "pierde" if pierde_dinero(res) else "intermedia"


def veredicto(res_eeuu: dict, res_world: dict) -> str:
    """La regla pre-registrada: Cierto / Mito / Depende."""
    if gana_dinero(res_eeuu) and gana_dinero(res_world):
        return "Cierto"
    if pierde_dinero(res_eeuu) and pierde_dinero(res_world) and not protege(res_eeuu) and not protege(res_world):
        return "Mito"
    return "Depende"


# --- Impuestos de un ETF (sensibilidad) -------------------------------------------------------------

def simular_impuestos(fechas: pd.DatetimeIndex, p: np.ndarray, g: np.ndarray, pos: np.ndarray, t0: int,
                      f: int, tramos, coste: float = COSTE, capital: float = CAPITAL) -> float:
    """Dinero final neto de impuestos de una estrategia de todo dentro / todo fuera en un ETF.

    Reglas (pre-registro y su aclaración; guía fiscal de la CNMV de enero de 2026):
    - Ganancia de una venta = importe neto de la venta − coste de compra (con la comisión). Se paga
      en la venta, como diferencia de cuota de la base del ahorro del año natural.
    - Las pérdidas se compensan con ganancias posteriores del año en que se integran y de los 4
      siguientes (las más antiguas primero). No se compensan con intereses. Una pérdida no devuelve
      el impuesto de una ganancia anterior del mismo año.
    - Norma de los dos meses: si tras una venta con pérdida se recompra antes de 2 meses, la pérdida
      se integra al vender lo recomprado.
    - Intereses: tributan en su año; se pagan al pasar a bolsa, en la última sesión del año si sigue
      en efectivo, o al final. Un saldo de intereses negativo en el año no se compensa.
    - Al final se liquida sin coste de salida y se tributa.
    Para Quedarse se pasa pos = 1 en toda la ventana.
    """
    anos = fechas.year
    est = {"bolsa": False, "unidades": 0.0, "base_coste": 0.0, "caja": capital, "int_pend": 0.0,
           "ano": anos[t0], "gpp": 0.0, "rcm": 0.0, "bolsa_perd": [], "pendiente": None, "diferida": 0.0}

    def cuota(e):
        return savings_tax(e["gpp"] + max(e["rcm"], 0.0), tramos)

    def nuevo_ano(k):
        if anos[k] != est["ano"]:
            est.update(ano=anos[k], gpp=0.0, rcm=0.0)

    def tributar_intereses():
        antes = cuota(est)
        est["rcm"] += est["int_pend"]
        est["int_pend"] = 0.0
        est["caja"] -= max(cuota(est) - antes, 0.0)

    def comprar(k):
        tributar_intereses()
        if est["pendiente"] is not None:
            fecha_venta, perdida, ano_venta = est["pendiente"]
            if fechas[k] < fecha_venta + pd.DateOffset(months=2):
                est["diferida"] += perdida
            else:
                est["bolsa_perd"].append([ano_venta, perdida])
            est["pendiente"] = None
        est["base_coste"] = est["caja"]
        est["unidades"] = est["caja"] * (1 - coste) / p[k]
        est["caja"] = 0.0
        est["bolsa"] = True

    def vender(k, c):
        neto = est["unidades"] * p[k] * (1 - c)
        ganancia = neto - est["base_coste"]
        if est["diferida"]:
            est["bolsa_perd"].append([anos[k], est["diferida"]])
            est["diferida"] = 0.0
        if ganancia > 0:
            for perd in sorted(est["bolsa_perd"], key=lambda x: x[0]):
                if perd[0] >= anos[k] - 4 and perd[1] > 0 and ganancia > 0:
                    usada = min(perd[1], ganancia)
                    perd[1] -= usada
                    ganancia -= usada
            est["bolsa_perd"] = [x for x in est["bolsa_perd"] if x[1] > 0 and x[0] >= anos[k] - 4]
            antes = cuota(est)
            est["gpp"] += ganancia
            neto -= cuota(est) - antes
        elif ganancia < 0:
            est["pendiente"] = (fechas[k], -ganancia, anos[k])
        est.update(caja=neto, unidades=0.0, base_coste=0.0, bolsa=False)

    if pos[t0] == 1:
        comprar(t0)
    for k in range(t0 + 1, f + 1):
        nuevo_ano(k)
        if not est["bolsa"]:
            crec = g[k] / g[k - 1]
            est["int_pend"] += est["caja"] * (crec - 1)
            est["caja"] *= crec
        if k == f:
            break
        if pos[k] != pos[k - 1]:
            comprar(k) if pos[k] == 1 else vender(k, coste)
        if not est["bolsa"] and anos[k + 1] != anos[k]:
            tributar_intereses()
    if est["bolsa"]:
        vender(f, 0.0)
    else:
        tributar_intereses()
    return est["caja"]


# --- Ejecución ---------------------------------------------------------------------------------------

def _pct(x: float, d: int = 1, signo: bool = False) -> str:
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else (f"{x:+.{d}%}" if signo else f"{x:.{d}%}")


def imprimir_resumen(nombre: str, res: dict) -> None:
    print(f"## {nombre}")
    print(f"Ventanas: {res['n_ventanas']}  Empates: {res['n_empates']}")
    print(f"Dinero: Media200 gana en {_pct(res['pct_gana'])}  mediana del exceso {_pct(res['mediana'], 2, True)}  "
          f"p5 {_pct(res['p5'], 2, True)}  p95 {_pct(res['p95'], 2, True)}")
    print(f"   mejor {_pct(res['mejor'], 2, True)} (inicio {res['inicio_mejor']:%Y-%m})  "
          f"peor {_pct(res['peor'], 2, True)} (inicio {res['inicio_peor']:%Y-%m})  -> {zona_dinero(res)}")
    print(f"Protección: mejora > 0 en {_pct(res['pct_protege'])}  mediana {res['mediana_mejora'] * 100:+.2f} pp  "
          f"p5 {res['p5_mejora'] * 100:+.2f} pp  p95 {res['p95_mejora'] * 100:+.2f} pp  -> "
          f"{'protege' if protege(res) else 'no protege'}")
    print(f"Caída máxima mediana: Media200 {_pct(res['mediana_dd_media'])}  mezcla {_pct(res['mediana_dd_mezcla'])}  "
          f"Quedarse {_pct(res['mediana_dd_quedarse'])}")
    print(f"Tiempo fuera (mediana) {_pct(res['mediana_fuera'])}  operaciones al año (mediana) "
          f"{res['mediana_operaciones_ano']:.1f}\n")


def caso_principal(series: dict) -> dict:
    """Caso principal en las dos series: {clave: (df, resumen)}."""
    out = {}
    for clave, (p, g) in series.items():
        df = analizar(p, g, posicion(p, MEDIA))
        out[clave] = (df, resumen(df))
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # en Windows, redirigido a un archivo, sería cp1252
    RESULTADOS.mkdir(exist_ok=True)
    series = {"eeuu": cargar_eeuu(), "world": cargar_world()}
    principal = caso_principal(series)
    print(f"# Caso principal: media de {MEDIA} sesiones, revisión diaria, coste {COSTE:.2%}, ventanas de {ANOS} años\n")
    for clave, nombre in (("eeuu", "EE. UU."), ("world", "World")):
        df, res = principal[clave]
        df.to_csv(RESULTADOS / f"principal_{clave}.csv", index=False, float_format="%.6f")
        imprimir_resumen(nombre, res)
    print(f"Veredicto según la regla: {veredicto(principal['eeuu'][1], principal['world'][1])}\n")


if __name__ == "__main__":
    main()
