"""Mito 04: figuras del informe, leídas de resultados/principal_*.csv (caso principal).

exceso_por_inicio.png: dinero final de Media200 frente a Quedarse, por mes de inicio.
dinero_y_proteccion.png: cada ventana con su protección (x) y su dinero (y): el intercambio.

Uso (desde la raíz del repo): python mitos/04_media_200/figuras.py
"""

import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from analisis import ANOS, COSTE, FECHA_FIN_EEUU, FECHA_FIN_WORLD, MEDIA  # noqa: E402
from inversion_lab.fmt import num, pct  # noqa: E402
from inversion_lab.report import COLOR_A, COLOR_B, INK, INK_2, NEUTRAL, _style  # noqa: E402

CARPETA = Path(__file__).parent
RESULTADOS = CARPETA / "resultados"
FIGURAS = CARPETA / "figuras"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
NOMBRES = {"eeuu": "EE. UU. (French, USD)", "world": "MSCI World (EUR)"}


def _mes(t) -> str:
    t = pd.Timestamp(t)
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


def _periodos(dfs: dict[str, pd.DataFrame]) -> str:
    us, w = dfs["eeuu"], dfs["world"]
    return (f"Ventanas de {ANOS} años, una por mes: EE. UU. {len(us)} (inicios {_mes(us['inicio'].iloc[0])}\u00a0– "
            f"{_mes(us['inicio'].iloc[-1])}), World {len(w)} ({_mes(w['inicio'].iloc[0])}\u00a0– {_mes(w['inicio'].iloc[-1])}).")


def _fuentes() -> str:
    return (f"Fuentes: Kenneth French (mercado con dividendos y letra a 1 mes, hasta el {_fecha(FECHA_FIN_EEUU)}); "
            f"MSCI World en EUR (SPY + EFA antes de 2017, URTH después) y EONIA/€STR del BCE, hasta el "
            f"{_fecha(FECHA_FIN_WORLD)}.")


def fig_exceso_por_inicio(dfs: dict[str, pd.DataFrame], path: Path) -> None:
    """Exceso por mes de inicio: gana (naranja) y pierde (azul)."""
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 6.6), gridspec_kw={"height_ratios": [1.6, 1]})
    for ax, (clave, df) in zip(axes, dfs.items()):
        x = pd.to_datetime(df["inicio"])
        y = df["exceso"].to_numpy() * 100
        gana, pierde, empate = y > 0, y < 0, y == 0
        sin = y[~empate]
        ax.axhline(0, color=INK_2, lw=1)
        ax.scatter(x[pierde], y[pierde], s=7, color=COLOR_A, lw=0, label=f"Media200 acaba con menos dinero ({pierde.sum()})")
        ax.scatter(x[gana], y[gana], s=7, color=COLOR_B, lw=0, label=f"Media200 acaba con más dinero ({gana.sum()})")
        if empate.any():
            ax.scatter(x[empate], y[empate], s=16, color=NEUTRAL, marker="x", lw=1,
                       label=f"empate: siempre dentro ({empate.sum()})")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(_pct_eje))
        ax.set_ylabel("exceso frente a Quedarse", color=INK_2, fontsize=9)
        _style(ax, f"{NOMBRES[clave]}: gana en el {pct((sin > 0).mean(), 1)} de las ventanas; "
                   f"mediana {pct(np.median(sin) / 100, 1, sign=True)}")
        ax.legend(frameon=False, fontsize=8.5, loc="upper right", labelcolor=INK, markerscale=1.6)
    axes[-1].set_xlabel(f"mes de inicio de la ventana de {ANOS} años", color=INK_2, fontsize=9)
    fig.suptitle(f"Salir bajo la media de {MEDIA} sesiones frente a quedarse: dinero final, por ventana",
                 x=0.01, ha="left", fontsize=12, color=INK)
    _guardar(fig, (
        f"Exceso = dinero final de Media200 / dinero final de Quedarse\u00a0−\u00a01. {_periodos(dfs)}\n"
        f"Media200 sale si el cierre de la víspera queda por debajo de la media de {MEDIA} cierres y vuelve si la "
        f"recupera; fuera, el dinero rinde la letra a 1 mes (EE. UU.) o EONIA/€STR (World). Coste del "
        f"{num(COSTE * 100, 2)} % en cada compra y venta; sin impuestos (traspasos entre fondos).\n{_fuentes()}"), path)


