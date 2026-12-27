"""Cada mito tiene su propio `analisis.py` (y a veces `robustez.py` y `figuras.py`) y sus tests
hacen `from analisis import ...`, también dentro de los tests.

Python guarda en caché el primer módulo `analisis` que importa, así que con `python -m pytest`
desde la raíz los tests del segundo mito recibirían el `analisis` del primero. Antes de importar
cada archivo de tests, y otra vez antes de ejecutar cada test, se olvidan esos módulos si son de
otra carpeta y se pone la del test la primera en sys.path.
"""

import sys
from pathlib import Path

MODULOS_POR_MITO = ("analisis", "robustez", "figuras")


def _preparar(carpeta: Path) -> None:
    for nombre in MODULOS_POR_MITO:
        cacheado = sys.modules.get(nombre)
        if cacheado is not None and Path(cacheado.__file__).parent != carpeta:
            del sys.modules[nombre]
    c = str(carpeta)
    if c in sys.path:
        sys.path.remove(c)
    sys.path.insert(0, c)


def pytest_collect_file(file_path: Path, parent):
    if file_path.name.startswith("test_") and file_path.suffix == ".py":
        _preparar(file_path.parent)
    return None


def pytest_runtest_setup(item):
    _preparar(Path(item.path).parent)
