# Mito 02: "Si te pierdes los 10 mejores días, pierdes la mitad de la rentabilidad"

**Veredicto:** Pendiente.

## 1. La afirmación
"Si te pierdes los 10 mejores días de la bolsa, pierdes la mitad de la rentabilidad."
Sale de un gráfico recurrente de J.P. Morgan Asset Management en su *Guide to Retirement*, que compara la rentabilidad de quedarse invertido en el S&P 500 durante unos 20 años con la de perderse los 10, 20, 30… mejores días. Lo repiten gestoras y divulgadores para defender "quédate invertido" y no intentar salir y entrar del mercado.

## 2. Hipótesis medible
*Pre-registrado el 11 dic 2026, antes de descargar o mirar ningún dato.*

- **Método:** rentabilidades diarias. "Perderse" un día = rentabilidad 0 % ese día (en liquidez sin interés). En cada ventana se quitan los 10 mejores días **de esa ventana**.
- **Métrica:** reducción de la rentabilidad anualizada, R = 1 − CAGR_sin10 / CAGR_todo, con CAGR en años naturales: W^(365,25 / días naturales) − 1.
- **Por qué CAGR:** es la lectura más estricta de "la mitad de la rentabilidad"; la de riqueza final, que es la que usa el gráfico de J.P. Morgan, va en la sensibilidad. Al fijar el umbral se conocían aproximadamente las cifras del gráfico de J.P. Morgan (R_CAGR ≈ 43 %, riqueza final > 50 %).
- **Ventanas:** 20 años, una por mes de inicio (primer día hábil del mes), solapadas: sin p-valores.
- **Ventanas con CAGR_todo ≤ 0:** R no tiene sentido; se excluyen de la mediana y se cuentan aparte.
- **Datos** (yfinance diarios vía `inversion_lab.data.get_series`):
  - Principal: `^SP500TR` (S&P 500 con dividendos, USD, desde 1988).
  - Robustez: `^GSPC` (S&P 500 sin dividendos, USD, desde 1928).
  - EUR: `EUNL.DE` (iShares Core MSCI World, acumulación, Xetra, desde 2009).
- **Veredicto** (con la mediana de R):
  - **Cierto:** ≥ 45 % en `^SP500TR` **y** en `^GSPC`.
  - **Mito:** < 30 % en `^SP500TR` **y** en `^GSPC`.
  - **Depende:** cualquier otro caso.
- **La trampa** (se informa, no decide el veredicto): cuántos de los 10 mejores días caen a ±5 sesiones de alguno de los 10 peores, y R al quitar los 10 mejores **y** los 10 peores.
- **Sensibilidad:** días quitados {5, 10, 20} × ventana {10, 20, 30 años} × lectura {CAGR; riqueza final 1 − W_sin / W_todo; ganancia acumulada 1 − (W_sin − 1) / (W_todo − 1)} × 3 series = 81 variantes. `EUNL.DE` cotiza desde 2009 (unos 17 años): solo tiene ventanas de 10 años, así que faltan sus 18 variantes de 20 y 30 años y existen **63**.
- **Ganancia acumulada con W_todo ≤ 1:** no está definida; igual que con R, esas ventanas se excluyen de la mediana y se cuentan aparte.
- **Límites conocidos:** `^GSPC` sin dividendos, `EUNL.DE` con poca historia, sin costes ni impuestos, liquidez al 0 %. ~228 ventanas de 20 años en `^SP500TR`, pero solo ~1,9 periodos independientes.

## 3. Datos y periodo
Pendiente.

## 4. Método
Pendiente.

## 5. Resultado
Pendiente.

## 6. Sensibilidad
Pendiente.

## 7. Límites
Pendiente.
