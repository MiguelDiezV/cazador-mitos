"""Mito 01: aportación única (LS) frente a aportaciones mensuales (DCA).

Sigue el pre-registro de informe.md, sección 2:
1. Cargar la serie del índice: MSCI World en EUR con dividendos (caso principal).
2. Para cada mes de inicio: invertir C de golpe (LS) frente a C/N cada mes durante
   N = 12 meses con el resto en efectivo al 0 % (DCA). Ventanas solapadas.
3. Comparar en el mes N: exceso = W_LS / W_DCA − 1 (después el cociente no cambia).
4. Veredicto con el % de ventanas en que gana LS (exceso > 0) y la mediana del exceso:
   - Cierto: LS gana en >= 60 % y mediana > 0, en World y en Shiller (real, desde 1871).
   - Mito: LS gana en <= 40 % en el caso principal.
   - Depende: cualquier otro caso, o si World y Shiller se contradicen.
   El percentil 5 del exceso y la peor ventana se informan, pero no deciden.
5. Sensibilidad: N en {6, 12, 24} × efectivo {0 %, EONIA/€STR} × {World, EM},
   más Shiller con efectivo al 0 % (15 variantes).
6. Guardar figuras en figuras/ y la tabla que usa informe.md.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from inversion_lab.backtest import contribution_dates
from inversion_lab.data import cash_growth, get_euro_overnight, load_prices, load_shiller
from inversion_lab.fmt import num, pct
from inversion_lab.report import AXIS, COLOR_A, COLOR_B, INK, INK_2, NEUTRAL, _style
import matplotlib.pyplot as plt

RESULTADOS = Path(__file__).parent / "resultados"
FIGURAS = Path(__file__).parent / "figuras"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def serie_mensual(precios: pd.DataFrame, activo: str) -> pd.Series:
    """Precio de cierre del primer día laborable de cada mes (el día en que se aporta).

    Se quitan los meses incompletos de los extremos:
      - el primero, si la serie diaria empieza después de su primer día laborable
        (su "primer día" sería otro y el primer paso mensual duraría menos de un mes);
      - el último, si la serie diaria acaba antes de su último día laborable
        (con el mes en curso, el siguiente punto mensual aún no existe).
    """
    p = precios[activo].dropna()
    fechas = contribution_dates(precios, p.index[0], p.index[-1], [activo])
    if p.index[0] > pd.offsets.BMonthBegin().rollback(p.index[0]):
        fechas = fechas[1:]
    if p.index[-1] < pd.offsets.BMonthEnd().rollforward(p.index[-1]):
        fechas = fechas[:-1]
    return p.loc[fechas]


def ls_vs_dca(precios: pd.Series, n: int, tipo_efectivo=None) -> pd.DataFrame:
    """Compara LS y DCA con capital C = 1 en cada ventana de n meses.

    Para una ventana que empieza en el mes t_0 (precios P_0, ..., P_N con N = n):
      - LS invierte 1 en t_0:                    W_LS  = P_N / P_0
      - DCA aparta 1/N para cada t_0, ..., t_{N-1}; cada tramo rinde en efectivo hasta
        que se invierte:                         W_DCA = Σ_{k=0}^{N-1} (1/N) · G(t_0, t_k) · P_N / P_k
        con G el factor acumulado del efectivo (G = 1 si tipo_efectivo es None: efectivo al 0 %)
      - exceso = W_LS / W_DCA − 1   (> 0: gana LS)
    En t_N las dos carteras están totalmente invertidas en el mismo activo, así que a
    partir de ahí el cociente no cambia. Hay una ventana por cada mes de inicio con
    t_N dentro de la serie: len(precios) − n ventanas, solapadas.

    `precios` es un índice de rentabilidad total mensual (dividendos reinvertidos).
    `tipo_efectivo` es el tipo diario en % anual ACT/360 (inversion_lab.data.get_euro_overnight).
    """
    if n < 1:
        raise ValueError("n debe ser >= 1")

    p = precios.to_numpy(dtype=float)
    fechas = precios.index
    filas = []
    for i in range(len(p) - n):
        p_n = p[i + n]
        w_ls = p_n / p[i]
        if tipo_efectivo is None:
            g = np.ones(n)
        else:
            g = np.array([cash_growth(tipo_efectivo, fechas[i], fechas[i + k]) for k in range(n)])
        w_dca = np.mean(g * p_n / p[i : i + n])
        filas.append((fechas[i], w_ls, w_dca, w_ls / w_dca - 1))
    return pd.DataFrame(filas, columns=["inicio", "w_ls", "w_dca", "exceso"])


def resumen(df_ventanas: pd.DataFrame) -> dict:
    """Resumen de las ventanas de ls_vs_dca. pct_gana_ls es una fracción (0–1), no un %:
    k/n se compara de forma exacta con 0.6 y 0.4, y 100·k/n no (2/5·100 = 40.000000000000001)."""
    exceso = df_ventanas["exceso"]
    i_peor = exceso.idxmin()
    return {
        "n_ventanas": len(exceso),
        "pct_gana_ls": int((exceso > 0).sum()) / len(exceso),
        "mediana": exceso.median(),
        "p5": exceso.quantile(0.05),
        "peor_exceso": exceso[i_peor],
        "fecha_peor": df_ventanas.loc[i_peor, "inicio"],
    }


def veredicto(res_world: dict, res_shiller: dict) -> str:
    """Regla pre-registrada (informe.md, sección 2):
      - Cierto: LS gana en >= 60 % de las ventanas y mediana > 0, en World y en Shiller.
      - Mito: LS gana en <= 40 % en el caso principal (World)...
        ...salvo que Shiller cumpla la condición de Cierto: World y Shiller se contradicen.
      - Depende: cualquier otro caso.
    """
    def cumple_cierto(r):
        return r["pct_gana_ls"] >= 0.6 and r["mediana"] > 0

    if cumple_cierto(res_world) and cumple_cierto(res_shiller):
        return "Cierto"
    if res_world["pct_gana_ls"] <= 0.4 and not cumple_cierto(res_shiller):
        return "Mito"
    return "Depende"


def peores_ventanas(df_ventanas: pd.DataFrame, k: int = 3, separacion: int = 12) -> pd.DataFrame:
    """Las k ventanas con menor exceso que no se solapan (inicios separados >= `separacion` meses).

    Las peores ventanas literales son meses seguidos de la misma caída (jul-ago-sep 1931):
    así se ven k episodios distintos.
    """
    elegidas = []
    for i, fila in df_ventanas.sort_values("exceso").iterrows():
        mes = fila["inicio"].year * 12 + fila["inicio"].month
        if all(abs(mes - m) >= separacion for m, _ in elegidas):
            elegidas.append((mes, i))
        if len(elegidas) == k:
            break
    return df_ventanas.loc[[i for _, i in elegidas]]


def _fecha(t: pd.Timestamp) -> str:
    return f"{MESES[t.month - 1]} {t.year}"


def fig_histograma(v: pd.DataFrame, titulo: str, path: Path) -> None:
    r = resumen(v)
    x = v["exceso"].to_numpy() * 100
    bins = np.arange(np.floor(x.min()), np.ceil(x.max()) + 1, 1.0)   # bordes de 1 punto: el 0 es un borde
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.hist([x[x > 0], x[x <= 0]], bins=bins, stacked=True, color=[COLOR_A, COLOR_B],
            edgecolor="white", linewidth=1, label=["gana LS", "gana DCA"])
    ax.axvline(0, color=INK_2, lw=1)
    ax.axvline(r["p5"] * 100, color=NEUTRAL, lw=1.2, ls=(0, (4, 2)))
    ax.annotate(f"p5: {pct(r['p5'], 1)}", (r["p5"] * 100, 1), xycoords=("data", "axes fraction"),
                xytext=(-4, -2), textcoords="offset points", ha="right", va="top", fontsize=9, color=INK)
    ax.set_xlabel("exceso de LS sobre DCA al final del mes N (W_LS / W_DCA − 1, %)", color=INK_2, fontsize=9)
    ax.set_ylabel("ventanas", color=INK_2, fontsize=9)
    _style(ax, f"{titulo}: LS gana en el {pct(r['pct_gana_ls'], 1)} de {r['n_ventanas']} ventanas")
    ax.legend(frameon=False, fontsize=9, loc="upper right", labelcolor=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_exceso_por_inicio(ventanas: dict[str, pd.DataFrame], path: Path) -> None:
    fig, axes = plt.subplots(len(ventanas), 1, figsize=(9, 3.2 * len(ventanas)), sharey=True)
    for ax, (titulo, v) in zip(np.atleast_1d(axes), ventanas.items()):
        r = resumen(v)
        ax.plot(v["inicio"], v["exceso"] * 100, color=COLOR_A, lw=1.2)
        ax.axhline(0, color=INK_2, lw=1)
        peores = peores_ventanas(v)
        ax.scatter(peores["inicio"], peores["exceso"] * 100, s=40, color=COLOR_B, edgecolor="white",
                   linewidth=2, zorder=3)
        for _, f in peores.iterrows():
            ax.annotate(f"{_fecha(f['inicio'])}: {pct(f['exceso'], 1)}", (f["inicio"], f["exceso"] * 100),
                        xytext=(6, -4), textcoords="offset points", fontsize=8, color=INK, va="top",
                        bbox=dict(fc="white", ec="none", pad=1))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{num(y, 0)} %"))
        ax.margins(y=0.12)
        _style(ax, f"{titulo}: LS gana en el {pct(r['pct_gana_ls'], 1)} de {r['n_ventanas']} ventanas")
    fig.suptitle("Exceso de LS sobre DCA por mes de inicio (N = 12, efectivo al 0 %). "
                 "Puntos: las 3 peores ventanas que no se solapan", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def variantes() -> list[tuple[str, int, str]]:
    """Las 15 variantes pre-registradas: (serie, N, efectivo)."""
    v = [(serie, n, ef) for serie in ("world", "em") for n in (6, 12, 24) for ef in ("0%", "eonia_estr")]
    return v + [("shiller", n, "0%") for n in (6, 12, 24)]


def main() -> None:
    # World y EM en EUR (inversion-lab); Shiller nominal en USD (sin tipo a corto: solo efectivo al 0 %).
    precios = load_prices()
    series = {
        "world": serie_mensual(precios, "world"),
        "em": serie_mensual(precios, "em"),
        "shiller": load_shiller()["tr_nominal"],
    }
    tipos = {"0%": None, "eonia_estr": get_euro_overnight()}
    RESULTADOS.mkdir(exist_ok=True)
    columnas = ["serie", "n", "efectivo", "inicio", "w_ls", "w_dca", "exceso"]

    # Caso principal: World y Shiller, N = 12, efectivo al 0 %
    ventanas = {nombre: ls_vs_dca(series[nombre], n=12) for nombre in ("world", "shiller")}
    tabla = pd.concat([v.assign(serie=nombre) for nombre, v in ventanas.items()])
    tabla[["serie", "inicio", "w_ls", "w_dca", "exceso"]].to_csv(
        RESULTADOS / "principal.csv", index=False, float_format="%.6f")

    resumenes = {nombre: resumen(v) for nombre, v in ventanas.items()}
    print(pd.DataFrame(resumenes).to_string())
    print("\nVeredicto:", veredicto(resumenes["world"], resumenes["shiller"]))

    FIGURAS.mkdir(exist_ok=True)
    fig_histograma(ventanas["world"], "MSCI World (EUR), N = 12, efectivo al 0 %",
                   FIGURAS / "histograma_exceso_world.png")
    fig_exceso_por_inicio({"MSCI World (EUR)": ventanas["world"], "S&P 500 de Shiller (USD)": ventanas["shiller"]},
                          FIGURAS / "exceso_por_inicio.png")
    for nombre, v in ventanas.items():
        print(f"Peores ventanas sin solapar ({nombre}):",
              ", ".join(f"{_fecha(f['inicio'])} {pct(f['exceso'], 1)}" for _, f in peores_ventanas(v).iterrows()))

    # Sensibilidad: 15 variantes
    tablas, filas = [], []
    for serie, n, ef in variantes():
        v = ls_vs_dca(series[serie], n=n, tipo_efectivo=tipos[ef])
        tablas.append(v.assign(serie=serie, n=n, efectivo=ef))
        filas.append({"variante": f"{serie} N={n} {ef}", **resumen(v)})
    pd.concat(tablas)[columnas].to_csv(RESULTADOS / "sensibilidad.csv", index=False, float_format="%.6f")
    print("\nSensibilidad:")
    print(pd.DataFrame(filas)[["variante", "n_ventanas", "pct_gana_ls", "mediana", "p5"]].to_string(index=False))


if __name__ == "__main__":
    main()
