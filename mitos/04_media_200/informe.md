# Mito 04: "Sal del mercado cuando pierda la media de 200 sesiones"

**Veredicto:** Depende: protege, pero cuesta dinero. En ventanas de 10 años, salir bajo la media de 200 sesiones acaba con más dinero que quedarse en el 33,1 % de las de EE. UU. y el 37,6 % de las del MSCI World en euros (medianas de −11,4 % y −36,4 %), pero cae menos que una mezcla fija con la misma bolsa en el 78,5 % y el 65,3 % (+8,1 y +4,3 pp de caída máxima). **La protección en World no es firme:** depende de 2008 y de cómo se pasen los precios a euros (en las ventanas desde 2011, protege en el 39 % con el tipo de cambio de FRED y en el 96–100 % con otras dos versiones de los datos). En Europa y Asia-Pacífico desde 1990 la regla ganó dinero (exploratorio).

*Corrección de datos (27 dic 2026).* World se pasa de USD a euros con el EUR/USD de Yahoo (`EURUSD=X`). Comparado con el de la Reserva Federal (FRED `DEXUSEU`), desde agosto de 2010 el valor que Yahoo fecha en un día es, en la práctica, el del día anterior (de 2011 a 2026 se aleja de media un 0,09–0,25 % del FRED de la víspera y un 0,22–0,54 % del FRED del mismo día). El precio de cada sesión se dividía así por el cambio de la víspera, y la serie diaria en euros ganaba ruido. Se corrige en inversion-lab (rama `divisa-fred`): FRED pasa a ser la fuente en todo el periodo, con su último valor en sus festivos y, después de su último dato, Yahoo de la sesión siguiente. Se elige FRED porque su hora está documentada (mediodía de Nueva York del mismo día), no por el resultado. Esta corrección se decidió **después de ver los resultados publicados**. La regla, los umbrales del veredicto y las variantes no cambian, y se publican las cifras de antes y de después salga lo que salga.

| World, caso principal | antes | después |
|---|---|---|
| Media200 gana dinero en | 38,8 % | 37,6 % |
| mediana del exceso | −33,53 % | −36,44 % |
| protege en | 64,1 % | 65,3 % |
| mediana de la mejora | +7,30 pp | +4,31 pp |
| caída máxima mediana: Media200 / mezcla / Quedarse | 20,8 / 28,1 / 33,3 % | 24,2 / 28,5 / 33,7 % |
| operaciones al año (mediana) | 8,1 | 8,7 |
| variantes que protegen, de 28 | 23 | 21 |

El veredicto no cambia: EE. UU. no usa el cambio y sale idéntico, y World sigue en "pierde dinero" y "protege". Pero la mejora mediana de World baja de 7,3 a 4,3 pp, y el contraste de la sección 6 muestra que su protección depende de la versión de los datos.

## 1. La afirmación
"Sal del mercado cuando el índice pierda la media de 200 sesiones y vuelve cuando la recupere: evitas los grandes desplomes."

