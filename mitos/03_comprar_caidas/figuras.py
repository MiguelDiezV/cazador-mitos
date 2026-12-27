"""Mito 03: figuras del informe.

exceso_por_inicio.png: exceso de esperar a la caída frente a DCA, por mes de inicio (caso principal,
leído de resultados/principal_*.csv).
ventaja_por_espera.png: cuánto más barato compró cada aportación que esperó, según lo que esperó
(diagnóstico añadido después de ver el resultado; recalculado con analisis.ventaja_compra).

Uso (desde la raíz del repo): python mitos/03_comprar_caidas/figuras.py
"""

import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from analisis import (  # noqa: E402
    ANOS,
    FECHA_FIN_EEUU,
    FECHA_FIN_WORLD,
    TRAMOS_ESPERA,
    UMBRAL,
    cargar_eeuu,
    cargar_world,
    resumen_ventaja,
    senal_caida,
    ventaja_compra,
)
from inversion_lab.fmt import num, pct  # noqa: E402
from inversion_lab.report import COLOR_A, COLOR_B, INK, INK_2, NEUTRAL, _style  # noqa: E402

CARPETA = Path(__file__).parent
RESULTADOS = CARPETA / "resultados"
FIGURAS = CARPETA / "figuras"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
NOMBRES = {"eeuu": "EE. UU. (French, USD)", "world": "MSCI World (EUR)"}


def _mes(t: pd.Timestamp) -> str:
    return f"{MESES[t.month - 1]} {t.year}"


def _fecha(s: str) -> str:
    t = pd.Timestamp(s)
    return f"{t.day} {MESES[t.month - 1]} {t.year}"


def _guardar(fig, pie: str, path: Path) -> None:
    """Guarda con el pie partido en líneas que no pasan del borde derecho de los ejes y sus títulos
    (si el pie fuese más ancho, bbox_inches="tight" dejaría un hueco blanco a la derecha)."""
    fig.tight_layout()
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    derecha = max(a.get_tightbbox(r).x1 for a in fig.axes)
    for t in fig.texts:  # suptitle
        derecha = max(derecha, t.get_window_extent(r).x1)
    izquierda = fig.transFigure.transform((0.01, 0))[0]
    parrafos = pie.split("\n")
    for ancho in range(200, 40, -2):
        texto = fig.text(0.01, -0.01, "\n".join(textwrap.fill(x, ancho) for x in parrafos), ha="left",
                         va="top", fontsize=8, color=INK_2, linespacing=1.4)
        if texto.get_window_extent(r).x1 <= derecha:
            break
        texto.remove()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _pct_eje(v, _=None) -> str:
    return f"{num(v, 0)} %"


def fig_exceso_por_inicio(dfs: dict[str, pd.DataFrame], path: Path) -> None:
    """Exceso por mes de inicio: gana (naranja), pierde (azul) y empate (gris, ×)."""
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 6.6), gridspec_kw={"height_ratios": [1.6, 1]})
    resumenes = {}
    for ax, (clave, df) in zip(axes, dfs.items()):
        x = pd.to_datetime(df["inicio"])
        y = df["exceso"].to_numpy() * 100
        gana, pierde, empate = y > 0, y < 0, y == 0
        sin = y[~empate]
        resumenes[clave] = ((sin > 0).mean(), np.median(sin))
        ax.axhline(0, color=INK_2, lw=1)
        ax.scatter(x[pierde], y[pierde], s=7, color=COLOR_A, lw=0, label=f"esperar pierde ({pierde.sum()})")
        ax.scatter(x[gana], y[gana], s=7, color=COLOR_B, lw=0, label=f"esperar gana ({gana.sum()})")
        if empate.any():
            ax.scatter(x[empate], y[empate], s=16, color=NEUTRAL, marker="x", lw=1,
                       label=f"empate: siempre en caída, invierte igual que DCA ({empate.sum()})")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(_pct_eje))
        ax.set_ylabel("exceso frente a DCA", color=INK_2, fontsize=9)
        pg, med = resumenes[clave]
        _style(ax, f"{NOMBRES[clave]}: gana en el {pct(pg, 1)} de las ventanas; mediana {pct(med / 100, 1, sign=True)}")
        ax.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor=INK, markerscale=1.6)
    axes[-1].set_xlabel("mes de inicio de la ventana de 10 años", color=INK_2, fontsize=9)
    fig.suptitle("Esperar a una caída del 10 % frente a aportar cada mes (DCA): dinero final, por ventana",
                 x=0.01, ha="left", fontsize=12, color=INK)
    us, w = dfs["eeuu"], dfs["world"]
    _guardar(fig, (
        f"Exceso = dinero final esperando / dinero final con DCA − 1. Ventanas de {ANOS} años, una por mes: "
        f"EE. UU. {len(us)} (inicios {_mes(pd.Timestamp(us['inicio'].iloc[0]))} – "
        f"{_mes(pd.Timestamp(us['inicio'].iloc[-1]))}), World {len(w)} "
        f"({_mes(pd.Timestamp(w['inicio'].iloc[0]))} – {_mes(pd.Timestamp(w['inicio'].iloc[-1]))}).\n"
        "Mientras espera, el dinero rinde la letra a 1 mes (EE. UU.) o EONIA/€STR (World). "
        "% y mediana sin empates. Sin costes ni impuestos.\n"
        f"Fuentes: Kenneth French (mercado con dividendos, hasta el {_fecha(FECHA_FIN_EEUU)}); MSCI World en EUR "
        f"(SPY + EFA antes de 2017, URTH después) y BCE, hasta el {_fecha(FECHA_FIN_WORLD)}."), path)


