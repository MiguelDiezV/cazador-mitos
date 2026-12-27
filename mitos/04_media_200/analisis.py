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


# --- Sensibilidad (28 variantes pre-registradas) -------------------------------------------------

def variantes() -> list[dict]:
    """Bloque 1: media × revisión × años (EE. UU. 12, World 6). Bloque 2: una sola cosa cambiada."""
    out = []
    for serie, anos_lista in (("eeuu", (10, 20)), ("world", (10,))):
        for n in (100, 200, 300):
            for revision in ("diaria", "mensual"):
                for anos in anos_lista:
                    out.append({"bloque": 1, "serie": serie, "media": n, "revision": revision, "anos": anos,
                                "cambio": "—"})
    base = {"bloque": 2, "media": MEDIA, "revision": "diaria", "anos": ANOS}
    for serie in ("eeuu", "world"):
        out += [base | {"serie": serie, "cambio": "coste 0 %", "coste": 0.0},
                base | {"serie": serie, "cambio": "coste 0,50 %", "coste": 0.005},
                base | {"serie": serie, "cambio": "ejecución 5 sesiones más tarde", "retraso": 5},
                base | {"serie": serie, "cambio": "efectivo al 0 %", "efectivo0": True}]
    out += [base | {"serie": "eeuu", "cambio": "señal con ^GSPC sin dividendos", "gspc": True},
            base | {"serie": "world", "cambio": "impuestos de un ETF", "impuestos": True}]
    return out


def ventanas_gspc(precios: pd.Series, gspc: pd.Series, anos: int = ANOS) -> pd.DataFrame:
    """Ventanas del caso principal con al menos MIN_PREVIAS cierres de ^GSPC antes del inicio."""
    v = ventanas(precios, anos)
    previas = gspc.dropna().index.searchsorted(v["inicio"], side="left")
    return v[previas >= MIN_PREVIAS].reset_index(drop=True)


def tramos_ahorro() -> list:
    from inversion_lab.config import load_config
    return load_config()["fiscalidad"]["tramos_ahorro"]


def analizar_impuestos(precios: pd.Series, efectivo: pd.Series, pos: np.ndarray, v: pd.DataFrame,
                       tramos, coste: float = COSTE) -> pd.Series:
    """Exceso neto de impuestos (ETF) en cada ventana: Media200 frente a Quedarse (pos = 1)."""
    fechas, p, g = precios.index, precios.to_numpy(float), efectivo.to_numpy(float)
    uno = np.ones(len(p))
    ex = [simular_impuestos(fechas, p, g, pos, t0, f, tramos, coste) /
          simular_impuestos(fechas, p, g, uno, t0, f, tramos, coste) - 1 for t0, f in zip(v["t0"], v["f"])]
    return pd.Series(ex, index=v.index)


def sensibilidad(series: dict, gspc: pd.Series | None = None, lista: list[dict] | None = None) -> pd.DataFrame:
    """Una fila por variante: dinero, protección y su clasificación en cada serie."""
    filas = []
    for var in (variantes() if lista is None else lista):
        p, g = series[var["serie"]]
        coste = var.get("coste", COSTE)
        efectivo = None if var.get("efectivo0") else g
        nota = ""
        if var.get("gspc"):
            pos = posicion(p, var["media"], d=deseada_otra_serie(p.index, gspc, var["media"]))
            v = ventanas_gspc(p, gspc, var["anos"])
            ref = resumen(analizar(p, g, posicion(p, var["media"]), var["anos"], coste, v=v), var["anos"])
            nota = (f"mismas {len(v)} ventanas con la señal de French: gana {ref['pct_gana']:.1%}, "
                    f"mediana {ref['mediana']:+.2%}, protege {ref['pct_protege']:.1%} ({ref['mediana_mejora'] * 100:+.2f} pp)")
        else:
            pos = posicion(p, var["media"], var["revision"], var.get("retraso", 0))
            v = ventanas(p, var["anos"])
        df = analizar(p, efectivo, pos, var["anos"], coste, v=v)
        if var.get("impuestos"):
            df["exceso"] = analizar_impuestos(p, g, pos, v, tramos_ahorro(), coste).to_numpy()
            nota = "dinero neto de impuestos (capital 10.000 €); la protección es la de antes de impuestos"
        r = resumen(df, var["anos"])
        filas.append({**{k: var.get(k, "") for k in ("bloque", "serie", "media", "revision", "anos", "cambio")},
                      "n_ventanas": r["n_ventanas"], "n_empates": r["n_empates"], "pct_gana": r["pct_gana"],
                      "mediana": r["mediana"], "p5": r["p5"], "p95": r["p95"], "pct_protege": r["pct_protege"],
                      "mediana_mejora": r["mediana_mejora"], "mediana_fuera": r["mediana_fuera"],
                      "operaciones_ano": r["mediana_operaciones_ano"], "dinero": zona_dinero(r),
                      "protege": protege(r), "nota": nota})
    return pd.DataFrame(filas)


# --- Se informa, no decide -------------------------------------------------------------------------

