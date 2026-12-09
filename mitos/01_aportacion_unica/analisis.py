"""Mito 01: aportación única frente a aportaciones mensuales (DCA).

Pendiente de implementar con el motor de inversion_lab:
1. Cargar la serie del índice (con dividendos, en EUR).
2. Para cada fecha de inicio: invertir C de golpe frente a C/12 cada mes durante 12 meses.
3. Comparar el valor a 1, 5 y 10 años y la caída máxima; % de ventanas en que gana cada una.
4. Guardar figuras en figuras/ y la tabla que usa informe.md.
"""

import numpy as np
import pandas as pd


def ls_vs_dca(precios: pd.Series, n: int, tipo_efectivo=None) -> pd.DataFrame:
    """Compara LS y DCA con capital C = 1 en cada ventana de n meses.

    Para una ventana que empieza en el mes t_0 (precios P_0, ..., P_N con N = n):
      - LS invierte 1 en t_0:                    W_LS  = P_N / P_0
      - DCA invierte 1/N en t_0, ..., t_{N-1}:   W_DCA = (1/N) · Σ_{k=0}^{N-1} P_N / P_k
        (el efectivo pendiente rinde 0 %, así que no suma nada)
      - exceso = W_LS / W_DCA − 1   (> 0: gana LS)
    En t_N las dos carteras están totalmente invertidas en el mismo activo, así que a
    partir de ahí el cociente no cambia. Hay una ventana por cada mes de inicio con
    t_N dentro de la serie: len(precios) − n ventanas, solapadas.

    `precios` es un índice de rentabilidad total mensual (dividendos reinvertidos).
    """
    if tipo_efectivo is not None:
        raise NotImplementedError("Efectivo remunerado pendiente: de momento solo 0 %")
    if n < 1:
        raise ValueError("n debe ser >= 1")

    p = precios.to_numpy(dtype=float)
    filas = []
    for i in range(len(p) - n):
        p_n = p[i + n]
        w_ls = p_n / p[i]
        w_dca = np.mean(p_n / p[i : i + n])
        filas.append((precios.index[i], w_ls, w_dca, w_ls / w_dca - 1))
    return pd.DataFrame(filas, columns=["inicio", "w_ls", "w_dca", "exceso"])


def main() -> None:
    raise NotImplementedError("Mito 01 pendiente")


if __name__ == "__main__":
    main()
