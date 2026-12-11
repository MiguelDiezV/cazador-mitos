"""Cada mito tiene su propio `analisis.py` y sus tests hacen `from analisis import ...`.

Python guarda en caché el primer módulo `analisis` que importa, así que con `python -m pytest`
desde la raíz los tests del segundo mito recibirían el `analisis` del primero. Antes de importar
cada archivo de tests se olvida el `analisis` de otra carpeta y se pone la del test la primera
en sys.path.
"""

import sys
from pathlib import Path


def pytest_collect_file(file_path: Path, parent):
    if not (file_path.name.startswith("test_") and file_path.suffix == ".py"):
        return None
    carpeta = str(file_path.parent)
    cacheado = sys.modules.get("analisis")
    if cacheado is not None and Path(cacheado.__file__).parent != file_path.parent:
        del sys.modules["analisis"]
    if carpeta in sys.path:
        sys.path.remove(carpeta)
    sys.path.insert(0, carpeta)
    return None
