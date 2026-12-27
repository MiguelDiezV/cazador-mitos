"""Revisión de las series diarias del Mito 02 antes de calcular nada.

Uso (desde la raíz del repo): python mitos/02_mejores_dias/revisar_datos.py
Comprueba que los datos son razonables y que el cálculo de "sin los 10 mejores días" reproduce las
cifras publicadas por J.P. Morgan. No calcula el veredicto.
"""

import pandas as pd

from analisis import analizar_ventanas, cargar, emparejar, quitar_dias

TICKERS = ["^SP500TR", "^GSPC", "EUNL.DE"]
HUECO_DIAS = 5
UMBRAL_EXTREMO = 0.15

# Referencias conocidas de ^GSPC (rentabilidad del día, aprox.)
REFERENCIAS_GSPC = {
    "1929-10-28": -0.129,
    "1933-03-15": 0.166,
    "1987-10-19": -0.205,
    "2008-10-13": 0.116,
    "2020-03-16": -0.120,
}

# J.P. Morgan, Guide to Retirement 2026, p. 41: 10.000 $ en el S&P 500 Total Return del 2 ene 2006 al
# 31 dic 2025. El 2 de enero fue festivo: el precio de partida es el cierre del 30 dic 2005.
JPM_DESDE, JPM_HASTA = "2005-12-30", "2025-12-31"
JPM_W_TODO, JPM_W_SIN10 = 8.0619, 3.5866


def _pct(x: float) -> str:
    return f"{x * 100:+.2f} %"


def revisar(ticker: str) -> pd.Series:
    p = cargar(ticker)
    r = p.pct_change().dropna()
    idx = p.index

    print(f"\n{'=' * 70}\n{ticker}  (fuente: {p.attrs['fuente']})\n{'=' * 70}")
    print(f"Primera fecha: {idx[0].date()}   Última: {idx[-1].date()}   Sesiones: {len(p)}")

    por_ano = pd.Series(1, index=idx).groupby(idx.year).sum()
    print(
        f"Sesiones por año natural: mín {por_ano.min()} ({por_ano.idxmin()}), "
        f"mediana {por_ano.median():.0f}, máx {por_ano.max()} ({por_ano.idxmax()})"
    )
    completos = por_ano.iloc[1:-1]
    if len(completos):
        print(
            f"  sin el primer y el último año: mín {completos.min()} ({completos.idxmin()}), "
            f"mediana {completos.median():.0f}, máx {completos.max()} ({completos.idxmax()})"
        )

    finde = idx[idx.day_of_week >= 5]
    print(f"Sesiones en sábado o domingo: {len(finde)}")
    if len(finde):
        print("  " + ", ".join(str(d.date()) for d in finde[:20]) + (" …" if len(finde) > 20 else ""))

    salto = pd.Series(idx[1:] - idx[:-1], index=idx[1:]).dt.days
    huecos = salto[salto > HUECO_DIAS]
    print(f"Huecos de más de {HUECO_DIAS} días naturales: {len(huecos)}")
    for fin, dias in huecos.items():
        ini = idx[idx.get_loc(fin) - 1]
        print(f"  {ini.date()} -> {fin.date()}: {dias} días")

    print("10 mayores rentabilidades diarias:")
    for d, v in r.nlargest(10).items():
        print(f"  {d.date()}  {_pct(v)}")
    print("10 menores rentabilidades diarias:")
    for d, v in r.nsmallest(10).items():
        print(f"  {d.date()}  {_pct(v)}")

    extremos = r[r.abs() > UMBRAL_EXTREMO]
    print(f"Días con |r| > {UMBRAL_EXTREMO:.0%}: {len(extremos)}")
    for d, v in extremos.items():
        print(f"  {d.date()}  {_pct(v)}")
    return r


def validar_jpm() -> None:
    p = cargar("^SP500TR")
    print(f"\n{'=' * 70}\nValidación externa: J.P. Morgan, Guide to Retirement 2026, p. 41\n{'=' * 70}")
    print(f"  {'J.P. Morgan':<42} W_todo {JPM_W_TODO:.4f}   W_sin10 {JPM_W_SIN10:.4f}")

    def fila(nombre: str, w_todo: float, w_sin: float) -> None:
        print(f"  {nombre:<42} W_todo {w_todo:.4f} ({_pct(w_todo / JPM_W_TODO - 1)})   "
              f"W_sin10 {w_sin:.4f} ({_pct(w_sin / JPM_W_SIN10 - 1)})")

    v = analizar_ventanas(p, 20, 10)
    v = v[v["inicio"].dt.to_period("M") == "2006-01"].iloc[0]
    fila(f"ventana del mito ({v['inicio'].date()} – {v['fin'].date()})", v["W_todo"], v["W_sin"])

    mismas = p[JPM_DESDE:JPM_HASTA]
    r = mismas.pct_change().dropna().to_numpy()
    fila(f"mismas fechas ({JPM_DESDE} – {JPM_HASTA})", mismas.iloc[-1] / mismas.iloc[0], quitar_dias(r, 10))
    pares = emparejar(mismas, 10)
    cerca = ((pares["peor"] - pares["mejor"]).dt.days.abs() <= 14).sum()
    print(f"  Mejores días a <= 14 días naturales de uno de los 10 peores: {cerca} de 10 (J.P. Morgan: 6)")


def main() -> None:
    rentabilidades = {t: revisar(t) for t in TICKERS}

    print(f"\n{'=' * 70}\nReferencias de ^GSPC\n{'=' * 70}")
    r = rentabilidades["^GSPC"]
    for fecha, ref in REFERENCIAS_GSPC.items():
        f = pd.Timestamp(fecha)
        obtenido = r.get(f)
        if obtenido is None:
            print(f"  {fecha}: referencia {_pct(ref)}   NO HAY SESIÓN en la serie")
        else:
            print(f"  {fecha}: referencia {_pct(ref)}   serie {_pct(obtenido)}   diferencia {(obtenido - ref) * 100:+.2f} pp")

    validar_jpm()


if __name__ == "__main__":
    main()
