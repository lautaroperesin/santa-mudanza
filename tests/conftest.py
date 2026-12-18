import os
import sys

# Los tests se corren desde la raíz del repo (imports `src.`, `herramientas.`, `config`)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
