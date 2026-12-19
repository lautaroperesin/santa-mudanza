"""Utilidades compartidas por los scrapers de plataformas."""
import re
import time

import requests

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
           'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
           'Accept-Language': 'es-AR,es;q=0.9'}

# Coordenadas de Santa Fe embebidas en HTML/JS: "-31.6449, -60.7134", lat: -31.6, etc.
_COORDS = re.compile(r'(-31\.\d{3,})["\'\s,;:\]\)a-zA-Z_=]{1,40}?(-60\.\d{3,})')
_PRECIO = re.compile(r'(U\$S|USD|US\$|\$)\s*([\d.]{3,})')


# (conexión, lectura): un servidor que no acepta la conexión no debe colgar 20 s por intento
TIMEOUT = (8, 25)
REINTENTOS = 2
REINTENTAR_STATUS = {429, 502, 503, 504}


def pedir(metodo, url, esperas_429=None, **kwargs):
    """requests.request con reintentos ante límites de pedidos (429), caídas momentáneas (5xx)
    y conexiones que no responden. Respeta Retry-After (hasta 20 s).

    esperas_429: segundos a esperar antes de cada reintento tras un 429, para los sitios con un
    límite de pedidos estricto (p. ej. (40, 70)); por defecto, los reintentos cortos de siempre."""
    kwargs.setdefault('timeout', TIMEOUT)
    kwargs.setdefault('headers', HEADERS)
    reintentos = max(REINTENTOS, len(esperas_429 or ()))
    for intento in range(reintentos + 1):
        try:
            r = requests.request(metodo, url, **kwargs)
        except (requests.ConnectionError, requests.Timeout):
            if intento >= REINTENTOS:
                raise
            time.sleep(3 * 2 ** intento)
            continue
        if r.status_code not in REINTENTAR_STATUS or intento == reintentos:
            return r
        if r.status_code == 429 and esperas_429:
            time.sleep(esperas_429[intento])
            continue
        if intento >= REINTENTOS:
            return r
        espera = r.headers.get('Retry-After', '')
        time.sleep(min(int(espera), 20) if espera.isdigit() else 3 * 2 ** intento)
    return r


def get(url, **kwargs):
    return pedir('GET', url, **kwargs)


def coordenadas_en_html(texto: str):
    m = _COORDS.search(texto or '')
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)


def precio_en_texto(texto: str):
    m = _PRECIO.search(texto or '')
    if not m:
        return 'Consultar'
    simbolo = 'USD' if m.group(1) != '$' else '$'
    return f"{simbolo} {m.group(2).strip('.')}"


def entero(patron: str, texto: str):
    m = re.search(patron, texto or '', flags=re.I)
    if not m:
        return None
    grupo = next((g for g in m.groups() if g is not None), None)
    return int(grupo) if grupo is not None else None


def objetos_json_next(html: str, claves_requeridas=('id',)):
    """Objetos JSON del payload RSC de Next.js (self.__next_f.push) que tengan ciertas claves."""
    import json
    trozos = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html or '')
    datos = ''.join(json.loads(t) for t in trozos)
    decoder = json.JSONDecoder()
    objetos, vistos = [], set()
    for m in re.finditer(r'\{"' + re.escape(claves_requeridas[0]) + r'"', datos):
        try:
            obj, _ = decoder.raw_decode(datos, m.start())
        except ValueError:
            continue
        if all(k in obj for k in claves_requeridas) and obj[claves_requeridas[0]] not in vistos:
            vistos.add(obj[claves_requeridas[0]])
            objetos.append(obj)
    return objetos


def json_ld_geo(html: str):
    """Coordenadas de un bloque JSON-LD con "geo": {"latitude", "longitude"}."""
    m = re.search(r'"latitude"\s*:\s*(-?\d+\.\d+)\s*,\s*"longitude"\s*:\s*(-?\d+\.\d+)', html or '')
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)


def recorrer_paginas(portal, peticion, parsear, tipos=(None,), max_paginas=15):
    """Pagina hasta que una página no traiga avisos nuevos.

    peticion(tipo, pagina) -> (metodo, url, data) | None (None = no hay paginación: solo la 1)
    parsear(html, tipo) -> [avisos]
    Errores de red o HTTP en la primera página se informan; en las siguientes cortan en silencio.
    """
    resultados, vistos = [], set()
    for tipo in tipos:
        for pagina in range(1, max_paginas + 1):
            pet = peticion(tipo, pagina)
            if pet is None:
                break
            metodo, url, data = pet
            try:
                r = pedir(metodo, url, data=data) if metodo == 'POST' else get(url)
            except requests.RequestException as e:
                print(f"Error scrapeando {portal}: {e}")
                break
            if r.status_code != 200:
                if pagina == 1:
                    print(f"Error {r.status_code} al conectar con {portal} ({url[:120]})")
                break
            nuevos = [p for p in parsear(r.text, tipo) if p['id'] not in vistos]
            if not nuevos:
                break
            for p in nuevos:
                vistos.add(p['id'])
                resultados.append(p)
    return resultados