def caminos_completos(precios: pd.Series, efectivo: pd.Series, pos: np.ndarray, desde: int,
                      coste: float = COSTE) -> pd.DataFrame:
    """Valor diario de Quedarse, Media200 y la mezcla (w = fracción en bolsa de todo el periodo) desde
    el cierre de `desde` hasta el final, con capital 1 antes de la compra inicial."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    f = len(p) - 1
    q = pos[desde:f]
    rm, rc = p[desde + 1:] / p[desde:f], g[desde + 1:] / g[desde:f]
    cambios = np.r_[q[1:] != q[:-1], False]
    k0 = (1 - coste) if q[0] == 1 else 1.0
    media = k0 * np.cumprod(np.where(q == 1, rm, rc) * np.where(cambios, 1 - coste, 1.0))
    w = q.mean()
    idx = precios.index[desde:]
    return pd.DataFrame({"quedarse": (1 - coste) * p[desde:] / p[desde],
                         "media200": np.r_[k0, media],
                         "mezcla": np.r_[1.0, np.cumprod(w * rm + (1 - w) * rc)],
                         "efectivo": g[desde:] / g[desde]}, index=idx)


def estadisticas(caminos: pd.DataFrame) -> pd.DataFrame:
    """CAGR, volatilidad anual, Sharpe (exceso diario sobre el efectivo, anualizado con las sesiones
    por año de la serie) y caída máxima de cada estrategia."""
    anos = (caminos.index[-1] - caminos.index[0]).days / 365.25
    por_ano = (len(caminos) - 1) / anos
    r = caminos.pct_change().dropna()
    filas = {}
    for col in ("quedarse", "media200", "mezcla"):
        ex = r[col] - r["efectivo"]
        filas[col] = {"cagr": (caminos[col].iloc[-1] / caminos[col].iloc[0]) ** (1 / anos) - 1,
                      "volatilidad": r[col].std() * np.sqrt(por_ano),
                      "sharpe": ex.mean() / ex.std() * np.sqrt(por_ano),
                      "caida_maxima": caida_maxima(np.r_[1.0, caminos[col].to_numpy()])}
    return pd.DataFrame(filas).T


def salidas(precios: pd.Series, efectivo: pd.Series, pos: np.ndarray, desde: int, coste: float = COSTE) -> dict:
    """Cada salida (venta al cierre de s) con su siguiente entrada (compra al cierre de e): se vuelve a
    entrar más barato si (1 − coste)² · G_e/G_s > P_e/P_s, es decir, si salir y volver deja más
    participaciones que haberse quedado, contando interés y los dos costes."""
    p, g = precios.to_numpy(float), efectivo.to_numpy(float)
    q = pos[desde:]
    k = np.arange(desde + 1, len(p))
    ventas = k[(pos[k] == 0) & (pos[k - 1] == 1)]
    compras = k[(pos[k] == 1) & (pos[k - 1] == 0)]
    pares = [(s, compras[compras > s][0]) for s in ventas if (compras > s).any()]
    mas_barato = [(1 - coste) ** 2 * g[e] / g[s] > p[e] / p[s] for s, e in pares]
    ventaja = [(1 - coste) ** 2 * (g[e] / g[s]) / (p[e] / p[s]) - 1 for s, e in pares]
    return {"salidas": len(ventas), "con_reentrada": len(pares), "pct_mas_barato": float(np.mean(mas_barato)),
            "mediana_ventaja": float(np.median(ventaja)), "anos": (precios.index[-1] - precios.index[desde]).days / 365.25,
            "pct_fuera": float(1 - np.nanmean(q[:-1]))}


CRISIS = {  # fijadas al escribir el código, antes de calcular
    "1929–32": ("1929-09-01", "1932-07-31"), "1937": ("1937-03-01", "1938-03-31"),
    "1973–74": ("1973-01-01", "1974-12-31"), "1987": ("1987-08-01", "1987-12-31"),
    "2000–02": ("2000-03-01", "2002-10-31"), "2008": ("2007-10-01", "2009-03-31"),
    "2020": ("2020-02-01", "2020-04-30"), "2022": ("2022-01-01", "2022-10-31"),
}


def crisis(caminos: pd.DataFrame, pos: pd.Series) -> pd.DataFrame:
    """En cada episodio: rentabilidad y caída máxima de Quedarse y Media200 (del último cierre anterior
    al episodio al último cierre del episodio) y % de sesiones fuera."""
    filas = []
    for nombre, (a, b) in CRISIS.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        antes = caminos.index[caminos.index < a]
        if len(antes) == 0 or caminos.index[-1] < b:
            continue
        tramo = caminos.loc[antes[-1]:b]
        fila = {"crisis": nombre, "desde": tramo.index[0].date(), "hasta": tramo.index[-1].date()}
        for col in ("quedarse", "media200"):
            c = tramo[col].to_numpy()
            fila[f"rent_{col}"] = c[-1] / c[0] - 1
            fila[f"caida_{col}"] = caida_maxima(c)
        fila["pct_fuera"] = float(1 - pos.loc[tramo.index[:-1]].mean())
        filas.append(fila)
    return pd.DataFrame(filas)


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


def publicado_igual(path: Path, df: pd.DataFrame) -> bool | None:
    """¿El CSV ya publicado coincide con df (6 decimales)? None si aún no existe."""
    if not path.exists():
        return None
    antes = pd.read_csv(path, parse_dates=["inicio", "fin"])
    if antes.shape != df.shape or list(antes.columns) != list(df.columns):
        return False
    if not antes[["inicio", "fin"]].equals(df[["inicio", "fin"]]):
        return False
    num = df.columns.drop(["inicio", "fin"])
    return bool(np.allclose(antes[num].to_numpy(float), df[num].to_numpy(float), rtol=0, atol=5e-7))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # en Windows, redirigido a un archivo, sería cp1252
    RESULTADOS.mkdir(exist_ok=True)
    series = {"eeuu": cargar_eeuu(), "world": cargar_world()}
    principal = caso_principal(series)
    print(f"# Caso principal: media de {MEDIA} sesiones, revisión diaria, coste {COSTE:.2%}, ventanas de {ANOS} años\n")
    for clave, nombre in (("eeuu", "EE. UU."), ("world", "World")):
        df, res = principal[clave]
        path = RESULTADOS / f"principal_{clave}.csv"
        if publicado_igual(path, df) is False:
            raise RuntimeError(f"{path.name} no coincide con el caso principal ya publicado")
        df.to_csv(path, index=False, float_format="%.6f")
        imprimir_resumen(nombre, res)
    print(f"Veredicto según la regla: {veredicto(principal['eeuu'][1], principal['world'][1])}\n")

    from inversion_lab.data import get_series
    gspc, fuente = get_series("^GSPC", start="1928-01-01")
    sens = sensibilidad(series, gspc.loc[:FECHA_FIN_EEUU])
    sens.to_csv(RESULTADOS / "sensibilidad.csv", index=False, float_format="%.6f")
    print(f"# Sensibilidad (28 variantes pre-registradas; ^GSPC de {fuente})\n")
    with pd.option_context("display.width", 250, "display.max_colwidth", 120):
        print(sens.drop(columns="nota").to_string(index=False, formatters={
            "pct_gana": "{:.1%}".format, "mediana": "{:+.2%}".format, "p5": "{:+.2%}".format, "p95": "{:+.2%}".format,
            "pct_protege": "{:.1%}".format, "mediana_mejora": lambda x: f"{x * 100:+.2f} pp",
            "mediana_fuera": "{:.1%}".format, "operaciones_ano": "{:.1f}".format}))
        print(sens.loc[sens["nota"] != "", ["serie", "cambio", "nota"]].to_string(index=False))
    print(pd.crosstab(sens["dinero"], sens["protege"]).to_string(), "\n")

    print("# Se informa, no decide (periodo completo desde la primera sesión de la primera ventana)\n")
    filas_est, filas_sal, filas_cri = [], [], []
    for clave, (p, g) in series.items():
        pos = posicion(p, MEDIA)
        desde = int(ventanas(p)["t0"].iloc[0])
        cam = caminos_completos(p, g, pos, desde)
        est = estadisticas(cam).reset_index(names="estrategia").assign(serie=clave)
        filas_est.append(est)
        filas_sal.append({"serie": clave, **salidas(p, g, pos, desde)})
        filas_cri.append(crisis(cam, pd.Series(pos, index=p.index)).assign(serie=clave))
    est = pd.concat(filas_est)
    sal = pd.DataFrame(filas_sal)
    cri = pd.concat(filas_cri)
    est.to_csv(RESULTADOS / "estadisticas.csv", index=False, float_format="%.6f")
    sal.to_csv(RESULTADOS / "salidas.csv", index=False, float_format="%.6f")
    cri.to_csv(RESULTADOS / "crisis.csv", index=False, float_format="%.6f")
    print(est.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")
    print(sal.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")
    print(cri.to_string(index=False, float_format=lambda x: f"{x:+.3f}"), "\n")

    print("# Contraste con Faber (1901–2012, mensual, sin costes): EE. UU. de 1927 a 2012\n")
    con = contraste_literatura(*series["eeuu"])
    con.to_csv(RESULTADOS / "contraste_literatura.csv", index=False, float_format="%.6f")
    print(con.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")


def contraste_literatura(precios: pd.Series, efectivo: pd.Series, hasta: str = "2012-12-31") -> pd.DataFrame:
    """Periodo completo de EE. UU. hasta `hasta`, revisión mensual y diaria, con y sin costes."""
    desde = int(ventanas(precios)["t0"].iloc[0])
    p = precios[:hasta]
    g = efectivo.loc[p.index]
    filas = []
    for revision in ("mensual", "diaria"):
        for coste in (0.0, COSTE):
            e = estadisticas(caminos_completos(p, g, posicion(p, MEDIA, revision), desde, coste))
            filas.append({"revision": revision, "coste": coste, "desde": p.index[desde].date(), "hasta": p.index[-1].date(),
                          **{f"{m}_{k}": e.loc[k, m] for k in ("quedarse", "media200")
                             for m in ("cagr", "volatilidad", "caida_maxima")}})
    return pd.DataFrame(filas)


if __name__ == "__main__":
    main()
