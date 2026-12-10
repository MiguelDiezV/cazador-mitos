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

## Estructura

```
mitos/NN_nombre/
├── analisis.py   # reproduce todo el mito desde cero
├── informe.md    # sigue plantilla/informe.md
├── figuras/
└── test_*.py     # tests del mito
```
