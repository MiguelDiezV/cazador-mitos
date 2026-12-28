# Cazador de mitos financieros

🇬🇧 [English version](README.md)

Backtests reproducibles de afirmaciones populares de inversión. Cada mito termina en un veredicto: **Mito**, **Cierto** o **Depende** (y "Depende" dice de qué).

Reutiliza el motor de [inversion-lab](https://github.com/MiguelDiezV/inversion-lab) (datos, simulador de aportaciones, XIRR, walk-forward).

## Mitos

| # | Mito | Veredicto | Cifra clave |
|---|---|---|---|
| 01 | ["Mejor meter todo de golpe que aportar cada mes"](mitos/01_aportacion_unica/informe.md) | **Cierto** | LS gana en el 73 % de las ventanas de MSCI World y en el 72 % de las de Shiller (mediana +5,1 % y +4,6 %) |
| 02 | ["Si te pierdes los 10 mejores días, pierdes la mitad de la rentabilidad"](mitos/02_mejores_dias/informe.md) | **Depende** | Sin los 10 mejores días, la rentabilidad anual del S&P 500 a 20 años cae un 43,8 % (mediana; "Cierto" pedía un 45 %). Sin los 10 mejores ni los 10 peores, apenas cambia |
| 03 | ["Compra en las caídas"](mitos/03_comprar_caidas/informe.md) | **Mito** | Esperar a una caída del 10 % gana a aportar cada mes en el 26,7 % de las ventanas de 10 años en EE. UU. y en el 16,3 % en MSCI World (mediana −1,7 % y −2,5 % de dinero final). En Japón desde 1990, en cambio, gana (exploratorio) |
| 04 | ["Sal del mercado bajo la media de 200 sesiones"](mitos/04_media_200/informe.md) | **Depende** | Protege, pero cuesta dinero. En ventanas de 10 años, la caída máxima típica baja del 34 % al 20 % en EE. UU., pero Media200 acaba con más dinero que quedarse solo en el 33 % de ellas (World: 38 %), con una mediana de −11 % (World: −36 %). En World la protección no es firme |

## Instalación

```bash
git clone https://github.com/MiguelDiezV/inversion-lab ../inversion-lab
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   ·   Linux/macOS: source .venv/bin/activate
pip install -e "../inversion-lab[dev]"
python -m pytest
```

## Reproducir

### Mito 01

Un paso manual: los precios de World y EM salen de `inversion-lab/data/processed/precios_eur.csv`, que no está en git (los precios de Yahoo no se redistribuyen). Se genera una vez desde la carpeta de inversion-lab:

```bash
cd ../inversion-lab
python scripts/fase1_datos.py
cd ../cazador-mitos
python mitos/01_aportacion_unica/analisis.py
```

Shiller (`ie_data.xls`) y EONIA/€STR (BCE) se descargan solos la primera vez y quedan en caché en `inversion-lab/data/raw/`.
El script regenera `resultados/*.csv` y `figuras/*.png` del mito.

Desde el 27 dic 2026, `fase1_datos.py` pasa los precios a euros con el EUR/USD de la Reserva Federal (FRED, `DEXUSEU`) y no con el de Yahoo, que desde agosto de 2010 llega con un día de retraso (detalle en `inversion-lab/data/README.md`). Necesita inversion-lab al día (`git pull` en `main`).

Comprobado el 27 dic 2026: con un clon limpio de los dos repos, un venv nuevo y la caché de datos de inversion-lab (Yahoo descargado el 9 dic 2026), los tests pasan y los CSV y las figuras salen idénticos byte a byte (≈ 30 s).
Con una descarga nueva de Yahoo las cifras pueden cambiar en decimales: Yahoo recalcula el cierre ajustado histórico al pagarse dividendos, y los datos llegan hasta la fecha de descarga.

### Mito 02

Sin pasos manuales: los precios diarios (Yahoo) y Shiller se descargan solos la primera vez y quedan en la misma caché.

```bash
python mitos/02_mejores_dias/analisis.py        # resultados/, figuras/ y cifras del informe
python mitos/02_mejores_dias/revisar_datos.py   # revisión de datos y comparación con J.P. Morgan
```

Los datos se cortan en el 10 dic 2026 (`FECHA_FIN`), así que las ventanas son las mismas se ejecute cuando se ejecute.

Comprobado el 27 dic 2026: con un clon limpio de este repo y la caché de datos de inversion-lab, los CSV y las figuras salen idénticos. Con una descarga nueva de Yahoo, la mediana principal sigue en el 43,8 %.

### Mito 03

Necesita inversion-lab al día (`git pull` en `main`): French por región, utilidades comunes y EUR/USD de FRED.
El mismo paso manual que el Mito 01 para MSCI World (`python scripts/fase1_datos.py` en inversion-lab). Lo demás se descarga solo la primera vez y queda en `inversion-lab/data/raw/`: los ficheros de Kenneth French (EE. UU., Japón, Europa y Asia-Pacífico sin Japón, diario y mensual), EONIA/€STR del BCE y `^GSPC` de Yahoo (solo para el análisis G).

```bash
python mitos/03_comprar_caidas/revisar_datos.py   # revisión de datos (segundos)
python mitos/03_comprar_caidas/analisis.py        # caso principal, sensibilidad y diagnósticos (≈ 25 s)
python mitos/03_comprar_caidas/robustez.py        # exploratorios A–I (≈ 40 s; --rapido para una prueba sin escribir)
python mitos/03_comprar_caidas/figuras.py         # figuras/ (≈ 15 s)
```

`analisis.py` se para con un error si el caso principal no coincide con el ya publicado en `resultados/`. Los datos se cortan en el 30 oct 2026 (French) y el 9 dic 2026 (World), y el placebo y el bootstrap usan una semilla fija.

### Mito 04

Necesita inversion-lab al día (`git pull` en `main`): utilidades comunes de los mitos, bootstrap y EUR/USD de FRED. El mismo paso manual que el Mito 01 para MSCI World. Lo demás está en la caché de `inversion-lab/data/raw/` o se descarga solo: French (EE. UU. y las tres regiones del análisis C), EONIA/€STR y `^GSPC` de Yahoo (solo para una variante de la sensibilidad).

```bash
python mitos/04_media_200/analisis.py    # caso principal, 28 variantes y lo que se informa (≈ 20 s)
python mitos/04_media_200/robustez.py    # exploratorios A–H (≈ 20 min: 4.000 placebos y 4.000 historias de bootstrap)
python mitos/04_media_200/figuras.py     # figuras/ (≈ 5 s)
python mitos/04_media_200/contraste_divisa.py   # contraste de la corrección de la divisa (≈ 25 s)
python mitos/04_media_200/posteriores.py        # cálculos posteriores: frente a la mezcla en dinero e impuestos (≈ 10 s)
```

`analisis.py` se para con un error si el caso principal no coincide con el ya publicado en `resultados/`. Los datos se cortan en las mismas fechas que el Mito 03, y el placebo y el bootstrap usan una semilla fija.

Comprobado el 27 dic 2026: con un clon limpio de los dos repos, un venv nuevo y la caché de datos de inversion-lab, los tests pasan y los CSV y las figuras de los Mitos 01, 03 y 04 salen idénticos byte a byte.

## Cómo se ha hecho

Lo he hecho con Claude y Claude Code, que han escrito la mayor parte del código y los borradores de los informes. Yo elegí las afirmaciones y aprobé las reglas y los umbrales antes de calcular ningún resultado.

## Estructura

```
mitos/NN_nombre/
├── analisis.py   # reproduce todo el mito desde cero
├── informe.md    # sigue plantilla/informe.md
├── figuras/
└── test_*.py     # tests del mito
```
