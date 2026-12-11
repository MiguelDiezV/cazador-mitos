# Cazador de mitos financieros

Backtests reproducibles de afirmaciones populares de inversión. Cada mito termina en un veredicto: **Mito**, **Cierto** o **Depende** (y "Depende" dice de qué).

Reutiliza el motor de [inversion-lab](https://github.com/MiguelDiezV/inversion-lab) (datos, simulador de aportaciones, XIRR, walk-forward).

## Mitos

| # | Mito | Veredicto | Cifra clave |
|---|---|---|---|
| 01 | ["Mejor meter todo de golpe que aportar cada mes"](mitos/01_aportacion_unica/informe.md) | **Cierto** | LS gana en el 74 % de las ventanas de MSCI World y en el 72 % de las de Shiller (mediana +5,2 %) |

## Instalación

```bash
git clone https://github.com/MiguelDiezV/inversion-lab ../inversion-lab
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1   ·   Linux/macOS: source .venv/bin/activate
pip install -e "../inversion-lab[dev]"
python -m pytest
```

## Reproducir

Un paso manual: los precios de World y EM salen de `inversion-lab/data/processed/precios_eur.csv`, que no está en git (los precios de Yahoo no se redistribuyen). Se genera una vez desde la carpeta de inversion-lab:

```bash
cd ../inversion-lab
python scripts/fase1_datos.py
cd ../cazador-mitos
python mitos/01_aportacion_unica/analisis.py
```

Shiller (`ie_data.xls`) y EONIA/€STR (BCE) se descargan solos la primera vez y quedan en caché en `inversion-lab/data/raw/`.
El script regenera `resultados/*.csv` y `figuras/*.png` del mito.

Comprobado el 11 dic 2026: con un clon limpio de este repo, un venv nuevo y la caché de datos de inversion-lab (Yahoo descargado el 9 dic 2026), los tests pasan y `principal.csv`, `sensibilidad.csv` y las figuras salen idénticos byte a byte.
Con una descarga nueva de Yahoo las cifras pueden cambiar en decimales: Yahoo recalcula el cierre ajustado histórico al pagarse dividendos, y los datos llegan hasta la fecha de descarga.

## Estructura

```
mitos/NN_nombre/
├── analisis.py   # reproduce todo el mito desde cero
├── informe.md    # sigue plantilla/informe.md
├── figuras/
└── test_*.py     # tests del mito
```
