"""Portales en WordPress con temas inmobiliarios (RealHomes, Houzez) vía API REST.

La API /wp-json/wp/v2/properties devuelve datos estructurados (dormitorios,
precio, coordenadas), mucho más estables que los selectores CSS del listado.
"""
import html
import re
import time

from src.normalizador import precio_numerico
from src.plataformas.comun import get
from src.scrapers.base_scraper import BaseScraper

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

TEMAS = {
    'realhomes': {
        'tax_estado': 'estatus-propiedad', 'tax_tipo': 'tipos-propiedad', 'tax_ciudad': 'ciudades-propiedad',
        'precio': 'REAL_HOMES_property_price', 'dormitorios': 'REAL_HOMES_property_bedrooms',
        'direccion': 'REAL_HOMES_property_address',
    },
    'houzez': {
        'tax_estado': 'property_status', 'tax_tipo': 'property_type', 'tax_ciudad': 'property_city',
        'tax_barrio': 'property_area',
        'precio': 'fave_property_price', 'dormitorios': 'fave_property_bedrooms',
        'direccion': 'fave_property_map_address', 'lat': 'houzez_geolocation_lat', 'lng': 'houzez_geolocation_long',
    },
}


def _primero(v):
    """Houzez guarda los meta como listas de un elemento."""
    if isinstance(v, list):
        return v[0] if v else None
    return v


def tipo_desde_slug(slug: str):
    if re.search(r'depart|monoambiente|loft', slug):
        return 'departamento'
    if re.search(r'casa|duplex|chalet|ph\b', slug):
        return 'casa'
    return None  # cocheras, locales, terrenos, etc.: fuera del alcance


def _json(r):
    """JSON de la API; si el sitio devolvió otra cosa (bloqueo, desafío anti-bots), un error que lo muestre."""
    r.raise_for_status()
    try:
        return r.json()
    except ValueError:
        cuerpo = ' '.join(r.text[:600].split())[:150]
        raise ValueError(f"la API respondió {r.status_code} {r.headers.get('content-type', '')} sin JSON: {cuerpo}") from None


