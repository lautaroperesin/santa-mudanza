import os
import sys

# Los tests se corren desde la raíz del repo (imports `src.`, `herramientas.`, `config`)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)


import time  # noqa: E402

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def sin_esperas(monkeypatch):
    """Los scrapers van despacio en producción (pausas, reintentos); los tests no esperan."""
    monkeypatch.setattr(time, 'sleep', lambda s: None)