def fig_ventaja_por_espera(ventajas: dict[str, pd.DataFrame], path: Path) -> None:
    """Ventaja de compra de cada aportación que esperó frente a los meses que esperó."""
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.axhline(0, color=INK_2, lw=1)
    estilos = {"eeuu": (COLOR_A, "o", 9), "world": (COLOR_B, "D", 9)}
    for clave, v in ventajas.items():
        esp = v[v["estado"] == "espera"]
        color, marca, tam = estilos[clave]
        ax.scatter(esp["espera_meses"], esp["ventaja"] * 100, s=tam, marker=marca, color=color, alpha=0.6, lw=0,
                   label=f"{NOMBRES[clave]}: {len(esp)} aportaciones que esperaron")
    tablas = {clave: resumen_ventaja(v)[1] for clave, v in ventajas.items()}
    ymax = max((v.loc[v["estado"] == "espera", "ventaja"] * 100).max() for v in ventajas.values())
    for i, (a, b, nombre) in enumerate(TRAMOS_ESPERA):
        if i:
            ax.axvline(a, color=NEUTRAL, lw=0.8, ls=(0, (3, 2)))
        centro = (a + min(b, ax.get_xlim()[1] if np.isinf(b) else b)) / 2 if not np.isinf(b) else a + 12
        texto = "\n".join([nombre] + [f"{'EE. UU.' if c == 'eeuu' else 'World'}: {pct(t.iloc[i]['pct_ventaja_pos'], 0)}"
                                      for c, t in tablas.items()])
        ax.annotate(texto, (centro, 0.99), xycoords=("data", "axes fraction"), ha="center", va="top", fontsize=8.5,
                    color=INK)
    ax.set_xscale("symlog", linthresh=3, linscale=0.6)
    ax.set_xticks([0, 1, 2, 3, 6, 12, 24, 48, 96])
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: num(v, 0)))
    ax.set_xlim(0, None)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(_pct_eje))
    ax.set_ylim(None, ymax + 22)  # hueco para las etiquetas de los tramos, por encima de los puntos
    ax.set_xlabel("meses de espera hasta la caída del 10 % (escala logarítmica a partir de 3)", color=INK_2, fontsize=9)
    ax.set_ylabel("cuánto más barato compró (con interés)", color=INK_2, fontsize=9)
    _style(ax, "Las esperas cortas casi siempre compran más barato; las de más de 2 años, casi nunca")
    ax.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor=INK, markerscale=1.8)
    _guardar(fig, (
        "Una aportación por mes de toda la serie (sin ventanas); solo las que esperaron (no las que invirtieron "
        "el mismo día ni las que nunca vieron señal).\n"
        "Ventaja = (efectivo acumulado hasta la compra) / (precio de compra / precio del día de la aportación) − 1. "
        "Etiquetas: % de aportaciones con ventaja > 0 en cada tramo.\n"
        "Diagnóstico añadido después de ver el resultado principal: describe, no decide el veredicto."), path)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    FIGURAS.mkdir(exist_ok=True)
    dfs = {c: pd.read_csv(RESULTADOS / f"principal_{c}.csv") for c in ("eeuu", "world")}
    fig_exceso_por_inicio(dfs, FIGURAS / "exceso_por_inicio.png")
    ventajas = {}
    for clave, (p, g) in (("eeuu", cargar_eeuu()), ("world", cargar_world())):
        ventajas[clave] = ventaja_compra(p, g, senal_caida(p, UMBRAL))
    fig_ventaja_por_espera(ventajas, FIGURAS / "ventaja_por_espera.png")
    for clave, v in ventajas.items():
        print(clave, resumen_ventaja(v)[1].to_string(index=False))
    print("Figuras en", FIGURAS)


if __name__ == "__main__":
    main()
