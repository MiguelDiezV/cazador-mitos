"""Mito 04: contraste de la corrección del EUR/USD (definido en informe.md, sección 6; no decide).

Caso principal de World con cuatro versiones de los datos:
1. antes: EUR/USD de antes de la corrección (Yahoo; FRED antes de dic-2003, en las fechas sin
   Yahoo y donde Yahoo se aleja más de un 2 % de FRED).
2. fred: EUR/USD corregido (`inversion_lab.data.combine_fx`), el de las cifras del informe.
3. yahoo_desplazado: Yahoo de la sesión siguiente desde el 1 nov 2010 (el último día, el último
   Yahoo); Yahoo del mismo día desde dic-2003 hasta el 31 oct 2010; FRED antes, en las fechas sin
   Yahoo y donde el valor usado se aleja más de un 2 % del FRED del mismo día.
4. eunl: ETF EUNL.DE (Xetra, EUR, sin conversión), con su calendario.

Las tres de World se construyen igual que `build_dataset` de inversion-lab: precio en USD de
`precios_usd.csv` dividido por el EUR/USD alineado al calendario de días laborables (`align`).
Las cuatro se comparan en las ventanas que empiezan de feb 2011 a dic 2016, y las de World también
en todas sus ventanas.

Uso: python mitos/04_media_200/contraste_divisa.py  (escribe resultados/contraste_divisa.csv)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analisis import (FECHA_FIN_WORLD, RESULTADOS, analizar, posicion, protege,  # noqa: E402
                      resumen, zona_dinero)
from inversion_lab.data import (PROCESSED_DIR, RAW_DIR, align, cash_index, combine_fx,  # noqa: E402
                                cut_series, get_euro_overnight, get_series, load_prices)

DESPLAZADO_DESDE = pd.Timestamp("2010-11-01")
MISMAS_DESDE, MISMAS_HASTA = pd.Timestamp("2011-02-01"), pd.Timestamp("2016-12-31")
TOL = 0.02
UMBRAL_PUNTOS = 0.10  # regla fijada antes de calcular: > 10 puntos entre versiones = no firme


def leer_raw(nombre: str) -> pd.Series:
    df = pd.read_csv(RAW_DIR / nombre, parse_dates=["date"])
    return df.set_index("date")["close"].astype(float).sort_index()


def fx_antes(yahoo: pd.Series, fred: pd.Series, tol: float = TOL) -> pd.Series:
    """El `combine_fx` de antes de la corrección (inversion-lab 1355041)."""
    idx = yahoo.index.union(fred.index)
    y, f = yahoo.reindex(idx), fred.reindex(idx)
    malo = (y - f).abs() / f > tol
    return y.where(~malo & y.notna(), f).dropna()


def fx_desplazado(yahoo: pd.Series, fred: pd.Series, desde: pd.Timestamp = DESPLAZADO_DESDE,
                  tol: float = TOL) -> pd.Series:
    """Yahoo de la sesión siguiente desde `desde` (el último día, el último Yahoo), Yahoo del mismo
    día antes; FRED antes de Yahoo, en las fechas sin Yahoo y donde se aleja más de tol de FRED."""
    siguiente = yahoo.shift(-1).fillna(yahoo.iloc[-1])
    y = yahoo.where(yahoo.index < desde, siguiente)
    idx = y.index.union(fred.index)
    y, f = y.reindex(idx), fred.reindex(idx)
    malo = (y - f).abs() / f > tol
    return y.where(~malo & y.notna(), f).dropna()


def world_eur(fx: pd.Series, usd: pd.Series) -> pd.Series:
    """MSCI World en EUR como en build_dataset: USD / EUR/USD alineado (máx. 5 días de relleno),
    hasta el último tipo conocido; luego como cargar_world (sin NaN, hasta FECHA_FIN_WORLD)."""
    fx_al = align(fx, usd.index)
    eur = (usd / fx_al).loc[: fx_al.last_valid_index()]
    return cut_series(eur.dropna(), FECHA_FIN_WORLD, "MSCI World (EUR)").rename("world")


def versiones() -> dict[str, pd.Series]:
    yahoo, fred = leer_raw("EURUSD_X.csv"), leer_raw("FRED_DEXUSEU.csv")
    usd = pd.read_csv(PROCESSED_DIR / "precios_usd.csv", parse_dates=["date"], index_col="date")["world"]
    out = {"antes": world_eur(fx_antes(yahoo, fred), usd),
           "fred": world_eur(combine_fx(yahoo, fred, {}), usd),
           "yahoo_desplazado": world_eur(fx_desplazado(yahoo, fred), usd)}
    # La versión FRED tiene que ser exactamente la que usa el informe.
    publicado = cut_series(load_prices()["world"].dropna(), FECHA_FIN_WORLD, "MSCI World (EUR)")
    if not (out["fred"].index.equals(publicado.index) and np.allclose(out["fred"], publicado, rtol=1e-12, atol=0)):
        raise RuntimeError("La versión FRED no coincide con load_prices()['world']")
    eunl, _ = get_series("EUNL.DE", start="2009-01-01")
    out["eunl"] = cut_series(eunl.dropna(), FECHA_FIN_WORLD, "EUNL.DE").rename("eunl")
    return out


def fila(version: str, ventanas: str, df: pd.DataFrame) -> dict:
    r = resumen(df)
    return {"version": version, "ventanas": ventanas, "n_ventanas": r["n_ventanas"], "n_empates": r["n_empates"],
            "pct_gana": r["pct_gana"], "mediana": r["mediana"], "pct_protege": r["pct_protege"],
            "mediana_mejora": r["mediana_mejora"], "dinero": zona_dinero(r), "protege": protege(r),
            "primer_inicio": df["inicio"].min().date(), "ultimo_inicio": df["inicio"].max().date()}


def contraste(series: dict[str, pd.Series], tipos: pd.Series) -> pd.DataFrame:
    filas = []
    for nombre, p in series.items():
        df = analizar(p, cash_index(tipos, p.index), posicion(p))
        mismas = df[(df["inicio"] >= MISMAS_DESDE) & (df["inicio"] <= MISMAS_HASTA)].reset_index(drop=True)
        filas.append(fila(nombre, "feb 2011 - dic 2016", mismas))
        if nombre != "eunl":
            filas.append(fila(nombre, "todas", df))
    return pd.DataFrame(filas)


def firme(tabla: pd.DataFrame) -> tuple[bool, float, bool]:
    """Regla del informe sobre las ventanas comunes: (firme, rango de % protege, cambia la zona)."""
    m = tabla[tabla["ventanas"] == "feb 2011 - dic 2016"]
    rango = float(m["pct_protege"].max() - m["pct_protege"].min())
    cambia_zona = m["protege"].nunique() > 1
    return (rango <= UMBRAL_PUNTOS and not cambia_zona), rango, cambia_zona


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    series = versiones()
    tabla = contraste(series, get_euro_overnight())
    meses = tabla[tabla["ventanas"] == "feb 2011 - dic 2016"][["primer_inicio", "ultimo_inicio", "n_ventanas"]]
    if meses.drop_duplicates().shape[0] != 1:
        raise RuntimeError(f"Las versiones no tienen las mismas ventanas comunes:\n{meses}")
    tabla.to_csv(RESULTADOS / "contraste_divisa.csv", index=False, float_format="%.6f")
    with pd.option_context("display.width", 200):
        print(tabla.to_string(index=False, formatters={
            "pct_gana": "{:.1%}".format, "mediana": "{:+.2%}".format, "pct_protege": "{:.1%}".format,
            "mediana_mejora": lambda x: f"{x * 100:+.2f} pp"}))
    es_firme, rango, cambia = firme(tabla)
    print(f"\nRango del % en que protege en las ventanas comunes: {rango * 100:.1f} puntos; "
          f"cambia la zona de protección: {cambia} -> protección en World {'firme' if es_firme else 'NO firme'}")


if __name__ == "__main__":
    main()