def _cuadrantes(df: pd.DataFrame) -> dict[tuple[bool, bool], float]:
    """% de ventanas por (protege, gana dinero), sin las de exceso o mejora exactamente 0."""
    x, y = df["mejora"].to_numpy(), df["exceso"].to_numpy()
    n = len(df)
    return {(px, gy): float(np.sum(((x > 0) if px else (x < 0)) & ((y > 0) if gy else (y < 0))) / n)
            for px in (True, False) for gy in (True, False)}


def fig_dinero_y_proteccion(dfs: dict[str, pd.DataFrame], path: Path) -> None:
    """Cada ventana: protección (x) frente a dinero (y), con el % de ventanas de cada cuadrante."""
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.6))
    colores = {"eeuu": COLOR_A, "world": COLOR_B}
    for ax, (clave, df) in zip(axes, dfs.items()):
        x, y = df["mejora"].to_numpy() * 100, df["exceso"].to_numpy() * 100
        ax.axhline(0, color=INK_2, lw=1)
        ax.axvline(0, color=INK_2, lw=1)
        ax.scatter(x, y, s=7, color=colores[clave], alpha=0.55, lw=0)
        c = _cuadrantes(df)
        textos = {(True, True): ("protege y gana", 0.98, 0.98, "right", "top"),
                  (True, False): ("protege y pierde", 0.98, 0.02, "right", "bottom"),
                  (False, True): ("no protege y gana", 0.02, 0.98, "left", "top"),
                  (False, False): ("no protege y pierde", 0.02, 0.02, "left", "bottom")}
        for k, (txt, xa, ya, ha, va) in textos.items():
            n = round(c[k] * len(df))
            ax.text(xa, ya, f"{txt}\n{n} {'ventana' if n == 1 else 'ventanas'} ({pct(c[k], 1)})", transform=ax.transAxes,
                    ha=ha, va=va,
                    fontsize=8.5, color=INK, linespacing=1.3)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{num(v, 0)}"))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(_pct_eje))
        ax.set_xlabel("protección: caída máx. de la mezcla − de Media200 (pp)", color=INK_2, fontsize=8.5)
        ax.margins(x=0.08, y=0.22)  # hueco para los textos de las esquinas
        _style(ax, NOMBRES[clave])
    axes[0].set_ylabel("dinero: exceso frente a Quedarse", color=INK_2, fontsize=9)
    fig.suptitle(f"Media{MEDIA} en cada ventana: protección frente a la mezcla y dinero frente a quedarse",
                 x=0.01, ha="left", fontsize=11.5, color=INK)
    _guardar(fig, (
        f"Un punto por ventana. Mezcla: el mismo % de tiempo en bolsa que Media200 en esa ventana "
        "(conocido al final), rebalanceada a diario y sin costes. Protección > 0: Media200 tuvo una caída máxima menor "
        "que la mezcla. Dinero: dinero final de Media200 / de Quedarse (100\u00a0% bolsa)\u00a0−\u00a01.\n"
        f"Mismas reglas y costes que la otra figura. {_periodos(dfs)}\n{_fuentes()}"), path)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    FIGURAS.mkdir(exist_ok=True)
    dfs = {c: pd.read_csv(RESULTADOS / f"principal_{c}.csv", parse_dates=["inicio", "fin"]) for c in ("eeuu", "world")}
    fig_exceso_por_inicio(dfs, FIGURAS / "exceso_por_inicio.png")
    fig_dinero_y_proteccion(dfs, FIGURAS / "dinero_y_proteccion.png")
    for clave, df in dfs.items():
        print(clave, {f"{'protege' if a else 'no protege'} y {'gana' if b else 'pierde'}": round(v, 4)
                      for (a, b), v in _cuadrantes(df).items()})
    print("Figuras en", FIGURAS)


if __name__ == "__main__":
    main()
