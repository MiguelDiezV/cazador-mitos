# Mito 03: "Compra en las caídas"

**Veredicto:** Mito. Esperar en efectivo a una caída del 10 % gana a aportar cada mes en el 26,7 % de las ventanas de 10 años en EE. UU. (1926–2026) y en el 16,3 % en MSCI World en euros (2001–2026), con una pérdida típica del 1,7 % y el 2,5 % del dinero final (−0,33 y −0,48 pp de XIRR al año). Las compras en caídas suelen ser buenas, pero la espera cuesta más; en Japón desde 1990, en cambio, esperar ganó (análisis exploratorio).

*Corrección de datos (27 dic 2026).* World se pasa de USD a euros con el EUR/USD de Yahoo (`EURUSD=X`). Comparado con el de la Reserva Federal (FRED `DEXUSEU`), desde agosto de 2010 el valor que Yahoo fecha en un día es, en la práctica, el del día anterior (de 2011 a 2026 se aleja de media un 0,09–0,25 % del FRED de la víspera y un 0,22–0,54 % del FRED del mismo día). El precio de cada sesión se dividía así por el cambio de la víspera, y la serie diaria en euros ganaba ruido. Se corrige en inversion-lab (rama `divisa-fred`): FRED pasa a ser la fuente en todo el periodo, con su último valor en sus festivos y, después de su último dato, Yahoo de la sesión siguiente. Se elige FRED porque su hora está documentada (mediodía de Nueva York del mismo día), no por el resultado. Esta corrección se decidió **después de ver los resultados publicados**. La regla, los umbrales del veredicto y las variantes no cambian, y se publican las cifras de antes y de después salga lo que salga.

| World, caída del 10 %, 10 años, efectivo remunerado | antes | después |
|---|---|---|
| Caídas gana en | 15,2 % | 16,3 % |
| mediana del exceso | −2,92 % | −2,52 % |
| p5 – p95 | −7,37 % – +1,21 % | −6,88 % – +1,35 % |
| diferencia de XIRR, mediana | −0,56 pp | −0,48 pp |
| variantes de World en zona de mito | 6 de 6 | 6 de 6 |

El veredicto no cambia. Lo que más se mueve es World con una caída del 5 %: gana en el 39,7 % (antes 28,8 %), a 0,3 puntos del corte de 40 %, y en la superficie de World (exploratoria) las combinaciones en zona de cierto pasan de 6 a 1. EE. UU. y las regiones de French no usan el cambio y salen idénticos.

