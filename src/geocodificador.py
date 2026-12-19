import json
import os
import re
import time

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# Caja aproximada de la ciudad de Santa Fe (lon_izq, lat_sup, lon_der, lat_inf)
VIEWBOX = "-60.80,-31.55,-60.60,-31.72"
CIUDAD = "Santa Fe, Argentina"
USER_AGENT = "mapa-departamentos-santafe/1.0"


# Abreviaturas que Nominatim no reconoce ("Pje Irala al 2800" no se encuentra; "Pasaje Irala 2800" sí)
ABREVIATURAS = [
    (r'\bpje\.?(?=\s)', 'Pasaje'), (r'\bgdor\.?(?=\s)', 'Gobernador'), (r'\bmons\.?(?=\s)', 'Monseñor'),
    (r'\bgral\.?(?=\s)', 'General'), (r'\bdr\.?(?=\s)', 'Doctor'), (r'\bpte\.?(?=\s)', 'Presidente'),
    (r'\bfdo\.?(?=\s)', 'Fernando'), (r'\bbv\.?(?=\s)|\bbvard\.?(?=\s)|\bblvd\.?(?=\s)', 'Bulevar'),
    (r'\bav\.?(?=\s)|\bavda\.?(?=\s)', 'Avenida'), (r'\bsto\.?(?=\s)', 'Santo'),
    (r'\b(\d+)\s*(?:ro|ero|°|º)(?=\s+de\b)', r'\1'),            # "1ro de Enero" -> "1 de Enero"
]


def expandir_abreviaturas(texto: str) -> str:
    for patron, reemplazo in ABREVIATURAS:
        texto = re.sub(patron, reemplazo, texto, flags=re.I)
    return texto


def limpiar_direccion(texto: str) -> str:
    """Deja 'Calle 1234' quitando piso/depto y texto sobrante."""
    texto = (texto or '').split(',')[0]
    texto = re.split(r'\b(piso|pis\.|dpto|depto|dto|torre|unidad|uf|interno|frente|\d+\s*[°º]\s*piso)\b',
                     texto, flags=re.I)[0]
    texto = re.sub(r'\s+-\s+.*$', '', texto)                      # "Avellaneda 4027 - Piso 1"
    texto = re.sub(r'\b(?:N\s*[°º]|Nro\.?|n°)\s*', ' ', texto, flags=re.I)  # "Mendoza Nº 3261"
    texto = re.sub(r'\bal\s+(\d)', r'\1', texto, flags=re.I)          # "Candioti al 2700" -> "Candioti 2700"
    m = re.match(r'^(.*?\D\d{3,5})\b', texto)                         # corta lo que sigue a la altura
    if m:                                                            # ("Vittori 4300 3RO"; respeta "25 de Mayo 1500")
        texto = m.group(1)
    return re.sub(r'\s+', ' ', texto).strip(' -.,')


class Geocodificador:
    """Resuelve direcciones/barrios a coordenadas con Nominatim y caché en disco.

    Nominatim exige máx. 1 req/s y un User-Agent identificable. Las consultas
    fallidas también se cachean (valor None) para no repetirlas cada hora.
    """

    def __init__(self, archivo_cache='data/geocache.json', pausa=1.1):
        self.archivo = archivo_cache
        self.pausa = pausa
        self._ultima = 0.0
        self.cache = self._cargar()
        self.sucio = False

    def _cargar(self) -> dict:
        if os.path.exists(self.archivo):
            try:
                with open(self.archivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {}

    def _consultar(self, consulta: str):
        if consulta in self.cache:
            return self.cache[consulta]

        espera = self.pausa - (time.time() - self._ultima)
        if espera > 0:
            time.sleep(espera)
        self._ultima = time.time()

        try:
            r = requests.get(
                NOMINATIM_URL,
                params={'q': consulta, 'format': 'json', 'limit': 1,
                        'viewbox': VIEWBOX, 'bounded': 1, 'countrycodes': 'ar'},
                headers={'User-Agent': USER_AGENT},
                timeout=15,
            )
            if r.status_code != 200:
                return None  # error transitorio: no se cachea
            datos = r.json()
        except (requests.RequestException, ValueError):
            return None

        resultado = [float(datos[0]['lat']), float(datos[0]['lon'])] if datos else None
        self.cache[consulta] = resultado
        self.sucio = True
        return resultado

    def ubicar(self, direccion=None, barrio=None):
        """Devuelve (lat, lng, precision) o None.

        precision: 'exacta' (calle y número), 'barrio' o 'ciudad'.
        """
        calle = expandir_abreviaturas(limpiar_direccion(direccion))
        if calle and re.search(r'\d', calle):
            res = self._consultar(f"{calle}, {CIUDAD}")
            if res:
                return res[0], res[1], 'exacta'

        if barrio:
            res = self._consultar(f"{barrio.strip()}, {CIUDAD}")
            if res:
                return res[0], res[1], 'barrio'

        return None

    def guardar(self):
        if not self.sucio:
            return
        os.makedirs(os.path.dirname(self.archivo) or '.', exist_ok=True)
        with open(self.archivo, 'w', encoding='utf-8') as f:
            json.dump(self.cache, f, indent=1, ensure_ascii=False, sort_keys=True)
        self.sucio = False