- **En español:** [Estrategias de Inversión](https://www.estrategiasdeinversion.com/cursos/centro-del-conocimiento/analisis-tecnico/la-media-simple-de-200-es-imprescindible-en-un-n-464295) ("La media simple de 200 es imprescindible en un gráfico", Mónica Triana García, actualizado el 30 ago 2023). Cita un estudio del S&P 500 de 40 años que usaba la media "como guía para entrar o salir" y dice: "lo importante es que nos hubiéramos ahorrado el estar dentro en los momentos en que hay fuertes bajadas". Según ese estudio, la caída máxima fue del 46 % en la bolsa y del 14,85 % con la estrategia. No dice el periodo exacto ni si incluye costes.
- **Versión académica:** Faber, ["A Quantitative Approach to Tactical Asset Allocation"](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) (2006; leída la actualización de febrero de 2013). Compra cuando el precio de fin de mes supera la media de 10 meses y pasa a letras cuando queda por debajo. En el S&P 500 con dividendos de 1901 a 2012: 10,18 % anual compuesto frente al 9,32 % de comprar y mantener, la caída de 1929–32 baja del 83,66 % al 42,24 %, invertido un 70 % del tiempo y menos de una ida y vuelta al año. Sin impuestos, comisiones ni deslizamiento.

La frase promete dos cosas distintas: ganar dinero y caer menos. Aquí se miden las dos por separado.

*Retirado el 27 dic 2026: una frase sin fuente que decía que es la regla de tendencia más citada del análisis técnico.*

## 2. Hipótesis medible
*Pre-registrado el 27 dic 2026, antes de calcular nada con este método. Los datos son los del Mito 03, ya descargados y validados; con ellos no se ha simulado ninguna estrategia de media móvil.*

**Quién:** alguien con un capital ya invertido. Una sola cantidad al inicio de la ventana, sin aportaciones.

- **Referencia (Quedarse):** 100 % bolsa toda la ventana.
- **Media200:** en la sesión d, si el cierre de la víspera es menor que la media simple de los 200 cierres hasta la víspera (incluida), está en efectivo; si no, en bolsa. El cambio se ejecuta al cierre de d, y la posición decidida al cierre de d gana la rentabilidad de d+1. Si al inicio de la ventana la señal dice fuera, empieza en efectivo.
- **Efectivo remunerado:** letra a 1 mes en EE. UU.; EONIA/€STR en World.
- **Coste:** 0,10 % del importe en cada compra y en cada venta. Quedarse también paga su compra inicial, y Media200 la suya si empieza dentro. Sin coste de salida al final en ninguna.
- **Sin impuestos en el caso principal:** en España los traspasos entre fondos no tributan, así que se puede entrar y salir con traspasos a un monetario. El caso de un ETF, que sí tributa, va en la sensibilidad.
- **Mezcla fija (para juzgar la protección):** w % bolsa y el resto en efectivo, rebalanceada a diario y sin costes, con w = fracción de las sesiones de la ventana en que Media200 está en bolsa. Se conoce al final y no paga costes, así que juega a favor de la mezcla. Sirve para saber si la señal protege, o si solo protege tener menos bolsa.

**Datos**
- **Principal:** mercado de EE. UU. con dividendos y letra a 1 mes de Kenneth French (`load_french_daily`, diario desde julio de 1926), hasta el 30 oct 2026. En USD.
- **Robustez:** MSCI World en EUR con dividendos (`load_prices`, inversion-lab; 55 % SPY + 45 % EFA antes de 2017, URTH después) y EONIA/€STR, hasta el 9 dic 2026.
- La media se calcula sobre el índice con dividendos.

**Ventanas:** 10 años, una por mes de inicio, solapadas, de la primera sesión de un mes a la primera del mismo mes 10 años después. Para que todas las variantes usen las mismas ventanas, solo cuentan los inicios con al menos 300 sesiones anteriores. Sin p-valores.

**Métricas por ventana**
- **Dinero:** exceso = W_media200 / W_quedarse − 1. Empates (exceso = 0) aparte, fuera del % y de la mediana.
- **Protección:** mejora = caída máxima de la mezcla fija − caída máxima de Media200, en valor absoluto y con datos diarios. Positiva si Media200 cae menos.

**Veredicto**
- **"Gana dinero"** en una serie: exceso > 0 en ≥ 60 % de las ventanas y mediana > 0. **"Pierde dinero":** ≤ 40 % y mediana < 0.
- **"Protege"** en una serie: mejora > 0 en ≥ 60 % de las ventanas y mediana > 0.
- **Cierto:** gana dinero en EE. UU. **y** en World.
- **Mito:** pierde dinero en EE. UU. **y** en World, y no protege en ninguna de las dos.
- **Depende:** cualquier otro caso. En particular, si pierde dinero pero protege, el veredicto dice cuánto cuesta y cuánto protege.

**Se informa, no decide**
- CAGR, volatilidad, ratio de Sharpe y caída máxima de las tres estrategias; operaciones al año; % del tiempo fuera.
- p5, p95, mejor y peor ventana.
- % de salidas en que se vuelve a entrar más barato, contando interés y costes.
- Qué hizo en 1929–32, 1937, 1973–74, 1987, 2000–02, 2008, 2020 y 2022.

**Sensibilidad (28 variantes)**
- **Bloque 1 (18):** media {100, 200, 300} × revisión {diaria, solo con el cierre de fin de mes y ejecución en la sesión siguiente} × {10, 20 años} en EE. UU. = 12, y × 10 años en World = 6. Incluye el caso principal.
- **Bloque 2 (10), cambiando una sola cosa del caso principal:** coste del 0 % y del 0,50 % en las dos series (4); ejecución 5 sesiones más tarde, como un traspaso lento, en las dos (2); efectivo al 0 % en las dos (2); señal con `^GSPC` sin dividendos desde 1928 en EE. UU. (1); impuestos de un ETF en World (1).
- **Impuestos de un ETF:**
  - Capital inicial de 10.000 € y escala del ahorro de `config.yaml` de inversion-lab (19 % hasta 6.000 €, 21 % hasta 50.000, 23 % hasta 200.000, 27 % hasta 300.000 y 30 % por encima).
  - Cada venta tributa por su ganancia y se paga en la propia venta.
  - Las pérdidas se compensan con ganancias durante los 4 años siguientes.
  - Si se recompra antes de 2 meses, la pérdida no se computa hasta vender lo recomprado.
  - Los intereses tributan cada año.
  - Las dos estrategias liquidan y tributan al final.
  - No se compensan pérdidas con intereses (límite conservador).
  - Fuente: [guía fiscal de los fondos de la CNMV](https://internet.cnmv.es/DocPortal/Publicaciones/Guias/GuiaFiscalidadFondosInversion2026.pdf) (enero de 2026). Confirma los traspasos sin impuestos y que no valen para los ETF (p. 12), la ganancia neta de gastos de compra y venta y el criterio FIFO (p. 7), la escala del 19 % al 30 % (p. 8), la norma de los dos meses (p. 16) y la compensación del 25 % entre intereses y ganancias con 4 años para el resto (p. 17).

**Lo que ya se sabía al fijar la regla**
- Faber (arriba) y otros encuentran una rentabilidad parecida a la del índice con caídas mucho menores.
- [Zakamulin (2014)](https://ideas.repec.org/a/pal/assmgt/v15y2014i4d10.1057_jam.2014.25.html), *Journal of Asset Management* 15(4): los resultados publicados de estas reglas tienen "a considerable data-mining bias and ignores important market frictions", y con costes y fuera de muestra su rendimiento está "highly overstated".
- Mito 02: los mejores días caen pegados a los peores, y quien sale tras una caída puede perderse los dos.
- Mito 03: estar fuera del mercado cuesta; esperar a una caída del 10 % pierde contra aportar cada mes.
- Por todo eso, **el resultado esperado es Depende**.

**Límites conocidos**
- Ventanas solapadas y pocas crisis independientes: unos 10 periodos de 10 años en EE. UU. y unos 2,5 en World.
- World antes de 2017 es sintético y lleva mucha bolsa de EE. UU.
- 200 es un número popular elegido a toro pasado.
- La media sobre un índice con dividendos da menos señales que sobre el precio de los titulares.

*Aclaración (27 dic 2026), antes de calcular nada:* concreciones de la regla sin cambiarla.
- En la sesión de inicio de la ventana (t0), Quedarse compra al cierre y Media200 compra también si la señal de t0 dice dentro. W se mide desde el capital antes de esa compra hasta el cierre de la última sesión de la ventana, que se valora pero no opera. w es la fracción de las rentabilidades diarias de la ventana (de t0+1 al final) en que Media200 está en bolsa. Las caídas máximas se miden sobre el valor diario de cada estrategia en la ventana, con los costes restados el día en que se pagan.
- La protección usa todas las ventanas: una mejora de 0 no cuenta como "protege".
- Revisión mensual: la señal se mira solo con el cierre de la última sesión del mes, contra la media de las N sesiones hasta ese cierre, y se ejecuta al cierre de la primera sesión del mes siguiente (el mismo desfase de un día que la revisión diaria).
- Ejecución 5 sesiones más tarde: la posición del cierre de d es la que la regla diaria habría tomado al cierre de d − 5.
- Señal con `^GSPC`: en cada sesión de French se usa el último cierre de `^GSPC` anterior a ese día y la media de los 200 cierres de `^GSPC` hasta él; se invierte en el mercado de French. Solo cuentan las ventanas del caso principal con al menos 300 sesiones de `^GSPC` antes del inicio, y en ellas se compara con la señal de French.
- Impuestos: con todo dentro o todo fuera hay un único lote, así que el FIFO no cambia nada. Que la norma de los dos meses mire también las compras de los dos meses anteriores no afecta: lo comprado antes de una venta total se vende en ella. Los intereses de cada año natural se pagan al pasar el efectivo a bolsa, en la última sesión del año si sigue en efectivo, o al final; los intereses negativos de un año no se compensan. Cada impuesto se paga con el efectivo de ese momento como la diferencia de cuota de la base del ahorro del año. Una pérdida realizada después de una ganancia del mismo año no devuelve el impuesto ya pagado; queda para ganancias posteriores (año en curso y 4 siguientes). Las dos simplificaciones juegan en contra de Media200.

### Análisis exploratorios (definidos el 27 dic 2026 después de ver el resultado principal y la sensibilidad, y antes de calcularlos; no deciden el veredicto)
Están en `robustez.py` y usan la misma simulación por ventana que el caso principal. Salvo que se diga otra cosa: media de 200 sesiones, revisión diaria, coste del 0,10 %, efectivo remunerado, ventanas de 10 años con al menos 300 sesiones anteriores, dinero sin empates y protección con todas las ventanas. Semilla fija. Se publican salga lo que salga.

- **A. Placebo.** La serie de señales (dentro/fuera, desde la primera sesión con media) se desplaza en círculo k sesiones, con k al azar entre 252 y n − 252, y se aplica con el mismo desfase de un día. Conserva el % de tiempo fuera y la duración de las salidas, pero rompe su relación con el mercado. 2.000 repeticiones por serie. Para el % en que gana, la mediana del exceso, el % en que protege y la mediana de la mejora, se da el percentil de la señal real dentro del placebo (el % de repeticiones con un valor menor o igual). Si la real queda arriba, salir bajo la media es mejor que salir el mismo tiempo al azar.
- **B. Bootstrap por bloques.** Bootstrap estacionario (Politis y Romano) que remuestrea juntas las parejas diarias (rentabilidad del mercado, del efectivo), con bloques de longitud geométrica de media 252 y 1.260 sesiones. 1.000 historias de la misma longitud y calendario por serie y tamaño de bloque. En cada historia se reconstruye el índice, se recalcula la señal y se repite el caso principal. Se dan p5, p50 y p95 del % en que gana, de la mediana del exceso, del % en que protege y de la mediana de la mejora, y en qué % de historias se cumple "gana", "pierde" y "protege". Son rangos descriptivos, no p-valores.
- **C. Otros mercados.** Factores diarios de French de Japón, Europa y Asia-Pacífico sin Japón (desde julio de 1990, USD, con dividendos), con la letra a 1 mes de EE. UU. como efectivo, como en el Mito 03. Misma regla en cada mercado: en qué zona de dinero cae, si protege y qué caso del veredicto sería si fuera la única serie.
- **D. Superficie.** Media de 20 a 400 sesiones, de 10 en 10, × ventanas de 5, 10 y 20 años en EE. UU. (117 combinaciones) y × 5 y 10 años en World (78). Para que todos los puntos usen las mismas ventanas, aquí solo cuentan los inicios con al menos 400 sesiones anteriores. % en que gana, mediana, % en que protege, mediana de la mejora y zona de cada una, y el puesto del 200 entre las 39 medias. Sirve para ver si el 200 es un punto raro, no para elegir la mejor.
- **E. Elegir con el pasado.** Con las ventanas de 10 años de EE. UU. que terminan antes del 1 ene 1976 (con 400 sesiones anteriores, como en D), se elige la media (20 a 400, de 10 en 10) con mayor mediana del exceso. Se evalúa en las que empiezan desde el 1 ene 1976, junto a la de 200. Una sola partición.
- **F. Banda.** Sale si el cierre queda más de un b % por debajo de la media (cierre < media · (1 − b)) y vuelve si la supera en lo mismo (cierre ≥ media · (1 + b)); entre medias mantiene la posición. b = 1, 2 y 3 %. Al principio de la serie, la posición inicial es la de la regla sin banda. Con b = 0 es el caso principal. En las dos series.
- **G. Dependencia de las crisis.** Caso principal sin las ventanas que se solapan con 1929–32 (EE. UU.) y sin las que se solapan con 2008 (las dos series), con las fechas de las crisis de "se informa". Y por década de inicio de la ventana.
- **H. Antes y después de publicarse.** Ventanas que terminan antes del 1 ene 2007 y ventanas que empiezan desde esa fecha (Faber la presentó como documento de trabajo en mayo de 2006 y se publicó en *The Journal of Wealth Management* en la primavera de 2007). En World no hay ventanas que terminen antes de 2007, así que solo se da la segunda.

## 3. Datos y periodo

| serie | qué es | periodo | sesiones | ventanas de 10 años |
|---|---|---|---|---|
| EE. UU. (principal) | mercado de French con dividendos, USD (versión *202610 CRSP*) | 1 jul 1926 – 30 oct 2026 | 26.360 | 1.071 (inicios ago 1927 – oct 2016) |
| World (robustez) | MSCI World con dividendos, EUR (55 % SPY + 45 % EFA hasta 2017, URTH después; EUR/USD de FRED) | 28 ago 2001 – 9 dic 2026 | 6.597 | 170 (nov 2002 – dic 2016) |
| `^GSPC` (señal de una variante) | S&P 500 sin dividendos (Yahoo) | 30 dic 1927 – 30 oct 2026 | 24.826 | 1.051 |

- **Efectivo:** letra a 1 mes de French y EONIA/€STR del BCE, como en el Mito 03. Rentabilidad anual: EE. UU., mercado 10,35 % y efectivo 3,29 %; World, 7,56 % y 1,31 %. Nominal. A 20 años, 951 ventanas.

## 4. Método
- **Señal y posición:** D_x = 1 si P_x ≥ media de P_{x−199}…P_x; la posición desde el cierre de d es D_{d−1}. La sesión d rinde P_d / P_{d−1} en bolsa o G_d / G_{d−1} en efectivo.
- **Costes:** factor (1 − 0,001) en la compra inicial y en cada cambio al cierre de d < f. **Mezcla:** Π (w · r_bolsa + (1 − w) · r_efectivo). **Caída máxima:** sobre el valor diario. **Impuestos:** `simular_impuestos`, un bucle de eventos.
- **Comprobación:** `simular` coincide con un bucle día a día independiente (caja y participaciones) en las 1.071 + 170 ventanas reales, con una diferencia relativa máxima de 1,5 × 10⁻¹⁴. Las 9 mutaciones probadas del código (quitar el desfase, adelantar la posición, olvidar el coste, `>` por `>=`, media de 199…) y las 8 de `robustez.py` hacen fallar algún test.
- **Reproducir:** `analisis.py`, `robustez.py` y `figuras.py` (README).

## 5. Resultado

| 10 años, coste 0,10 %, efectivo remunerado | EE. UU. | World |
|---|---|---|
| ventanas (empates) | 1.071 (0) | 170 (0) |
| **Media200 acaba con más dinero en** | **33,1 %** | **37,6 %** |
| **mediana del exceso** | **−11,41 %** | **−36,44 %** |
| p5 – p95 | −31,15 % – +65,32 % | −54,58 % – +37,87 % |
| mejor / peor ventana (inicio) | +217,97 % (abr 1928) / −54,50 % (mar 2009) | +41,03 % (sep 2005) / −58,63 % (sep 2015) |
| **protege (mejora > 0) en** | **78,5 %** | **65,3 %** |
| **mediana de la mejora** | **+8,14 pp** | **+4,31 pp** |
| caída máxima mediana: Media200 / mezcla / Quedarse | 19,7 / 27,5 / 34,3 % | 24,2 / 28,5 / 33,7 % |
| tiempo fuera / operaciones al año (medianas) | 25,1 % / 5,6 | 22,0 % / 8,7 |

Las dos series pierden dinero (≤ 40 % y mediana < 0) y las dos protegen (≥ 60 % y mediana > 0): **el veredicto es Depende**.

![Exceso de dinero de Media200 por mes de inicio](figuras/exceso_por_inicio.png)

![Protección y dinero de cada ventana](figuras/dinero_y_proteccion.png)

- **Gana si la ventana empieza poco antes de un desplome largo:** las 25 de EE. UU. que empiezan antes de septiembre de 1929 (+80 % a +218 %), casi todas las de 1960–69 y 1999–2001 y, en World, justo las 64 que empiezan hasta febrero de 2008. No basta con contenerlo: las de EE. UU. que empiezan en 2003–2008 pierden todas. Casi todas las que ganan también protegen (354 de 355 y 64 de 64).
- **Pierde por las salidas en falso:** de 277 salidas en EE. UU., solo en el 22,4 % vuelve a entrar más barato, con interés y costes (mediana −1,16 %); en World, el 25,7 % de 109.
- **Crisis** (`resultados/crisis.csv`), Media200 frente a Quedarse: 1929–32, −18,1 % frente a −78,3 %; 1973–74, −1,6 % frente a −41,6 %; 2008, −13,4 % frente a −44,7 % (World: +4,6 % frente a −44,7 %). También perdió menos en 1937, 2000–02, 2020 y 2022. Peor en 1987 (−24,7 % frente a −21,8 %: vendió tras la caída del 19 de octubre y se perdió el rebote) y en World 2022 (−14,2 % frente a −8,3 %, 13 cambios de posición; 21 antes de corregir la divisa).
- **Periodo completo** (`resultados/estadisticas.csv`; CAGR, volatilidad, Sharpe y caída máxima de Media200 / Quedarse / mezcla): EE. UU., 10,04 / 10,18 / 8,58 %; 11,6 / 17,5 / 12,7 %; 0,60 / 0,46 / 0,46; 41,1 / 83,9 / 72,0 %. World, 6,75 / 9,40 / 7,75 %; 12,0 / 19,1 / 14,6 %; 0,50 / 0,50 / 0,50; 28,5 / 53,3 / 41,9 %. En un camino de 99 años, lo ahorrado en 1929–32 dura hasta el final; por ventanas, solo lo aprovechan las que empiezan antes.
- **Frente a la mezcla fija, en dinero** (cálculo posterior a ver los resultados, `posteriores.py`, `resultados/posterior_mezcla.csv`): Media200 acaba con más dinero que la mezcla con su misma bolsa media en el 56,5 % de las ventanas de EE. UU. (mediana +4,29 %) y en el 40,6 % de las de World (mediana −23,67 %). En EE. UU. la señal aporta algo frente a tener menos bolsa; en World, no.
- **Contraste con Faber** (EE. UU., 1927–2012, `resultados/contraste_literatura.csv`; Quedarse, CAGR del 9,47 % y caída máxima del 83,9 %). Con revisión mensual y sin costes, como él, Media200 da un 9,24 % y una caída del 55,8 %. Con revisión diaria, un 10,49 % y un 39,4 % sin costes, y un 9,86 % y un 41,1 % con el 0,10 %. Faber (1901–2012) da 10,18 % frente a 9,32 %, y en 1929–32 una caída del 42,24 % frente al 83,66 % (cifras comprobadas en su PDF de febrero de 2013, pp. 22–23). Coincide la caída mucho menor. Su ventaja en rentabilidad aparece aquí con revisión diaria, también con costes, pero no con la mensual. Es un único camino que empieza antes de 1929; por ventanas de 10 años, la regla pierde dinero.

## 6. Sensibilidad
**Pre-registrada (28 variantes, `resultados/sensibilidad.csv`): ninguna gana dinero; 24 pierden y 4 quedan en zona intermedia; 21 protegen** (23 antes de corregir la divisa). Celdas: gana dinero en / mediana del exceso / protege en.

| media | revisión | EE. UU. 10 años | EE. UU. 20 años | World 10 años |
|---|---|---|---|---|
| 100 | diaria | 32,3 % / −20,93 % / 81,8 % | 29,4 % / −28,27 % / 96,0 % | 10,0 % / −45,68 % / 41,8 % |
| 100 | mensual | 34,2 % / −16,14 % / 65,8 % | 32,2 % / −35,52 % / 69,8 % | 39,4 % / −29,01 % / 58,8 % |
| **200** | **diaria** | **33,1 % / −11,41 % / 78,5 %** | 30,0 % / −17,83 % / 86,3 % | **37,6 % / −36,44 % / 65,3 %** |
| 200 | mensual | 34,6 % / −14,21 % / 64,1 % | 38,2 % / −16,19 % / 76,3 % | 42,4 % / −22,25 % / 90,6 % |
| 300 | diaria | 31,6 % / −12,34 % / 61,8 % | 41,4 % / −10,57 % / 71,0 % | 37,1 % / −42,76 % / 54,1 % |
| 300 | mensual | 35,1 % / −12,19 % / 56,2 % | 45,4 % / −5,30 % / 70,1 % | 37,6 % / −35,20 % / 42,9 % |

| cambio (media de 200, diaria, 10 años) | EE. UU. | World |
|---|---|---|
| coste 0 % | 43,1 % / −6,09 % / 78,9 % | 40,0 % / −31,04 % / 90,0 % |
| coste 0,50 % | 14,9 % / −28,79 % / 53,1 % | 6,5 % / −53,65 % / 41,8 % |
| ejecución 5 sesiones más tarde | 26,8 % / −10,20 % / 74,2 % | 40,0 % / −17,50 % / 90,6 % |
| efectivo al 0 % | 19,8 % / −16,65 % / 78,5 % | 37,1 % / −36,28 % / 64,7 % |
| señal con `^GSPC` sin dividendos | 39,2 % / −6,84 % / 89,0 % | — |
| impuestos de un ETF (10.000 €) | — | 37,1 % / −34,61 % / 65,3 % |

- **`^GSPC`:** con la señal de French en esas 1.051 ventanas, 31,9 % y −12,38 %; sin dividendos sale más (29,8 % del tiempo frente a 25,1 %) y pierde menos. **ETF:** dinero neto de impuestos; protección antes de impuestos. Los impuestos casi no cambian el exceso (mediana −36,44 % antes y −34,61 % después) porque las dos estrategias pierden en impuestos una parte parecida de su dinero final: mediana del 12,9 % Media200 y del 13,2 % Quedarse (cálculo posterior a ver los resultados, `resultados/posterior_impuestos.csv`; incluye lo que deja de rendir el impuesto pagado durante la ventana). Media200 paga una parte mayor que Quedarse en el 42,4 % de las ventanas.

### Análisis exploratorios (definidos después de ver el resultado; no deciden el veredicto)
Definidos en la sección 2 antes de calcularlos (commit `4ebeefb`); resultados en `resultados/robustez_*.csv`. Percentiles y rangos describen; no son p-valores.

| | qué se hizo | cifra clave | qué significa |
|---|---|---|---|
| A | Placebo: señal desplazada en círculo, 2.000 veces por serie | EE. UU.: protege en el 78,5 % y ningún placebo llega (p95 39,9 %); mediana del dinero −11,41 % frente a p50 −22,88 % (percentil 93,65). World: percentil 93,80 en protección y 22,15 en dinero | Proteger no es solo estar fuera el mismo tiempo. En World, en dinero, no se distingue del azar. |
| B | Bootstrap estacionario, 1.000 historias por serie y bloque (1 y 5 años) | % de historias que pierden / ganan / protegen: EE. UU. 56–61 / 5–6 / 75–92; World 59–69 / 18–25 / 50–70 | En EE. UU. el resultado es típico; World es corta y su rango, ancho. |
| C | French: Japón, Europa y Asia-Pacífico sin Japón, USD, desde 1990 (302 ventanas cada uno) | Japón: 35,4 %, −28,27 %, protege 31,5 % (**Mito**). Europa: 65,9 %, +6,33 %, 72,8 % (**Cierto**). Asia-Pacífico: 64,6 %, +11,27 %, 90,7 % (**Cierto**). EE. UU. con los mismos inicios: 27,2 %, −17,23 %, 95,4 % | **No se repite fuera de EE. UU.** |
| D | Media de 20 a 400 × {5, 10, 20} años en EE. UU. y {5, 10} en World (195) | Ninguna gana dinero (182 pierden, 13 intermedias). Por mediana, la de 200 es la 11.ª de 39 en EE. UU. a 5 y 10 años, la 20.ª a 20, y la 8.ª y la 5.ª en World | El 200 no es un punto raro. |
| E | Media elegida con ventanas de EE. UU. que acaban antes de 1976 | Elige 160 (+3,46 %). Desde 1976: 9,0 %, −19,69 %; la de 200, 16,7 %, −19,94 % | Elegir con el pasado no ayudó. |
| F | Banda del 1, 2 y 3 % | EE. UU. con el 1 %: 36,6 %, −6,60 %, 2,7 operaciones al año; las tres pierden y protegen. World: −33,85 % a −37,24 %; las tres protegen (antes de corregir la divisa, con el 1 y el 3 % no protegía) | Menos operaciones, sin ganancia. |
| G | Sin las ventanas que tocan 1929–32 o 2008; por década | EE. UU. sin 1929–32: 30,2 %, −13,27 %, 78,2 %; sin 2008: 34,1 %, −9,92 %, 75,6 %. World sin 2008 (93): 0,0 %, −46,13 %, 40,9 %. Las décadas de inicio de 1970 y 1980 no protegen | En EE. UU. no depende de una crisis. **En World, sin 2008 ni gana ni protege.** |
| H | Antes y después de Faber (2007) | EE. UU.: acaban antes, 38,2 %, −6,82 %, 74,1 %; empiezan desde 2007, 0,0 %, −25,76 %, 88,1 %. World desde 2007: 11,7 %, −40,48 %, 50,8 % | Desde 2007 pierde en todas las ventanas de EE. UU., también con 2008 dentro. |

**Variantes probadas.** Pre-registradas: 28, con el caso principal. Exploratorias: 204 resultados de la regla (195 de D, 3 de C y 6 de F), una selección entre 39 medias (E), 4.000 placebos, 4.000 historias de bootstrap y 18 subconjuntos de ventanas (G, H). Con tantas, alguna sale en otra zona por azar.

### Contraste de la corrección de la divisa (definido el 27 dic 2026, después de ver los resultados con FRED y antes de calcularlo; no decide)
Caso principal de World (media de 200, revisión diaria, coste del 0,10 %, EONIA/€STR, 10 años, al menos 300 sesiones anteriores) con cuatro versiones de los datos. Código en `contraste_divisa.py`; resultado en `resultados/contraste_divisa.csv`.

1. **Antes:** World con el EUR/USD de antes de la corrección: Yahoo; FRED antes de dic-2003, en las fechas sin Yahoo y donde Yahoo se aleja más de un 2 % de FRED.
2. **FRED:** World con el EUR/USD corregido (el de las cifras de este informe).
3. **Yahoo desplazado:** Yahoo de la sesión siguiente desde el 1 nov 2010 (el último día, el último dato de Yahoo); Yahoo del mismo día desde dic-2003 hasta el 31 oct 2010; FRED antes, en las fechas sin Yahoo y donde el valor usado se aleja más de un 2 % del FRED del mismo día. La fecha se fijó antes de comprobar cuándo empieza el desfase; los datos lo sitúan a principios de agosto de 2010. Se mantiene la fecha fijada.
4. **EUNL.DE:** el ETF iShares Core MSCI World UCITS en Xetra, en EUR y sin conversión (acumulación: dividendos reinvertidos dentro del fondo, con su comisión). Cierre ajustado de Yahoo de la caché de inversion-lab (`data/raw/EUNL.DE.csv`, desde el 25 sep 2009), cortado el 9 dic 2026, con su calendario y EONIA/€STR. Sus primeros datos son poco líquidos (precio sin cambio en el 39 % de las sesiones de 2009 y el 9 % de las de 2010), y la señal de las primeras ventanas los usa.

- **Mismas fechas:** las cuatro, en las ventanas que empiezan de feb 2011 a dic 2016 (con EUNL.DE hay 344 sesiones antes del 1 feb 2011). Las tres de World también en sus 170 ventanas.
- **Qué se da:** % en que gana, mediana del exceso, % en que protege y mediana de la mejora.
- **Regla, fijada antes de calcular:** la protección en World **no es firme** si, en las mismas ventanas, el % en que protege varía más de 10 puntos entre las versiones, o si alguna versión queda en otra zona de protección (≥ 60 % y mediana > 0). En ese caso se dirá en el veredicto y aquí abajo.

**Resultado** (`resultados/contraste_divisa.csv`). Celdas: gana dinero en / mediana del exceso / protege en / mediana de la mejora.

| versión | 71 ventanas, feb 2011 – dic 2016 | 170 ventanas, nov 2002 – dic 2016 |
|---|---|---|
| antes | 0,0 % / −51,90 % / 36,6 % / −2,49 pp | 38,8 % / −33,53 % / 64,1 % / +7,30 pp |
| FRED (informe) | 0,0 % / −51,56 % / 39,4 % / −0,70 pp | 37,6 % / −36,44 % / 65,3 % / +4,31 pp |
| Yahoo desplazado | 0,0 % / −48,47 % / 95,8 % / +1,46 pp | 37,6 % / −36,18 % / 88,8 % / +5,23 pp |
| EUNL.DE | 0,0 % / −51,87 % / 100,0 % / +1,81 pp | — |

- **Dinero:** no depende de la versión. Ninguna gana en las 71 ventanas desde 2011, y en las 170 la mediana va de −33,5 % a −36,4 %.
- **Protección: no es firme.** En las mismas 71 ventanas, el % en que protege va del 36,6 % al 100 % (63 puntos) y dos versiones quedan en otra zona. Las medianas de la mejora están todas entre −2,5 y +1,8 pp: con diferencias de caída máxima tan pequeñas, el ruido diario del tipo de cambio decide el signo. Con Yahoo desplazado, World protegería también en el conjunto (88,8 % de las 170).
- **Diagnóstico posterior (exploratorio, no cambia la elección de FRED):** frente a EUNL.DE desde feb 2011, las rentabilidades semanales de World con FRED y con Yahoo desplazado se parecen casi igual (correlación 0,932 y 0,933) y más que las de antes (0,897). Los datos no dan motivo para preferir una de las dos; las dos corrigen el desfase.

### Lo que va en contra del veredicto
- **Otros mercados (C):** Europa y Asia-Pacífico desde 1990 caerían en "Cierto" y Japón en "Mito". El "pierde dinero" se apoya en EE. UU. y en un World con mucho EE. UU.
- **La protección de World depende de 2008 (G, H):** sin las 77 ventanas que lo tocan, protege en el 40,9 %.
- **La protección de World depende de la versión de los datos (contraste de la divisa):** en las 71 ventanas desde feb 2011 protege en el 39,4 % con FRED y en el 95,8 % y el 100 % con Yahoo desplazado y con EUNL.DE. Según la regla fijada antes de calcularlo, no es firme.
- **En un solo camino largo casi empata:** EE. UU. desde 1927, CAGR del 10,04 % frente al 10,18 %, con la mitad de caída. Medida así, como Faber, parece casi gratis.
- **Sin costes** (43,1 %, −6,09 %), **con `^GSPC`** (39,2 %, −6,84 %) o **con una banda del 1 %** (36,6 %, −6,60 %), EE. UU. pierde bastante menos.

## 7. Límites
- **Pocos periodos independientes:** unos 10 de 10 años en EE. UU. y 2,5 en World, y pocos desplomes largos.
- **En USD (EE. UU. y C) o en EUR con divisa (World)**, no en la moneda de cada inversor. World antes de 2017 es sintético. Además, World se pasa a euros con el cambio de mediodía de Nueva York y los ETF cierran a las 16:00: ese desfase de horas mete ruido diario, y la protección de World es sensible a él (contraste de la divisa).
- **Ejecución al cierre con coste fijo**, sin deslizamiento; un traspaso real tarda días (variante de 5 sesiones).
- **Impuestos solo en la variante ETF de World**, simplificados en contra de Media200. **El 200 se eligió a toro pasado**, aunque no es un punto raro (D).
- **Exploratorios definidos después de ver el resultado:** describen la robustez; no son una segunda prueba del veredicto.
