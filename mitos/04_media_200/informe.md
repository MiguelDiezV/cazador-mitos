# Mito 04: "Sal del mercado cuando pierda la media de 200 sesiones"

**Veredicto:** Pendiente.

## 1. La afirmación
"Sal del mercado cuando el índice pierda la media de 200 sesiones y vuelve cuando la recupere: evitas los grandes desplomes." Es la regla de tendencia más citada del análisis técnico.

- **En español:** [Estrategias de Inversión](https://www.estrategiasdeinversion.com/cursos/centro-del-conocimiento/analisis-tecnico/la-media-simple-de-200-es-imprescindible-en-un-n-464295) ("La media simple de 200 es imprescindible en un gráfico", Mónica Triana García, actualizado el 30 ago 2023). Cita un estudio del S&P 500 de 40 años que usaba la media "como guía para entrar o salir" y dice: "lo importante es que nos hubiéramos ahorrado el estar dentro en los momentos en que hay fuertes bajadas". Según ese estudio, la caída máxima fue del 46 % en la bolsa y del 14,85 % con la estrategia. No dice el periodo exacto ni si incluye costes.
- **Versión académica:** Faber, ["A Quantitative Approach to Tactical Asset Allocation"](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) (2006; leída la actualización de febrero de 2013). Compra cuando el precio de fin de mes supera la media de 10 meses y pasa a letras cuando queda por debajo. En el S&P 500 con dividendos de 1901 a 2012: 10,18 % anual compuesto frente al 9,32 % de comprar y mantener, la caída de 1929–32 baja del 83,66 % al 42,24 %, invertido un 70 % del tiempo y menos de una ida y vuelta al año. Sin impuestos, comisiones ni deslizamiento.

La frase promete dos cosas distintas: ganar dinero y caer menos. Aquí se miden las dos por separado.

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