class WordPressApiScraper(BaseScraper):
    """
    url_base: raíz del sitio, p. ej. "https://benuzzi.com".
    prefijo/portal: prefijo de ID y nombre visible (mantener los históricos).
    id_desde: 'wp' (ID del post) o 'cod_slug' ("...-cod-7358/" -> 7358).
    direccion_desde: 'meta' o 'titulo' (cuando el campo de dirección es genérico).
    ciudades: slugs de la taxonomía de ciudad a incluir (None = todas).
    excluir_ciudades: slugs a descartar (sitios que mezclan barrios y otras localidades).
    ruta: rest_base del tipo de contenido (casi siempre 'properties'; ver /wp-json/wp/v2/types).
    pausa / esperas_429: segundos entre pedidos y esperas ante un 429, para sitios con límite estricto.
    id_desde: 'wp' (id del post), 'cod_slug' (número tras "cod" en el link) o 'prop_slug' ("propNNN" al final del link).
    """

    def __init__(self, url_base, prefijo, portal, tema='realhomes', id_desde='wp',
                 direccion_desde='meta', ciudades=None, excluir_ciudades=(), max_paginas=10, ruta='properties',
                 pausa=0, esperas_429=None):
        super().__init__(url_base.rstrip('/'))
        self.prefijo, self.portal, self.tema = prefijo, portal, TEMAS[tema]
        self.id_desde, self.direccion_desde = id_desde, direccion_desde
        self.ciudades, self.excluir_ciudades = ciudades, set(excluir_ciudades)
        self.max_paginas, self.ruta = max_paginas, ruta
        self.pausa, self.esperas_429, self._ultimo_pedido = pausa, esperas_429, None

    def _get(self, ruta, **params):
        if self.pausa and self._ultimo_pedido is not None:  # sitios con límite de pedidos: ir despacio
            time.sleep(max(0, self.pausa - (time.monotonic() - self._ultimo_pedido)))
        try:
            return get(f"{self.url_base}/wp-json/wp/v2/{ruta}", params=params, headers=HEADERS,
                       esperas_429=self.esperas_429)
        finally:
            self._ultimo_pedido = time.monotonic()

    def _terminos(self, taxonomia):
        r = self._get(taxonomia, per_page=100)
        return {t['id']: t['slug'] for t in _json(r)}

    def scrapear(self):
        print(f"Buscando en {self.portal} (API WordPress {self.url_base})...")
        try:
            return self._scrapear()
        except Exception as e:
            print(f"Error scrapeando {self.portal}: {e}")
            return []

    def _scrapear(self):
        t = self.tema
        estados = self._terminos(t['tax_estado'])
        tipos = self._terminos(t['tax_tipo'])
        ciudades = self._terminos(t['tax_ciudad'])
        barrios = self._terminos(t['tax_barrio']) if t.get('tax_barrio') else {}

        id_alquiler = [i for i, s in estados.items() if 'alquiler' in s]
        ids_tipo = [i for i, s in tipos.items() if tipo_desde_slug(s)]
        if not id_alquiler:
            print(f"Error en {self.portal}: no hay estado 'alquiler' en la API")
            return []

        params = {t['tax_estado']: ','.join(map(str, id_alquiler)),
                  t['tax_tipo']: ','.join(map(str, ids_tipo)), 'per_page': 100}
        if self.ciudades:
            params[t['tax_ciudad']] = ','.join(str(i) for i, s in ciudades.items() if s in self.ciudades)

        resultados = []
        for pagina in range(1, self.max_paginas + 1):
            r = self._get(self.ruta, page=pagina, **params)
            if r.status_code == 400:  # página fuera de rango
                break
            items = _json(r)
            for item in items:
                try:
                    prop = self._convertir(item, tipos, ciudades, barrios)
                except (ValueError, TypeError, KeyError) as e:  # un aviso mal cargado no frena al resto
                    print(f"Aviso {item.get('id')} de {self.portal} con datos inválidos: {e}")
                    continue
                if prop:
                    resultados.append(prop)
            if pagina >= int(r.headers.get('X-WP-TotalPages', 1) or 1) or not items:
                break
        return resultados

    def _convertir(self, item, tipos, ciudades, barrios):
        t, meta = self.tema, item.get('property_meta', {})
        slugs_ciudad = {ciudades.get(i) for i in item.get(t['tax_ciudad'], [])}
        if slugs_ciudad & self.excluir_ciudades:
            return None

        titulo = html.unescape(item['title']['rendered']).strip()
        link = item['link']

        if self.id_desde == 'prop_slug':
            m = re.search(r'(prop\d+)/?$', link)
            id_prop = m.group(1) if m else str(item['id'])
        elif self.id_desde == 'cod_slug':
            m = re.search(r'cod-?(\d+)/?$', link) or re.search(r'cod-?(\d+)', link)
            id_prop = m.group(1) if m else str(item['id'])
        else:
            id_prop = str(item['id'])

        tipo = next((tipo_desde_slug(tipos[i]) for i in item.get(t['tax_tipo'], [])
                     if i in tipos and tipo_desde_slug(tipos[i])), None)

        precio_val = _primero(meta.get(t['precio']))
        monto = precio_numerico(str(precio_val or ''))   # a veces viene "600000 + gastos"
        precio = f"$ {monto:,}".replace(',', '.') if monto else 'Consultar'

        dormitorios = _primero(meta.get(t['dormitorios']))
        try:
            dormitorios = int(float(dormitorios)) if dormitorios not in (None, '') else None
        except ValueError:
            dormitorios = None

        if 'lat' in t:
            lat, lng = _primero(meta.get(t['lat'])), _primero(meta.get(t['lng']))
        else:
            loc = meta.get('REAL_HOMES_property_location') or {}
            lat, lng = (loc.get('latitude'), loc.get('longitude')) if isinstance(loc, dict) else (None, None)

        direccion = titulo if self.direccion_desde == 'titulo' else _primero(meta.get(t['direccion'])) or titulo
        direccion = re.sub(r'\s*[–-]\s*cod\.?:?\s*\d+.*$', '', direccion, flags=re.I)

        barrio = next((barrios[i] for i in item.get(t.get('tax_barrio', ''), []) if i in barrios), None)
        if not barrio and self.excluir_ciudades:  # en estos sitios la "ciudad" es en realidad el barrio
            barrio = next((s for s in slugs_ciudad if s), None)

        return {
            'id': f"{self.prefijo}_{id_prop}",
            'titulo': titulo,
            'precio': precio,
            'descripcion': direccion,
            'direccion': direccion,
            'barrio': barrio.replace('-', ' ') if barrio else None,
            'tipo': tipo,
            'dormitorios': dormitorios,
            'lat': lat, 'lng': lng,
            'link': link,
            'portal': self.portal,
        }