## 1. La afirmación
"Compra en las caídas" (*buy the dip*): no compres en máximos, guarda liquidez y entra cuando la bolsa baje. Aparece en prensa en cada corrección ([Bolsamanía](https://www.bolsamania.com/noticias_print/mercados/aproveche-caidas-comprar-habra-repunte-bolsa-finales-ano--14808722.html), [Valencia Plaza](https://valenciaplaza.com/valenciaplaza/hay-que-aprovechar-las-caidas-en-bolsa-para-comprar)).
Casi nunca dice cuánto es "una caída" ni de dónde sale el dinero. Aquí hay que fijar las dos cosas.

## 2. Hipótesis medible
*Pre-registrado el 27 dic 2026, antes de descargar o mirar ningún dato.*

**Quién:** alguien que ahorra la misma cantidad cada mes y no vende nunca.

- **Referencia (DCA):** invierte cada aportación el primer día hábil del mes.
- **Caídas:** guarda cada aportación en efectivo hasta que el mercado está un 10 % o más por debajo de su máximo histórico. Ese día invierte todo lo acumulado, y sigue invirtiendo cada mes mientras la caída sea ≥ 10 %. Al recuperarse por encima del −10 %, vuelve a guardar.
- **Por qué 10 %:** es la definición habitual de "corrección". El 5 % y el 20 % van en la sensibilidad.
- **Sin mirar al futuro:** la señal usa el cierre de la víspera y el máximo conocido hasta entonces; se compra al cierre de hoy. DCA compra al mismo cierre, así que si las dos invierten siempre a la vez el resultado es idéntico.
- **Efectivo remunerado** al tipo a corto (letras a 1 mes en EE. UU.; EONIA/€STR en euros). La espera puede durar años: con el efectivo al 0 % el test estaría amañado contra la frase. El 0 % va en la sensibilidad.
- **Métrica:** exceso = W_caídas / W_DCA − 1 al final de la ventana. El efectivo sin invertir cuenta como riqueza.
- **Ventanas:** 10 años (120 aportaciones), una por mes de inicio, solapadas: sin p-valores.
- **Empates** (exceso = 0, siempre en caída): se cuentan aparte y no entran en el % de ventanas ganadas.

**Datos**
- **Principal:** mercado de EE. UU. con dividendos, diario desde julio de 1926, y letra a 1 mes, de la [biblioteca de Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/f-f_factors.html). Mercado = (Mkt−RF) + RF. En USD.
- **Robustez:** MSCI World en EUR con dividendos, diario desde 2001 (`load_prices`, inversion-lab) y EONIA/€STR.
- **Por qué no Shiller ni `^GSPC`:** Shiller es mensual y no ve las caídas que se recuperan dentro del mes; `^GSPC` no tiene dividendos, que es justo lo que se pierde quien espera.

**Veredicto**
- **Cierto:** Caídas gana en ≥ 60 % de las ventanas y la mediana del exceso es > 0, en EE. UU. **y** en World.
- **Mito:** gana en ≤ 40 % y la mediana es < 0, en EE. UU. **y** en World.
- **Depende:** cualquier otro caso.

**Se informa, no decide**
- **La otra mitad de la frase:** rentabilidad a 12 meses después de los días con caída ≥ 10 % frente a la de un día cualquiera. Puede que comprar en caídas dé buenas compras y que aun así esperar salga caro.
- Meses de espera, % de aportaciones que acaban sin invertir, diferencia de XIRR (pp al año), p5, p95 y mejor y peor ventana.

**Sensibilidad (18 variantes)**
- EE. UU.: caída {5, 10, 20 %} × ventana {10, 20 años} × efectivo {remunerado, 0 %} = 12.
- World: caída {5, 10, 20 %} × 10 años × efectivo {remunerado, 0 %} = 6. No se hace a 20 años: solo hay unos 25 de datos.

**Lo que ya se sabía al fijar el umbral**
- inversion-lab: el satélite "comprar barato" no compensó en 2014–2026.
- Mito 01: invertir de golpe gana a repartir en 12 meses en el 72–74 % de las ventanas; esperar en efectivo suele costar.
- [Maggiulli](https://ofdollarsanddata.com/even-god-couldnt-beat-dollar-cost-averaging/): incluso comprando en el mínimo exacto, esperar pierde contra DCA en más del 70 % de los periodos de 40 años; fallando el mínimo por 2 meses, en el 97 %.
- [AQR](https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/AQR-Alternative-Thinking---Hold-the-Dip.pdf?sc_lang=en): 196 variantes que compran la caída y luego venden (1965–2025); más del 60 % rinde peor que el índice ajustado por riesgo.
- [Estrada, IESE](https://blog.iese.edu/jestrada/files/2026/06/BTD-USA.pdf): con datos de Shiller, comprar en caídas no mejora la rentabilidad ajustada por riesgo.
- Por todo eso, **el resultado esperado es Mito**. Lo que aporta este análisis es una regla que cualquiera podría seguir, con datos diarios, dividendos, efectivo remunerado y un segundo mercado en euros.

**Límites conocidos**
- Unos 10 periodos independientes de 10 años en EE. UU. y unos 2,5 en World.
- El máximo histórico solo se conoce desde el inicio de cada serie: World empieza en 2001, con la bolsa ya cayendo desde 2000, y sus primeras caídas salen más pequeñas de lo que fueron.
- La caída se mide con dividendos incluidos, así que es algo menor que la que dan los titulares.
- World antes de 2017 es sintético (55 % SPY + 45 % EFA).
- Sin costes ni impuestos. Ninguna de las dos estrategias vende.

*Aclaración (27 dic 2026), antes de descargar o mirar ningún dato:* los empates tampoco entran en la mediana del exceso: el % de ventanas ganadas y la mediana se calculan sobre las mismas ventanas. Cada ventana va de la primera sesión de un mes a la primera del mismo mes 10 años después; ese último día se valora, pero no se aporta.

*Aclaración (27 dic 2026), después de validar los datos y antes de calcular ningún resultado:* el tipo diario de French viene redondeado a dos decimales y, con tipos bajos, sale 0. Se reconstruye desde su fichero mensual, (1 + RF_mes)^(1/sesiones del mes) − 1, y se usa también para obtener el mercado, (Mkt−RF) + RF. Con ello, la diferencia del mercado con el fichero mensual baja de −9,3 a +1,1 pb al año.

### Análisis exploratorios (definidos el 27 dic 2026 después de ver el resultado principal y la sensibilidad, y antes de calcularlos; no deciden el veredicto)
Están en `robustez.py`. Salvo que se diga otra cosa: caída del 10 %, ventanas de 10 años, efectivo remunerado y resumen sin empates. Semilla fija. Se publican salga lo que salga.

- **A. Placebo.** La serie de señales se desplaza en círculo k sesiones, con k al azar entre 252 y n − 252, y se repite el caso principal con esa señal. Conserva cuántos días hay en caída y cuánto duran los episodios, pero rompe su relación con el mercado. 2.000 repeticiones por serie. Se compara la mediana, la media del exceso y el % en que gana de la señal real con la distribución del placebo, y se da el percentil (el % de repeticiones con un valor menor o igual que el real). Si la real queda arriba, esperar a una caída es mejor que esperar al azar, aunque pierda contra DCA.
- **B. Bootstrap por bloques.** Bootstrap estacionario (Politis y Romano) que remuestrea juntas las parejas diarias (rentabilidad del mercado, del efectivo), con bloques de longitud geométrica de media 252 y 1.260 sesiones. 1.000 historias de la misma longitud y calendario por serie y tamaño de bloque. En cada historia se recalculan la señal y el caso principal. Se dan p5, p50 y p95 del % en que gana y de la mediana, y en qué % de historias se cumplen los dos cortes de Mito y los dos de Cierto. Son rangos descriptivos, no p-valores.
- **C. Otros mercados.** Factores diarios de French de Japón, Europa y Asia-Pacífico sin Japón (desde julio de 1990, USD, con dividendos), con el tipo diario reconstruido desde el fichero mensual como en EE. UU. y la letra a 1 mes de EE. UU. como efectivo. Misma regla que el caso principal en cada mercado, y en qué zona cae.
- **D. Superficie de parámetros.** Caída del 1 % al 40 %, de 1 en 1, × ventanas de 5, 10, 15, 20 y 30 años × efectivo {remunerado, 0 %} en EE. UU. (400 combinaciones), y × 5 y 10 años en World (160). % en que gana, mediana, p5, p95 y zona de cada una. Sirve para ver si el 10 % es un punto raro, no para elegir el mejor.
- **E. Elegir con el pasado.** Con las ventanas de EE. UU. que terminan antes del 1 ene 1976, se elige la caída (1 % a 40 %) con mayor mediana del exceso. Se evalúa en las que empiezan desde el 1 ene 1976, junto al 10 %. Una sola partición.
- **F. Espera con tope.** Se compra en la caída del 10 % o en la primera sesión a M meses naturales de la aportación, lo que llegue antes (M = 3, 6, 12 y 24). Completo en las dos series y, en EE. UU., por separado en las ventanas que terminan antes del 1 ene 1976 y en las que empiezan desde esa fecha. La idea nace de haber visto que las esperas largas son las que pierden.
- **G. Definición de la señal.** (1) Máximo de las últimas 252 sesiones en vez del histórico. (2) Caída medida con `^GSPC`, sin dividendos, como en los titulares, invirtiendo en el mercado de French. Cada sesión de French usa el último cierre de `^GSPC` anterior a ese día (los sábados hasta 1952, el del viernes). Se compara con la señal de French en las mismas ventanas, con las dos series empezando en 1928. (3) Comprar 1 y 5 sesiones más tarde de lo que marca la señal.
- **H. ¿Cuándo gana esperar?** Por ventana, el exceso frente a la prima anualizada de la bolsa sobre el efectivo en esa ventana. Correlación de Spearman, y % en que gana y mediana por quintil de la prima. Usa el futuro a propósito: es una explicación a posteriori, no una señal utilizable.
- **I. Paradoja de la otra mitad.** En EE. UU., la rentabilidad a 12 meses tras una señal gana en 8 de las 10 décadas comparables y empata en el total. Se cuantifica con el reparto de sesiones con señal por década, el total sin los años 30 y la media con el mismo peso para cada década comparable (media de las medias y de las medianas de cada década).

## 3. Datos y periodo

| serie | qué es | divisa | dividendos | periodo | sesiones | ventanas de 10 años |
|---|---|---|---|---|---|---|
| EE. UU. (principal) | mercado de French, (Mkt−RF) + RF, versión *202610 CRSP* | USD | Sí | 1 jul 1926 – 30 oct 2026 | 26.360 | 1.084 (inicios jul 1926 – oct 2016) |
| World (robustez) | MSCI World, `load_prices()["world"]` de inversion-lab: 55 % SPY + 45 % EFA hasta 2017, URTH después; pasado a euros con el EUR/USD de FRED (corrección de arriba) | EUR | Sí | 28 ago 2001 – 9 dic 2026 | 6.597 | 184 (inicios sep 2001 – dic 2016) |

- **Efectivo:** EE. UU., letra a 1 mes de French, con el tipo diario reconstruido desde el fichero mensual (aclaración de la sección 2). World, EONIA hasta 2019 y €STR después (BCE), ACT/360, compuesto día a día y sin suelo: con tipos negativos (mínimo −0,59 % en 2022) el efectivo pierde.
- **Rentabilidad anualizada:** EE. UU., mercado 10,35 % y efectivo 3,29 %. World, 7,56 % y 1,31 %.
- **Revisión previa** (`revisar_datos.py`): el calendario del efectivo es el de los precios; dos huecos de más de 5 días en EE. UU., los dos reales (cierre bancario de marzo de 1933 y septiembre de 2001); ventanas esperadas y obtenidas iguales.
- **Validación** del cargador de French: en `data/README.md` de [inversion-lab](https://github.com/MiguelDiezV/inversion-lab).
- Nominal, sin costes ni impuestos. Las series se cortan en una fecha fija (`FECHA_FIN_EEUU`, `FECHA_FIN_WORLD`) para que las ventanas sean las mismas si se reproduce otro día.

## 4. Método
Para cada ventana, de la primera sesión de un mes a la primera del mismo mes 10 años después (120 aportaciones de 1):

- **DCA:** cada aportación compra al cierre de su día. W_DCA = Σ P_fin / P_t.
- **Caídas:** la aportación del día t espera en efectivo (índice G) hasta la primera sesión s ≥ t con señal y entonces compra: vale (G_s / G_t) · (P_fin / P_s). Si no hay señal antes de fin, sigue en efectivo: G_fin / G_t.
- **Señal del día d:** P_{d−1} ≤ máx(P hasta d−1) · 0,9. Solo usa cierres anteriores a d; se compra al cierre de d, como DCA.
- **Exceso** = W_caídas / W_DCA − 1. Empates (exceso = 0) aparte; % y mediana sin ellos.
- **Diferencia de XIRR:** la de las dos series de flujos (120 aportaciones y el valor final), en pp al año.
- **Comprobación:** `simular` (vectorizado) coincide con un bucle día a día en las 1.084 + 184 ventanas, con una diferencia relativa máxima de 1,8 × 10⁻¹⁵. Las ocho mutaciones del código probadas (cambiar `<=` por `<`, quitar el desfase de un día, no remunerar el efectivo…) hacen fallar algún test.
- **Veredicto:** la regla de la sección 2, en `veredicto()`.
- **Reproducir:** `analisis.py` (caso principal, sensibilidad y diagnósticos), `robustez.py` (exploratorios A–I) y `figuras.py`.

## 5. Resultado

| 10 años, efectivo remunerado | EE. UU. | World |
|---|---|---|
| ventanas (empates) | 1.084 (57) | 184 (0) |
| **Caídas gana en** | **26,7 %** | **16,3 %** |
| **mediana del exceso** | **−1,73 %** | **−2,52 %** |
| p5 – p95 | −27,01 % – +1,81 % | −6,88 % – +1,35 % |
| mejor ventana | +3,44 % (inicio mar 1968) | +1,55 % (sep 2001) |
| peor ventana | −39,33 % (feb 1991) | −7,43 % (ene 2012) |
| diferencia de XIRR, mediana (p5 – p95) | −0,33 pp (−5,94 – +0,34) | −0,48 pp (−1,34 – +0,26) |
| espera media por ventana, mediana | 8,2 meses | 7,6 meses |
| sesiones con señal | 38,2 % | 37,3 % |

Las dos series cumplen los dos cortes de "Mito" (≤ 40 % y mediana < 0): **el veredicto es Mito**.

![Exceso de esperar a una caída del 10 % frente a DCA, por mes de inicio, en EE. UU. y World](figuras/exceso_por_inicio.png)

- **La pérdida es asimétrica:** cuando esperar gana, gana poco (p95 +1,8 %); cuando pierde, puede perder mucho. Las 108 ventanas de EE. UU. que pierden más de un 10 % empiezan todas entre 1986 y 1995: entre el 25 ene 1991 y el 5 ago 1998 no hubo ninguna sesión con señal, y esas aportaciones esperaron en efectivo mientras la bolsa subía (o hasta el final de la ventana). Sin las que empiezan entre 1983 y 1997, Caídas gana en el 31,8 % y la mediana es −1,2 %: sigue en zona de mito.
- **La peor ventana** (feb 1991 – feb 2001) guarda 91 aportaciones hasta el 5 de agosto de 1998, con una espera media de 3,8 años. Entre 1991 y 1998 la caída máxima fue del 9,9 % (27 oct 1997): por una décima no compró antes.
- **Los 57 empates** empiezan entre noviembre de 1929 y julio de 1934: la bolsa estuvo un 10 % o más por debajo del máximo de 1929 en todas sus aportaciones (con dividendos, no lo recuperó hasta el 3 ene 1945), así que Caídas invirtió cada mes, igual que DCA.
- **Las victorias de los años 60 y 70 son del interés:** con el efectivo al 0 %, Caídas pasa de ganar en el 65 % al 14 % de las ventanas que empiezan en los 60, y del 82 % al 0 % en los 70. Esas décadas tuvieron letras altas y una bolsa que apenas les sacaba ventaja.

**La otra mitad de la frase: las compras sí son buenas**

![Cuánto más barato compró cada aportación que esperó, según los meses de espera](figuras/ventaja_por_espera.png)

Con toda la serie (una aportación por mes, sin ventanas), las que esperan hasta 3 meses compran más barato que el día de la aportación, contando el interés, en el 94,7 % de los casos en EE. UU. y en el 93,8 % en World. Las que esperan más de 24 meses, en el 2,5 % y el 0 %. La mitad de las aportaciones que esperan lo hacen más de 10,6 meses en EE. UU. y 8,1 en World. El problema no es la compra: es el tiempo fuera.

La rentabilidad a 12 meses tras una sesión con señal es casi la misma que tras una sin señal (mediana +13,84 % frente a +13,96 % en EE. UU.; +13,19 % frente a +9,27 % en World). Pero en EE. UU. gana en 8 de las 10 décadas en que se pueden comparar (fallan los años 20 y 40); el empate del total viene de los años 30 (apartado I).

## 6. Sensibilidad
**Pre-registrada (18 variantes, `resultados/sensibilidad.csv`): las 18 en zona de mito.**

| serie | caída | años | efectivo remunerado: gana / mediana | efectivo al 0 %: gana / mediana |
|---|---|---|---|---|
| EE. UU. | 5 % | 10 | 32,8 % / −0,43 % | 21,2 % / −0,89 % |
| EE. UU. | **10 %** | **10** | **26,7 % / −1,73 %** | 9,4 % / −4,10 % |
| EE. UU. | 20 % | 10 | 31,0 % / −3,50 % | 20,1 % / −7,50 % |
| EE. UU. | 5 % | 20 | 23,7 % / −0,35 % | 9,4 % / −0,82 % |
| EE. UU. | 10 % | 20 | 18,6 % / −1,92 % | 0,0 % / −3,34 % |
| EE. UU. | 20 % | 20 | 17,5 % / −8,02 % | 2,8 % / −12,89 % |
| World | 5 % | 10 | 39,7 % / −0,04 % | 36,4 % / −0,04 % |
| World | **10 %** | **10** | **16,3 % / −2,52 %** | 14,7 % / −2,84 % |
| World | 20 % | 10 | 19,6 % / −7,18 % | 16,8 % / −7,07 % |

Cuanto mayor es la caída exigida, más se espera (mediana de 1,8 meses con el 5 % y 18,6 con el 20 %, EE. UU. a 10 años) y más se pierde en mediana.

### Análisis exploratorios (definidos después de ver el resultado; no deciden el veredicto)
Definidos al final de la sección 2 antes de calcularlos (commit `f895014`); código en `robustez.py`, resultados en `resultados/robustez_*.csv`. Salvo que se diga otra cosa: caída del 10 %, 10 años y efectivo remunerado. Los percentiles del placebo y los rangos del bootstrap describen; no son p-valores.

| | qué se hizo | cifra clave | qué significa |
|---|---|---|---|
| A | Placebo: la señal real desplazada en círculo, 2.000 veces por serie | EE. UU.: mediana real −1,73 %; placebo p50 −4,32 % (p5 −6,83 %, p95 −1,69 %); 1.893 de los 2.000 placebos (94,65 %) quedan igual o por debajo. World: 1.410 (70,50 %) | En EE. UU., en mediana, esperar a una caída de verdad cuesta menos que esperar lo mismo en días al azar: la señal tiene algo de información. Con la media no se distingue (60,75 %), y no basta para ganar a DCA. En World no se distingue del azar. |
| B | Bootstrap estacionario de (mercado, efectivo), 1.000 historias por serie y bloque | Historias en zona de mito: EE. UU. 77,7 % (bloques de 1 año) y 87,4 % (5 años); en zona de cierto, 2,2 % y 0,9 %. World: 62,2–63,5 % mito y 18,7–20,2 % cierto | En la mayoría de las historias remuestreadas de EE. UU. el resultado también cae en zona de mito. World es corta (184 ventanas, unos 25 años) y su rango es ancho. Los bloques rompen las dependencias de más de 1 o 5 años (tendencias largas, regímenes de tipos). |
| C | French: Japón, Europa y Asia-Pacífico sin Japón, en USD, desde jul 1990 (316 ventanas) | Japón: gana 64,9 %, mediana +0,27 % (**cierto**). Europa: 43,0 %, −0,98 % (intermedia). Asia-Pacífico: 48,7 %, −0,15 % (intermedia). EE. UU. en el mismo periodo: 24,4 %, −3,26 % (mito) | **No se repite fuera de EE. UU.** En Japón esperar ganó; en Europa y Asia-Pacífico, casi empate. Sí se repite el tamaño: donde gana, gana poco (Japón p95 +0,98 %). |
| D | Superficie: caída 1–40 % × {5, 10, 15, 20, 30} años × efectivo {remunerado, 0 %} en EE. UU. (400) y × {5, 10} en World (160) | EE. UU.: 382 mito, 18 intermedias (16 a 5 años y 2 a 10), 0 cierto. World: 129 mito, 30 intermedias, 1 cierto (caída del 2 % a 10 años con efectivo remunerado: 63,0 %, mediana +0,02 %) | El 10 % no es un punto raro. La única zona de cierto es de World, con una caída tan pequeña que la regla casi es DCA. |
| E | Caída elegida con las ventanas de EE. UU. que acaban antes de 1976 | Elige el 1 % (mediana −0,06 % antes de 1976). Desde 1976: gana 49,2 %, mediana −0,01 % (intermedia). El 10 % fijo, desde 1976: 21,2 %, −3,74 % | Con el pasado, la mejor caída es la más pequeña posible: la que más se parece a DCA. |
| F | Espera con tope de 3, 6, 12 y 24 meses | Mejor tope, 3 meses: EE. UU. gana 18,3 %, mediana −0,96 %; World 10,3 %, −0,97 %. Las 8 variantes y los 2 tramos de EE. UU. (antes y después de 1976), en zona de mito | Limitar la espera reduce la pérdida, no la convierte en ganancia. La idea nace de haber visto el resultado. |
| G | Máximo de 252 sesiones; caída de `^GSPC` sin dividendos (desde 1928); comprar 1 o 5 sesiones tarde | 252 sesiones: EE. UU. 17,6 % / −3,24 %, World 0,0 % / −4,12 %. `^GSPC`: 33,7 % / −1,02 % (con French en las mismas ventanas, 27,2 % / −1,74 %). Tarde: 26,1–29,4 % en EE. UU., 12,5–25,5 % en World | Las 8 variantes, en zona de mito. Con la caída de los titulares (`^GSPC`) hay señal en el 53,6 % de las sesiones (38,8 % con French) y se pierde algo menos. |
| H | Exceso frente a la prima anualizada de la bolsa sobre el efectivo en la ventana (a posteriori) | Spearman −0,70 en EE. UU. y −0,71 en World. EE. UU.: con prima < 2,7 % al año (primer quintil) Caídas gana en el 86,4 %; con prima > 8,5 % (dos últimos), en el 0–2 % | Esperar gana cuando la bolsa apenas supera al efectivo. Solo se sabe al final: no es una señal utilizable. Encaja con Japón: su bolsa rindió unos 3 % al año en USD desde 1990, con letras al 2,7 %. |
| I | Paradoja de la otra mitad (EE. UU.) | El 29,7 % de las sesiones con señal son de los años 30, sin sesiones sin señal con las que comparar (r12 mediana +3,3 %). Sin los años 30: +15,87 % con señal y +13,96 % sin ella. Mismo peso por década (10 comparables): medianas medias +17,63 % y +14,40 % | Las compras tras una caída fueron mejores en casi todas las décadas. El empate del total es un efecto de composición. |

**Variantes probadas.** Pre-registradas: el caso principal y las 18 de sensibilidad. Exploratorias: 580 resultados de la regla (560 de la superficie, que incluyen las 18 de sensibilidad, y 4 de C, 8 de F y 8 de G), una selección con el pasado (40 caídas candidatas), 8.000 historias de placebo y bootstrap, y los diagnósticos H e I. Con tantas variantes, alguna sale en otra zona por azar.

### Lo que va en contra del veredicto
- **Otros mercados (C):** en Japón esperar a una caída del 10 % ganó en el 64,9 % de las ventanas; en Europa y Asia-Pacífico quedó en zona intermedia. El "Mito" se apoya en EE. UU. y en un World que es en gran parte EE. UU.
- **World no es una segunda prueba independiente:** más de la mitad es EE. UU. (55 % en la parte sintética, más en URTH), y solo da unos 2,5 periodos de 10 años sin solapar. En los 182 meses de inicio comunes, el exceso de EE. UU. y el de World tienen el mismo signo en 180 (correlación 0,80), y EE. UU. con esos inicios da 15,4 % y −3,08 %, cerca de World (16,3 % y −2,52 %).
- **World con caídas pequeñas (D y sensibilidad):** con el 2 % a 10 años, zona de cierto (63,0 %, mediana +0,02 %); con el 5 % (variante pre-registrada), 39,7 %, a 0,3 puntos del corte. Antes de corregir la divisa eran 6 combinaciones en zona de cierto, con medianas de hasta +0,24 %: estos bordes dependen del ruido del tipo de cambio. La ventaja es mínima y no aparece en EE. UU.
- **Pocas décadas mandan:** sin las ventanas que empiezan entre 1983 y 1997 el veredicto se mantiene, pero en EE. UU. el 65 % y el 82 % de las ventanas de los años 60 y 70 ganan, por el interés.
- **La señal tiene información (A e I):** comprar en caídas fue mejor que comprar en días al azar y dio mejores rentabilidades a 12 meses en 8 de 10 décadas. El mito no es que las caídas sean malas compras.
- **En el bootstrap de World (B),** el 19–20 % de las historias caen en zona de cierto.

## 7. Límites
- **Pocos periodos independientes:** unos 10 de 10 años en EE. UU. y 2,5 en World; las ventanas están solapadas.
- **EE. UU. es uno de los mercados que mejor han ido.** Con una prima de la bolsa menor, esperar sale mejor (H y Japón).
- **En USD (EE. UU. y C) o en EUR con divisa (World):** no es lo que vive cada inversor local.
- **World antes de 2017 es sintético** y empieza en 2001, con la bolsa ya cayendo: su primer máximo es más bajo que el de 2000.
- **La caída se mide con dividendos:** es menor que la de los titulares. Con `^GSPC` (G) hay más señales, y el resultado sigue en zona de mito.
- **El efectivo rinde el tipo a corto sin costes**, mejor de lo que da una cuenta normal; con el efectivo al 0 % Caídas pierde más.
- **Sin costes ni impuestos:** ninguna de las dos estrategias vende, así que no hay plusvalías durante la ventana; tampoco se cobran comisiones de compra.
- **Exploratorios definidos después de ver el resultado:** describen la robustez; no son una segunda prueba del veredicto.
