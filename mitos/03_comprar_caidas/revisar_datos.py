"""Revisión de las series del Mito 03 antes de calcular ningún resultado.

Uso (desde la raíz del repo): python mitos/03_comprar_caidas/revisar_datos.py
Por serie: fechas, sesiones, huecos, ventanas de 10 años y rentabilidad anualizada del mercado y
del efectivo. Comprueba que salen las ventanas esperadas. No simula ninguna estrategia.
"""

import sys

import pandas as pd

from analisis import cargar_eeuu, cargar_world, ventanas
from inversion_lab.data import get_euro_overnight

HUECO_DIAS = 5
ANOS = 10
# Ventanas esperadas con FECHA_FIN_EEUU y FECHA_FIN_WORLD (primer y último inicio).
ESPERADO = {
    "EE. UU.": (1084, "1926-07", "2016-10"),
    "World": (184, "2001-09", "2016-12"),
}


def anualizada(s: pd.Series) -> float:
    """Rentabilidad anualizada entre la primera y la última sesión, en años naturales."""
    dias = (s.index[-1] - s.index[0]).days
    return (s.iloc[-1] / s.iloc[0]) ** (365.25 / dias) - 1


def revisar(nombre: str, precios: pd.Series, efectivo: pd.Series) -> bool:
    idx = precios.index
    saltos = pd.Series((idx[1:] - idx[:-1]).days, index=idx[1:])
    huecos = saltos[saltos > HUECO_DIAS]
    v = ventanas(precios, ANOS)
    n_esp, ini_esp, fin_esp = ESPERADO[nombre]
    primero, ultimo = v[0][0][0].to_period("M"), v[-1][0][0].to_period("M")
    ok = (len(v), str(primero), str(ultimo)) == (n_esp, ini_esp, fin_esp)

    print(f"## {nombre}")
    print(f"Primera: {idx[0].date()}  Última: {idx[-1].date()}  Sesiones: {len(idx)}")
    print(f"Calendario de efectivo igual al de precios: {efectivo.index.equals(idx)}")
    print(f"Huecos de más de {HUECO_DIAS} días naturales: {len(huecos)}")
    for fin, dias in huecos.items():
        print(f"  {idx[idx.get_loc(fin) - 1].date()} -> {fin.date()} ({dias} días)")
    print(f"Sesiones con el mismo precio que la anterior: {int((precios.diff() == 0).sum())}")
    print(f"Ventanas de {ANOS} años: {len(v)} (inicios {primero} a {ultimo}); "
          f"esperadas {n_esp} ({ini_esp} a {fin_esp}) -> {'OK' if ok else 'NO CUADRA'}")
    print(f"Fin de la última ventana: {v[-1][1].date()}")
    print(f"Rentabilidad anualizada: mercado {anualizada(precios):.2%}, efectivo {anualizada(efectivo):.2%}")
    print()
    return ok


def main() -> None:
    ok_eeuu = revisar("EE. UU.", *cargar_eeuu())
    precios_w, efectivo_w = cargar_world()
    ok_world = revisar("World", precios_w, efectivo_w)

    tipos = get_euro_overnight().dropna()
    tipos = tipos[(tipos.index >= precios_w.index[0] - pd.Timedelta(days=7)) & (tipos.index <= precios_w.index[-1])]
    saltos = pd.Series((tipos.index[1:] - tipos.index[:-1]).days, index=tipos.index[1:])
    print("## Tipo del euro (EONIA/€STR) en el periodo de World")
    print(f"Primer tipo usado: {tipos.index[0].date()}  Último: {tipos.index[-1].date()}  "
          f"Hueco máximo entre tipos: {saltos.max()} días (el {saltos.idxmax().date()})")
    print(f"Tipo mínimo {tipos.min():.3f} % ({tipos.idxmin().date()}), máximo {tipos.max():.3f} % "
          f"({tipos.idxmax().date()})")
    print(f"Índice de efectivo: mínimo {efectivo_w.min():.4f} ({efectivo_w.idxmin().date()}), "
          f"final {efectivo_w.iloc[-1]:.4f}")

    if not (ok_eeuu and ok_world):
        sys.exit("Las ventanas no cuadran con lo esperado: no sigas.")


if __name__ == "__main__":
    main()
