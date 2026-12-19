"""Convierte lo que devuelve cada scraper en campos filtrables homogéneos.

normalizar(prop) devuelve una copia con, además de los campos originales:
  precio_num (int|None), moneda ('ARS'|'USD'), tipo ('departamento'|'casa'|None),
  dormitorios (int|None, 0 = monoambiente), barrio (nombre canónico|None),
  lat/lng (solo si caen dentro de Santa Fe capital).
Los valores que el scraper ya trae tienen prioridad sobre lo inferido del texto.
"""
import json
import math
import os
import re
import unicodedata

# Caja de Santa Fe capital (misma que usa el geocodificador)
LAT_MIN, LAT_MAX = -31.72, -31.55
LNG_MIN, LNG_MAX = -60.80, -60.60

# Distancia máxima a un centroide para asignar barrio por coordenadas
MAX_KM_BARRIO = 2.0

# Nombres coloquiales que no coinciden con OSM -> nombre en data/barrios.json
ALIAS_EXTRA = {
    'candioti sur': 'Candioti Sud',
    'pedro candioti sur': 'Candioti Sud',
    'pedro candioti sud': 'Candioti Sud',
    'microcentro': 'Centro',
    'macrocentro': 'Centro',
    'centro norte': 'Centro',
    '7 jefes': 'Siete Jefes',
    'villa setubal': 'Villa Setúbal',
    'guadalupe': 'Guadalupe Oeste',
}

# Barrios de OSM que la gente no distingue: se muestran con el nombre de uso común
FUSIONES = {'Pedro Candioti Sud': 'Candioti Sud'}

_barrios = None


def sin_tildes(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if unicodedata.category(c) != 'Mn')


def _texto(*partes) -> str:
    return sin_tildes(' '.join(str(p) for p in partes if p)).lower()


# ---------------------------------------------------------------- precio

# Miles con punto, coma o espacio ("700.000", "600,000"); los decimales se ignoran.
_NUM = re.compile(r'\d{1,3}(?:[.,\s]\d{3})+(?!\d)|\d+')


def precio_numerico(precio):
    """Primer monto del texto: '$ 700.000 + $ 90.000 expensas' -> 700000."""
    if isinstance(precio, (int, float)):
        return int(precio) if precio > 0 else None
    m = _NUM.search(str(precio or ''))
    if not m:
        return None
    valor = int(re.sub(r'[.,\s]', '', m.group(0)))
    return valor if valor >= 100 else None  # "2 dormitorios" u otros números sueltos no son precio


def moneda(precio) -> str:
    return 'USD' if re.search(r'usd|u\$s|us\$|dolar', _texto(precio)) else 'ARS'


# ---------------------------------------------------------------- tipo y dormitorios

_PALABRAS_NUM = {'un': 1, 'uno': 1, 'una': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5}
_N = r'(\d+|un|uno|una|dos|tres|cuatro|cinco)'


def _a_int(s):
    return int(s) if s.isdigit() else _PALABRAS_NUM.get(s)


def inferir_dormitorios(texto: str):
    if re.search(r'mono\s?ambiente', texto):
        return 0
    m = re.search(_N + r'\s*(?:dormitorios?|dorm\b|dorms?\.?|habitaciones|hab\.)', texto)
    if m:
        n = _a_int(m.group(1))
        if n is not None and n <= 10:
            return n
    m = re.search(_N + r'\s*amb(?:ientes?|\.|\b)', texto)
    if m:
        n = _a_int(m.group(1))
        if n is not None and 1 <= n <= 10:
            return n - 1
    return None


def tipo_del_titulo(titulo):
    """El tipo cuando el título arranca nombrándolo ("Casa 2 Dorm", "Dpto 1 Dorm"): le gana al dato
    del portal, que a veces viene mal cargado (Penalva marca casas como departamento)."""
    t = _texto(titulo).strip()
    if re.match(r'(casa|chalet)\b', t):
        return 'casa'
    if re.match(r'(departamento|depto|dpto|monoambiente)\b', t):
        return 'departamento'
    return None


def inferir_tipo(texto: str):
    if re.search(r'\b(casa|duplex|chalet|ph)\b', texto):
        return 'casa'
    if re.search(r'\b(departamento|depto|dpto|monoambiente|mono ambiente|loft)s?\b', texto):
        return 'departamento'
    return None


