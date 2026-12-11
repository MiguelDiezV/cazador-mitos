"""Revisión de las series diarias del Mito 02 antes de calcular nada.

Uso (desde la raíz del repo): python mitos/02_mejores_dias/revisar_datos.py
No calcula reducciones ni veredicto: solo comprueba que los datos son razonables.
"""

import pandas as pd

from analisis import cargar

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


if __name__ == "__main__":
    main()
