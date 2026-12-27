# Mito 02: "Si te pierdes los 10 mejores días, pierdes la mitad de la rentabilidad"

**Veredicto:** Depende. La aritmética casi se cumple: en el S&P 500 con dividendos, a 20 años, perderse los 10 mejores días reduce la rentabilidad anual un 43,8 % y el dinero final un 50,1 % (medianas). Pero la frase calla la otra mitad: 6 de esos 10 días (mediana) caen a 5 sesiones o menos de uno de los 10 peores, y sin unos ni otros la rentabilidad apenas cambia.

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

*Aclaración (23 dic 2026), después de ver los resultados; no cambia ni la regla ni el veredicto:*

- **CAGR no es siempre la lectura más estricta.** Lo es en `^SP500TR` a 20 años (43,8 %, frente a 50,1 % en riqueza final), pero no en `^SP500TR` a 10 años (51,8 % frente a 45,1 %) ni en `^GSPC` a 20 (46,0 % frente a 38,5 %).
- **El Depende lo decide `^SP500TR` por sí solo.** Su mediana (43,8 %) cae en la zona 30–45 %, así que no podía salir ni Cierto ni Mito, diera lo que diera `^GSPC`.
- **J.P. Morgan usa las dos lecturas, no solo la riqueza final.** Las barras de su [gráfico de 2026](https://am.jpmorgan.com/content/dam/jpm-am-aem/global/en/insights/retirement-insights/guide-to-retirement-us.pdf) (*Guide to Retirement*, p. 41) son dinero final, con la rentabilidad anualizada encima (11,0 % → 6,6 %, un 40 % menos). Su [nota de prensa de 2025](https://am.jpmorgan.com/us/en/asset-management/institutional/about-us/media/press-releases/jp-morgan-asset-management-releases-2025-guide-to-retirement/) habla de rentabilidad anualizada: "almost 50%".

## 3. Datos y periodo
Series diarias de Yahoo Finance (cierre ajustado), descargadas el 11 dic 2026 con `get_series` de [inversion-lab](https://github.com/MiguelDiezV/inversion-lab). Se cortan en el **10 dic 2026** (`FECHA_FIN`), el último cierre completo, para que las ventanas sean las mismas si se reproduce otro día.

| serie | qué es | divisa | dividendos | periodo | sesiones |
|---|---|---|---|---|---|
| `^SP500TR` (principal) | S&P 500 Total Return | USD | Sí | 4 ene 1988 – 10 dic 2026 | 9.809 |
| `^GSPC` (robustez) | S&P 500, solo precio | USD | No | 30 dic 1927 – 10 dic 2026 | 24.854 |
| `EUNL.DE` (sensibilidad) | iShares Core MSCI World, Xetra | EUR | Sí (acumulación) | 25 sep 2009 – 10 dic 2026 | 4.371 |

Todo en términos nominales. Revisión previa al cálculo (`revisar_datos.py`):

- **Referencias:** cinco días históricos de `^GSPC` coinciden con las cifras conocidas, con menos de 0,05 pp de diferencia: 28 oct 1929 (−12,94 %), 15 mar 1933 (+16,61 %), 19 oct 1987 (−20,47 %), 13 oct 2008 (+11,58 %) y 16 mar 2020 (−11,98 %).
- **Huecos de más de 5 días naturales:** son cierres reales, marzo de 1933 (12 días) y septiembre de 2001 (7) en EE. UU., y cuatro Navidades en Xetra.
- **Rentabilidades de más de ±15 %:** dos, ambas en `^GSPC` y ambas reales (15 mar 1933 y 19 oct 1987).
- **Validación externa:** el cálculo reproduce el gráfico de J.P. Morgan ([*Guide to Retirement* 2026](https://am.jpmorgan.com/content/dam/jpm-am-aem/global/en/insights/retirement-insights/guide-to-retirement-us.pdf), p. 41; del 2 ene 2006 al 31 dic 2025). Con sus mismas fechas sale lo mismo; la ventana de este análisis empieza y acaba una sesión más tarde.

| por cada dólar invertido | siempre invertido | sin los 10 mejores días |
|---|---|---|
| J.P. Morgan | 8,06 | 3,59 |
| este código, mismas fechas | 8,06 | 3,59 |
| ventana de enero de 2006 (3 ene 2006 – 2 ene 2026) | 7,95 (−1,4 %) | 3,54 (−1,4 %) |

## 4. Método
Para cada ventana de 20 años, de la primera sesión de un mes a la primera del mismo mes 20 años después:

- **Siempre invertido:** W_todo = P_fin / P_inicio.
- **Sin los 10 mejores días:** W_sin = W_todo / Π (1 + r_i), con r_i las 10 mayores rentabilidades diarias de la ventana. Dividir por su factor equivale a ponerlas al 0 %.
- **Métrica:** R = 1 − CAGR_sin / CAGR_todo. Si W_todo ≤ 1, R no existe y la ventana se cuenta aparte.
- **A toro pasado, a propósito:** los 10 mejores días solo se conocen al acabar la ventana. Aquí no es un error, es la propia afirmación. No se evalúa una estrategia que alguien pudiera seguir, así que no hay walk-forward.
- **Días pegados:** un mejor día está pegado si hay alguno de los 10 peores a 5 sesiones o menos. Se compara con lo esperado si los peores cayeran al azar (`pegados_por_azar`).
- **Primer mes:** se descarta si la serie no empieza en su primer día laborable. La regla no conoce festivos, y `^SP500TR` pierde así la ventana de enero de 1988 (empieza el día 4 porque el 1 fue festivo): quedan 227 y no 228. Una ventana más no puede llevar la mediana del 43,8 % al 45 %.
- **Costes e impuestos:** no se incluyen.
- **Veredicto:** la regla de la sección 2, programada en `veredicto()` con tests en los bordes.
- **Reproducir:** `python mitos/02_mejores_dias/analisis.py` genera los CSV de `resultados/`, las figuras y las cifras de las secciones 5 y 6; `revisar_datos.py`, las de la revisión de datos.

## 5. Resultado

| 20 años, n = 10 | `^SP500TR` (principal) | `^GSPC` (robustez) |
|---|---|---|
| ventanas (sin R) | 227 (0) | 948 (33) |
| CAGR mediano, siempre invertido | 8,6 % | 7,2 % |
| CAGR mediano, sin los 10 mejores | 4,9 % | 4,0 % |
| **mediana de R** | **43,8 %** | **46,0 %** |
| p25 – p75 de R | 41,0 % – 48,2 % | 26,1 % – 57,6 % |

La mediana de R se calcula sobre la R de cada ventana; no es el cociente de los dos CAGR medianos (en `^SP500TR`, 1 − 4,9 / 8,6 daría un 43 %).

![Distribución de R en ventanas de 20 años, ^SP500TR y ^GSPC](figuras/distribucion_r.png)

En el S&P 500 con dividendos, perderse 10 días de unos 5.000 quita un 43,8 % de la rentabilidad anual: 1,2 puntos menos de lo que pedía "Cierto". Medido en dinero final, la pérdida es del 50,1 %, justo la mitad. `^GSPC` reparte mucho más sus ventanas porque abarca desde 1928.

![CAGR según el mes de inicio: siempre invertido, sin los 10 mejores días y sin los 10 mejores ni los 10 peores](figuras/mejores_y_peores.png)

Si además de los 10 mejores días se quitan los 10 peores, el daño desaparece: el CAGR mediano pasa del 8,6 % al 9,0 %, y en las 227 ventanas queda algo por encima de estar siempre invertido (entre +0,24 y +0,56 pp al año). La frase solo cuenta una de las dos mitades. La línea de "sin los 10 mejores" se hunde en las ventanas que empiezan a finales de 1988, las primeras que incluyen octubre de 2008.

## 6. Sensibilidad
Se han probado las 63 variantes que existen de las 81 pre-registradas (`resultados/sensibilidad.csv`), más los dos diagnósticos de abajo, añadidos después de ver el resultado principal. Medianas con n = 10:

| serie | años | ventanas (sin R) | CAGR | riqueza final | ganancia acumulada |
|---|---|---|---|---|---|
| `^SP500TR` | 10 | 347 (23) | 51,8 % | 45,1 % | 64,6 % |
| `^SP500TR` *(principal)* | 20 | 227 (0) | 43,8 % | 50,1 % | 63,6 % |
| `^SP500TR` | 30 | 107 (0) | 27,0 % | 54,2 % | 57,0 % |
| `^GSPC` | 10 | 1.068 (119) | 53,5 % | 33,7 % | 63,7 % |
| `^GSPC` *(robustez)* | 20 | 948 (33) | 46,0 % | 38,5 % | 57,9 % |
| `^GSPC` | 30 | 828 (0) | 27,8 % | 41,5 % | 46,6 % |
| `EUNL.DE` | 10 | 87 (0) | 38,0 % | 33,8 % | 50,1 % |

CAGR y ganancia acumulada dejan fuera las ventanas sin R. La riqueza final se puede calcular siempre, así que usa todas.

| días quitados | ≥ 45 % | 30–45 % | < 30 % |
|---|---|---|---|
| 5 | 0 | 11 | 10 |
| 10 | 13 | 6 | 2 |
| 20 | 20 | 1 | 0 |
| **total (63)** | **33** | **18** | **12** |

- **Manda el número de días, y eso es aritmética:** cuantos más días buenos se quitan, más se pierde. El 10 lo pone la frase; con 5 ninguna variante llega al 45 % y con 20 llegan casi todas.
- **El plazo importa en CAGR:** los mismos 10 días se reparten entre más años, y la pérdida baja del 52 % a 10 años al 27 % a 30 en `^SP500TR`.
- **Dividendos:** con las mismas 227 ventanas (inicios de 1988 a 2006), la mediana de R es del 57,1 % en `^GSPC` y del 43,8 % en `^SP500TR`. No contar los dividendos la sube 13 puntos.
- **Las 33 ventanas sin R** (inicios de enero de 1928 a septiembre de 1930) también se deben a los dividendos: con los datos de Shiller, que los reinvierten, las 33 acaban en positivo (CAGR mediano 4,2 %); solo con el precio, ninguna.

**La trampa: los mejores días llegan pegados a los peores**

| mejores días a ≤ 5 sesiones de uno de los 10 peores | `^SP500TR` | esperado por azar | `^GSPC` | esperado por azar |
|---|---|---|---|---|
| por ventana de 20 años (mediana, de 10) | 6 | 0,2 | 4 | 0,2 |
| serie completa (de 10) | 3 | 0,10 | 3 | 0,04 |

Parejas de la serie completa:

| serie | mejor día | peor día | sesiones entre los dos |
|---|---|---|---|
| `^SP500TR` | 13 oct 2008 (+11,6 %) | 15 oct 2008 (−9,0 %) | 2 |
| `^SP500TR` | 13 mar 2020 (+9,3 %) | 16 mar 2020 (−12,0 %) | 1 |
| `^SP500TR` | 24 nov 2008 (+6,5 %) | 1 dic 2008 (−8,9 %) | 4 |
| `^GSPC` | 30 oct 1929 (+12,5 %) | 29 oct 1929 (−10,2 %) | 1 |
| `^GSPC` | 6 oct 1931 (+12,4 %) | 5 oct 1931 (−9,1 %) | 1 |
| `^GSPC` | 17 abr 1935 (+9,6 %) | 16 abr 1935 (−10,0 %) | 1 |

J.P. Morgan ya lo advierte en la misma página del [gráfico](https://am.jpmorgan.com/content/dam/jpm-am-aem/global/en/insights/retirement-insights/guide-to-retirement-us.pdf): 6 de los 10 mejores días cayeron a menos de dos semanas de uno de los 10 peores (con sus fechas, este código también cuenta 6). Lo usa como argumento para no vender tras una caída.

Quitar los peores días también es mirar a toro pasado. Aquí no se mide qué días se pierde un inversor real: quien vende después de una caída puede sufrir los peores y perderse los mejores. Una regla concreta de salida se prueba en el Mito 04.

## 7. Límites
- **Pocos periodos independientes:** las 227 ventanas de `^SP500TR` equivalen a unos 1,9 periodos de 20 años sin solapar. Casi todo el peso viene de dos crisis: 9 de sus 10 mejores días son de 2008–2009 o de 2020.
- **`^GSPC` no es del todo el S&P 500:** no lleva dividendos, y antes de 1957 es su predecesor de 90 valores. Tampoco trae los sábados, en los que la bolsa de Nueva York abrió hasta 1952: la rentabilidad de esos lunes incluye la del sábado.
- **El mejor "día" de `^GSPC` no es un día:** el +16,6 % del 15 de marzo de 1933 llega tras 12 días naturales sin cotizar, por el cierre bancario.
- **Que quitar también los peores no cueste nada no vale siempre en `^GSPC`:** se cumple en el 80 % de las ventanas con R; en el resto cuesta hasta 0,59 pp al año.
- **`EUNL.DE` es corta y tiene otros días extremos:** solo da 87 ventanas de 10 años. El 9 de abril de 2025 `^SP500TR` subió un 9,5 % y `EUNL.DE` bajó un 4,8 %; Xetra ya había cerrado, y la subida llegó al día siguiente (+4,1 %).
- **Liquidez al 0 %, sin costes ni impuestos:** salir y volver a entrar tiene costes, y el dinero fuera del mercado puede rendir algo. Ninguna de las dos cosas está incluida.
- **S&P 500 en dólares:** no es lo que vive un inversor en euros, y EE. UU. es uno de los mercados que mejor ha ido (sesgo de supervivencia).