# ---------------------------------------------------------------- barrios

def cargar_barrios(archivo=None):
    global _barrios
    if _barrios is None:
        archivo = archivo or os.path.join(os.path.dirname(__file__), '..', 'data', 'barrios.json')
        try:
            with open(archivo, encoding='utf-8') as f:
                _barrios = json.load(f)
        except (IOError, ValueError):
            _barrios = []
    return _barrios


def _indice_alias():
    indice = {}
    for b in cargar_barrios():
        for a in b['alias']:
            indice[a] = b['nombre']
    indice.update(ALIAS_EXTRA)
    return indice


def barrio_canonico(nombre: str):
    """'Candioti Sur' -> 'Candioti Sud'; nombres desconocidos -> None."""
    clave = re.sub(r'^(barrio|b°|bº)\s+', '', _texto(nombre).strip())
    return _indice_alias().get(clave)


def barrio_en_texto(texto: str):
    """Solo menciones explícitas ('barrio Candioti', 'B° Sur'): muchos barrios se
    llaman como calles (San Martín, Alberdi) y buscarlos sueltos daría falsos positivos."""
    indice = _indice_alias()
    for m in re.finditer(r'(?:barrio|b°|bº|b\.)\s+([a-z0-9 ]{3,40})', texto):
        palabras = m.group(1).split()
        for n in range(min(len(palabras), 5), 0, -1):  # la coincidencia más larga primero
            candidato = ' '.join(palabras[:n])
            if candidato in indice:
                return indice[candidato]
    return None


def _km(lat1, lng1, lat2, lng2):
    dx = (lng2 - lng1) * 111.32 * math.cos(math.radians((lat1 + lat2) / 2))
    dy = (lat2 - lat1) * 110.57
    return math.hypot(dx, dy)


def barrio_por_coordenadas(lat, lng):
    mejor, dist = None, MAX_KM_BARRIO
    for b in cargar_barrios():
        d = _km(lat, lng, b['lat'], b['lng'])
        if d < dist:
            mejor, dist = b['nombre'], d
    return FUSIONES.get(mejor, mejor)


def centroide_barrio(nombre):
    for b in cargar_barrios():
        if b['nombre'] == nombre:
            return b['lat'], b['lng']
    return None


# ---------------------------------------------------------------- coordenadas

def coordenadas_validas(lat, lng) -> bool:
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return False
    return LAT_MIN <= lat <= LAT_MAX and LNG_MIN <= lng <= LNG_MAX


# ---------------------------------------------------------------- todo junto

def normalizar(prop: dict) -> dict:
    p = dict(prop)
    texto = _texto(p.get('titulo'), p.get('descripcion'), p.get('direccion'), p.get('link'))

    if p.get('precio_num') is None:
        p['precio_num'] = precio_numerico(p.get('precio'))
    p.setdefault('moneda', moneda(p.get('precio')))

    p['tipo'] = tipo_del_titulo(p.get('titulo')) or p.get('tipo') or inferir_tipo(texto)

    if p.get('dormitorios') is None and p.get('ambientes') is not None:
        try:
            p['dormitorios'] = max(int(p['ambientes']) - 1, 0)
        except (TypeError, ValueError):
            pass
    if p.get('dormitorios') is None:
        p['dormitorios'] = inferir_dormitorios(texto)
    elif p.get('dormitorios') is not None:
        try:
            p['dormitorios'] = int(p['dormitorios'])
        except (TypeError, ValueError):
            p['dormitorios'] = inferir_dormitorios(texto)

    if p.get('lat') is not None or p.get('lng') is not None:
        if coordenadas_validas(p.get('lat'), p.get('lng')):
            p['lat'], p['lng'] = float(p['lat']), float(p['lng'])
        else:
            p['lat'] = p['lng'] = None  # p. ej. coordenadas demo de un tema de WordPress

    barrio = barrio_canonico(p['barrio']) if p.get('barrio') else None
    if not barrio:
        barrio = barrio_en_texto(texto)
    if not barrio and p.get('lat') is not None:
        barrio = barrio_por_coordenadas(p['lat'], p['lng'])
    p['barrio'] = barrio
    return p
