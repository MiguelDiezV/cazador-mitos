# Mito 01: "Mejor meter todo de golpe que aportar cada mes"

**Veredicto:** Mito / Cierto / Depende — <una frase con la cifra clave>

## 1. La afirmación
"Si tienes el dinero, mejor meterlo todo de golpe que repartirlo en aportaciones mensuales."
Circula en foros y blogs de inversión indexada ([Rankia, "Bolsa desde cero"](https://www.rankia.com/blog/bolsa-desde-cero/7249684-invertir-todo-golpe-aportaciones-mensuales); [fondosindexados.net](https://www.fondosindexados.net/invertir-de-golpe-o-poco-a-poco/)) frente a la idea contraria, habitual entre quien empieza: entrar poco a poco reduce el riesgo de comprar justo antes de una caída.
Antecedente: Vanguard (2012), *Dollar-cost averaging just means taking risk later*, que estudió la misma pregunta en EE. UU., Reino Unido y Australia.

## 2. Hipótesis medible
*Pre-registrado el 9 dic 2026, antes de ver ningún resultado.*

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
Fuente, periodo, divisa, dividendos reinvertidos, términos nominales o reales.

## 4. Método
Estrategia frente a referencia, ventanas móviles, sin mirar al futuro, costes e impuestos.

## 5. Resultado
1–2 gráficos y la tabla mínima.

## 6. Sensibilidad
Qué pasa al cambiar periodo, parámetros y mercado. Cuántas variantes se han probado.

## 7. Límites
Lo que este análisis no dice.
