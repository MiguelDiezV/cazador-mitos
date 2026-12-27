# Mito 03: "Compra en las caídas"

**Veredicto:** Pendiente.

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
