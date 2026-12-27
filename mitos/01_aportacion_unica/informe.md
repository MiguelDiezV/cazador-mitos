# Mito 01: "Mejor meter todo de golpe que aportar cada mes"

**Veredicto:** Cierto. Con el mismo dinero, invertirlo todo de golpe acabó por delante de repartirlo en 12 meses en el 73 % de los casos (MSCI World, 2001–2026) y en el 72 % (S&P 500, 1871–2026), con una ventaja mediana del 5 %. Pero cuando pierde, puede perder mucho: −25 % empezando en abril de 2002.

*Corrección de datos (27 dic 2026).* World y EM se pasan de USD a euros con el EUR/USD de Yahoo (`EURUSD=X`). Comparado con el de la Reserva Federal (FRED `DEXUSEU`), desde agosto de 2010 el valor que Yahoo fecha en un día es, en la práctica, el del día anterior (de 2011 a 2026 se aleja de media un 0,09–0,25 % del FRED de la víspera y un 0,22–0,54 % del FRED del mismo día). El precio de cada sesión se dividía así por el cambio de la víspera, y la serie diaria en euros ganaba ruido. Se corrige en inversion-lab (rama `divisa-fred`): FRED pasa a ser la fuente en todo el periodo, con su último valor en sus festivos y, después de su último dato, Yahoo de la sesión siguiente. Se elige FRED porque su hora está documentada (mediodía de Nueva York del mismo día), no por el resultado. Esta corrección se decidió **después de ver los resultados publicados**. La regla, los umbrales del veredicto y las variantes no cambian, y se publican las cifras de antes y de después salga lo que salga.

| MSCI World, N = 12, efectivo al 0 % | antes | después |
|---|---|---|
| LS gana en | 73,9 % | 72,9 % |
| mediana del exceso | +5,2 % | +5,1 % |
| p5 del exceso | −14,3 % | −14,3 % |
| peores ventanas sin solapar | abr 2002, sep 2008, sep 2007 | abr 2002, jun 2008, jun 2007 |

El veredicto no cambia. En las 12 variantes de World y EM, el % en que gana LS se mueve entre −1,0 y +1,2 puntos y la mediana entre −0,17 y +0,07 puntos (tabla de la sección 6, ya con los datos corregidos). Shiller no usa el cambio y sale idéntico.

