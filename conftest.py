"""Cada mito tiene su propio `analisis.py` (y a veces `robustez.py` y `figuras.py`) y sus tests
hacen `from analisis import ...`.

Python guarda en caché el primer módulo `analisis` que importa, así que con `python -m pytest`
desde la raíz los tests del segundo mito recibirían el `analisis` del primero. Antes de importar
cada archivo de tests se olvidan esos módulos si son de otra carpeta y se pone la del test la
primera en sys.path.
"""

import sys
from pathlib import Path

MODULOS_POR_MITO = ("analisis", "robustez", "figuras")


def pytest_collect_file(file_path: Path, parent):
    if not (file_path.name.startswith("test_") and file_path.suffix == ".py"):
        return None
    carpeta = str(file_path.parent)
    for nombre in MODULOS_POR_MITO:
        cacheado = sys.modules.get(nombre)
        if cacheado is not None and Path(cacheado.__file__).parent != file_path.parent:
            del sys.modules[nombre]
    if carpeta in sys.path:
        sys.path.remove(carpeta)
    sys.path.insert(0, carpeta)
    return None
