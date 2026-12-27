"""Mito 04: cálculos definidos DESPUÉS de ver los resultados (27 dic 2026). No deciden nada.

1. Dinero de Media200 frente a la mezcla fija: w_media / w_mezcla − 1 por ventana, en las dos series
   (caso principal). % de ventanas en que Media200 acaba con más dinero y mediana.
2. Por qué los impuestos de un ETF casi no cambian el exceso (World, variante "impuestos de un ETF"):
   en cada ventana, el % del dinero final antes de impuestos que se va en impuestos, para cada
   estrategia: 1 − neto / bruto, con bruto = CAPITAL · w (simular, sin impuestos) y neto =
   simular_impuestos. Incluye lo que deja de rendir el impuesto pagado durante la ventana.

Uso: python mitos/04_media_200/posteriores.py  (escribe resultados/posterior_*.csv)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analisis import (CAPITAL, RESULTADOS, analizar, cargar_eeuu, cargar_world, posicion,  # noqa: E402
                      simular_impuestos, tramos_ahorro, ventanas)


def media_frente_a_mezcla(df: pd.DataFrame) -> dict:
    ex = df["w_media"] / df["w_mezcla"] - 1
    return {"n_ventanas": len(ex), "pct_gana": float((ex > 0).mean()), "mediana": float(ex.median()),
            "p5": float(ex.quantile(0.05)), "p95": float(ex.quantile(0.95))}


def impuestos_por_ventana(precios: pd.Series, efectivo: pd.Series, pos: np.ndarray, tramos) -> pd.DataFrame:
    fechas, p, g = precios.index, precios.to_numpy(float), efectivo.to_numpy(float)
    v = ventanas(precios)
    df = analizar(precios, efectivo, pos, v=v)
    uno = np.ones(len(p))
    neto_m = [simular_impuestos(fechas, p, g, pos, t0, f, tramos) for t0, f in zip(v["t0"], v["f"])]
    neto_q = [simular_impuestos(fechas, p, g, uno, t0, f, tramos) for t0, f in zip(v["t0"], v["f"])]
    out = pd.DataFrame({"inicio": v["inicio"], "bruto_media": CAPITAL * df["w_media"],
                        "neto_media": neto_m, "bruto_quedarse": CAPITAL * df["w_quedarse"], "neto_quedarse": neto_q})
    out["imp_media"] = 1 - out["neto_media"] / out["bruto_media"]
    out["imp_quedarse"] = 1 - out["neto_quedarse"] / out["bruto_quedarse"]
    out["exceso_antes"] = out["bruto_media"] / out["bruto_quedarse"] - 1
    out["exceso_despues"] = out["neto_media"] / out["neto_quedarse"] - 1
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    series = {"eeuu": cargar_eeuu(), "world": cargar_world()}
    filas = []
    for clave, (p, g) in series.items():
        df = analizar(p, g, posicion(p))
        filas.append({"serie": clave, **media_frente_a_mezcla(df)})
    mezcla = pd.DataFrame(filas)
    mezcla.to_csv(RESULTADOS / "posterior_mezcla.csv", index=False, float_format="%.6f")
    print("# Media200 frente a la mezcla fija (w_media / w_mezcla − 1)\n")
    print(mezcla.to_string(index=False, float_format=lambda x: f"{x:.4f}"), "\n")

    p, g = series["world"]
    imp = impuestos_por_ventana(p, g, posicion(p), tramos_ahorro())
    imp.to_csv(RESULTADOS / "posterior_impuestos.csv", index=False, float_format="%.6f")
    print("# Impuestos del ETF (World), % del dinero final antes de impuestos\n")
    print(imp[["imp_media", "imp_quedarse", "exceso_antes", "exceso_despues"]].describe(
        percentiles=[0.05, 0.5, 0.95]).to_string(float_format=lambda x: f"{x:.4f}"))
    print(f"\nVentanas en que Media200 paga una parte mayor que Quedarse: {(imp['imp_media'] > imp['imp_quedarse']).mean():.1%}")


if __name__ == "__main__":
    main()