## 1. La afirmación
"Si tienes el dinero, mejor meterlo todo de golpe que repartirlo en aportaciones mensuales."
Circula en foros y blogs de inversión indexada ([Rankia, "Bolsa desde cero"](https://www.rankia.com/blog/bolsa-desde-cero/7249684-invertir-todo-golpe-aportaciones-mensuales); [fondosindexados.net](https://www.fondosindexados.net/invertir-de-golpe-o-poco-a-poco/)) frente a la idea contraria, habitual entre quien empieza: entrar poco a poco reduce el riesgo de comprar justo antes de una caída.
Antecedente: Vanguard (2012), *Dollar-cost averaging just means taking risk later*, que estudió la misma pregunta en EE. UU., Reino Unido y Australia.

## 2. Hipótesis medible
*Pre-registrado el 9 dic 2026, antes de ver ningún resultado.*

*Aclaración del 10 dic 2026, antes de la primera ejecución: Shiller en nominal (commit d971708).*

- **Comparación:** un capital C disponible hoy. LS = invertirlo todo el primer día; DCA = C/N cada mes durante N meses, con el resto en efectivo. No es "ahorrar cada mes del sueldo".
- **Métrica:** exceso = W_LS / W_DCA − 1 al final del mes N (a partir de ahí ambas carteras están totalmente invertidas en el mismo activo y el cociente no cambia).
- **Caso principal:** MSCI World en EUR con dividendos, N = 12, efectivo al 0 %, una ventana por cada mes de inicio (solapadas: sin p-valores).
- **Robustez:** S&P 500 de Shiller desde 1871 (rentabilidad total nominal en USD; efectivo al 0 % nominal; el exceso es igual en nominal y en real porque ambas carteras se miden en el mismo mes).
- **Veredicto** (H: "LS acaba con más dinero que DCA"):
  - **Cierto:** LS gana en ≥ 60 % de las ventanas y la mediana del exceso es > 0, en World y en Shiller.
  - **Mito:** LS gana en ≤ 40 % de las ventanas en el caso principal.
  - **Depende:** en cualquier otro caso, o si World y Shiller se contradicen.
- El riesgo (percentil 5 del exceso y peor ventana) se informa en los límites, pero no decide el veredicto.
- **Sensibilidad:** N ∈ {6, 12, 24} × efectivo {0 %, EONIA/€STR} × {World, EM}, más Shiller solo con efectivo al 0 % (el fichero no trae tipo a corto). Total: 15 variantes.

## 3. Datos y periodo
Todos los datos se descargan con el código de [inversion-lab](https://github.com/MiguelDiezV/inversion-lab) (`src/inversion_lab/data.py`; fuentes y límites en su `data/README.md`). Descarga: 9–10 dic 2026.

| serie | qué es | divisa | dividendos | meses usados |
|---|---|---|---|---|
| MSCI World (caso principal) | Proxy: 55 % SPY + 45 % EFA (rebalanceado a diario) hasta 2016, empalmado con el ETF URTH desde 2017-01-02 | EUR | Sí: cierre ajustado de Yahoo Finance | sep 2001 – nov 2026 (303) |
| MSCI Emerging Markets | ETF EEM | EUR | Sí: cierre ajustado de Yahoo Finance | may 2003 – nov 2026 (283) |
| S&P 500 de Shiller (robustez) | `ie_data.xls` de [shillerdata.com](https://shillerdata.com/); antes de 1926, reconstrucción de Cowles | USD | Sí: r_t = (P_t + D_t/12) / P_{t−1} − 1 | ene 1871 – sep 2026 (1.869) |
| Efectivo (sensibilidad) | EONIA hasta 2019-09-30 y €STR desde 2019-10-01, del portal de datos del BCE (`EON.D.EONIA_TO.RATE`, `EST.B.EU000A2X2A25.WT`) | EUR | — | diario desde 1999 |

- **Euros:** los ETF cotizan en USD y se convierten con el EUR/USD del mismo día de FRED (mediodía de Nueva York; desde la corrección del 27 dic 2026, arriba). La rentabilidad en euros incluye el efecto divisa.
- **Proxy de World antes de 2017:** frente a URTH en el periodo común, correlación mensual 0,994, tracking error 1,66 %/año y CAGR −0,39 %/año.
- **Shiller:** P es la **media mensual** de los cierres diarios, no un cierre; D es el dividendo anual. Comprobado: el índice nominal deflactado por el CPI coincide con la columna "Real Total Return Price" del fichero (diferencia < 1e-14).
- **Nominal y real:** World y EM son nominales en EUR; Shiller, nominal en USD. El exceso no cambia al deflactar, porque W_LS y W_DCA se miden en el mismo mes (con el efectivo al 0 % nominal).
- **Meses:** para World y EM, el precio de cierre del primer día laborable de cada mes; se quitan el primer y el último mes si la serie diaria no los cubre enteros.

## 4. Método
Capital C = 1 disponible en el mes t_0. Para cada ventana de N meses (precios P_0 … P_N):

- **LS:** todo en t_0 → W_LS = P_N / P_0.
- **DCA:** 1/N en t_0, …, t_{N−1}; lo pendiente espera en efectivo → W_DCA = Σ_{k=0}^{N−1} (1/N) · G(t_0, t_k) · P_N / P_k.
- **Efectivo:** G = 1 al 0 %. Con EONIA/€STR, G = Π (1 + r_i/100 · d_i/360) (ACT/360, días naturales hasta el siguiente fixing, **sin suelo en 0**: con tipos negativos G < 1).
- **Métrica:** exceso = W_LS / W_DCA − 1 en t_N. Desde t_N las dos carteras están invertidas en el mismo activo y el cociente ya no cambia.
- **Ventanas:** una por cada mes de inicio con t_N dentro de la serie (meses − N), solapadas. Por eso no se calculan p-valores.
- **Sin mirar al futuro:** las dos reglas son fijas (fecha y cantidad), no se estima ningún parámetro con los datos.
- **Costes e impuestos:** no se incluyen.
- **Veredicto:** la regla de la sección 2, programada en `veredicto()` con tests en los bordes (60 % exacto → Cierto, 40 % exacto → Mito, 59,9 % → Depende, mediana ≤ 0 → Depende). Un caso que la regla no cubría (World ≤ 40 % y Shiller cumpliendo la condición de Cierto) se fijó como **Depende** ("World y Shiller se contradicen") antes de la primera ejecución con datos reales.
- **Reproducir:** `python mitos/01_aportacion_unica/analisis.py` genera `resultados/principal.csv`, `resultados/sensibilidad.csv` y las figuras.

## 5. Resultado

![Distribución del exceso de LS sobre DCA, MSCI World, N = 12](figuras/histograma_exceso_world.png)

En MSCI World, invertir todo de golpe acaba con más dinero que el DCA en el 72,9 % de las 291 ventanas, con un exceso mediano de +5,1 %. El S&P 500 desde 1871, con 130 años que World no cubre, da casi lo mismo: 72,0 % de 1.857 ventanas y +4,6 %. No es una prueba independiente (hasta 2016 el 55 % de World es el S&P 500, y 2001–2026 está en las dos series), pero muestra que el resultado no depende de los últimos 25 años.

La ventaja de LS está en la frecuencia, no en el tamaño. En World, cuando gana LS, gana de media un 7,6 %; cuando gana DCA, LS se queda de media un 7,4 % por debajo. Lo que cambia es que LS gana en casi 3 de cada 4 ventanas. Los extremos son parecidos (+27,6 % en el mejor caso de LS y −24,6 % en el peor).

![Exceso de LS sobre DCA según el mes de inicio, World y Shiller, N = 12](figuras/exceso_por_inicio.png)

El DCA gana con claridad cuando el año empieza justo antes de una caída fuerte: abril de 2002 y junio y septiembre de 2008 en World, y agosto de 1931, agosto de 1937 y mayo de 2008 en el S&P 500. Comprando poco a poco, el DCA compra barato durante la caída y, si el mercado rebota antes de que acabe el año, sale muy por delante. En junio de 2007 la ventaja del DCA es menor (−10,5 %) porque la caída de 2008 aún no había tocado fondo al acabar la ventana.

Por qué suele ganar LS: en la mayoría de los periodos de 12 meses la bolsa sube. El DCA tiene, de media, casi la mitad del dinero (un 46 %) en efectivo durante ese año, así que se pierde parte de esa subida. Compensa sobre todo cuando la caída llega justo al principio (las peores ventanas de LS, en la sección 7).

## 6. Sensibilidad
Se han probado las 15 variantes pre-registradas y ninguna más: World y EM × N ∈ {6, 12, 24} × efectivo {0 %, EONIA/€STR}, más Shiller × N ∈ {6, 12, 24} con efectivo al 0 % (el fichero no trae tipo a corto). Ventanas en `resultados/sensibilidad.csv`.

| variante | ventanas | % gana LS | mediana del exceso | p5 del exceso |
|---|---|---|---|---|
| World, N = 6, 0 % | 297 | 68,4 % | +2,6 % | −8,0 % |
| World, N = 6, EONIA/€STR | 297 | 67,3 % | +2,3 % | −8,5 % |
| World, N = 12, 0 % *(principal)* | 291 | 72,9 % | +5,1 % | −14,3 % |
| World, N = 12, EONIA/€STR | 291 | 72,2 % | +4,7 % | −15,9 % |
| World, N = 24, 0 % | 279 | 82,4 % | +10,4 % | −21,3 % |
| World, N = 24, EONIA/€STR | 279 | 79,9 % | +9,3 % | −24,0 % |
| EM, N = 6, 0 % | 277 | 64,3 % | +2,5 % | −9,8 % |
| EM, N = 6, EONIA/€STR | 277 | 64,3 % | +2,2 % | −10,2 % |
| EM, N = 12, 0 % | 271 | 65,3 % | +4,0 % | −15,0 % |
| EM, N = 12, EONIA/€STR | 271 | 64,2 % | +3,3 % | −15,0 % |
| EM, N = 24, 0 % | 259 | 68,3 % | +6,0 % | −14,8 % |
| EM, N = 24, EONIA/€STR | 259 | 66,4 % | +5,4 % | −16,6 % |
| Shiller, N = 6, 0 % | 1.863 | 68,1 % | +2,3 % | −7,7 % |
| Shiller, N = 12, 0 % *(robustez)* | 1.857 | 72,0 % | +4,6 % | −11,2 % |
| Shiller, N = 24, 0 % | 1.845 | 75,4 % | +9,4 % | −14,6 % |

- En las 15 variantes LS gana en más del 60 % de las ventanas y la mediana del exceso es positiva (mínimo: EM, N = 12, EONIA/€STR, 64,2 %).
- Con el mismo activo y N, remunerar el efectivo baja el % de ventanas que gana LS entre 0 y 2,5 puntos y la mediana entre 0,2 y 1,2 puntos.
- En las 5 combinaciones de serie y efectivo, la mediana sube con N. El % que gana LS también, salvo en EM con EONIA/€STR, donde pasa de 64,26 % (N = 6) a 64,21 % (N = 12).

## 7. Límites
- **Ventanas solapadas:** las 291 ventanas de World salen de 25 años de datos; ventanas vecinas comparten 11 de sus 12 meses y no son observaciones independientes. Los porcentajes describen la historia, no son una probabilidad con intervalo de confianza.
- **Cuando LS pierde, puede perder mucho:** el p5 del exceso es −14,3 % en World y −11,2 % en Shiller. Peores ventanas que no se solapan (N = 12, 0 %; puntos de `figuras/exceso_por_inicio.png`):
  - World: abr 2002 (−24,6 %), jun 2008 (−22,6 %), jun 2007 (−10,5 %).
  - Shiller: ago 1931 (−42,6 %), ago 1937 (−29,3 %), may 2008 (−28,1 %).
  Este riesgo se informa, pero no entra en el veredicto (sección 2).
- **World antes de 2017 es un proxy** (55 % SPY + 45 % EFA), y World y EM son ETF de EE. UU. en USD convertidos a euros, no los fondos UCITS que compraría un inversor español: la retención sobre dividendos y los costes son distintos.
- **Shiller es S&P 500 en USD:** no es lo que vive un inversor en euros, el mercado de EE. UU. es el que mejor salió del siglo XX (sesgo de supervivencia) y antes de 1926 es la reconstrucción de Cowles. Su P es una media mensual: "comprar" es comprar al precio medio del mes, no un día concreto.
- **EONIA/€STR es optimista para DCA:** es un tipo interbancario y antes de impuestos; un ahorrador cobra menos por su efectivo. Además, el empalme baja el tipo 8,5 pb de golpe el 2019-10-01 (el EONIA se calculaba entonces como €STR + 8,5 pb).
- **Sin costes ni impuestos** en ninguna de las dos estrategias.
