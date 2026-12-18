"""Remax: el listado embebe el estado de Angular (<script id="ng-state">) con los avisos en JSON.

Desde algunas redes Remax responde 202/403 (anti-bot); históricamente funcionó desde
GitHub Actions. NO VERIFICADO tras quitar los filtros de precio y dormitorios: revisar
con `python -m herramientas.diagnostico remax` en la próxima corrida del workflow.
"""
import json

from bs4 import BeautifulSoup

from src.plataformas.comun import recorrer_paginas
from .base_scraper import BaseScraper

URL = ("https://www.remax.com.ar/listings/rent?page={pagina}&pageSize=24&sort=-createdAt&in:operationId=2"
       "&eq:entrepreneurship=false&in:typeId=1,2,3,4,5,6,7,8"
       "&locations=in:::458@%3Cb%3ESanta%3C%2Fb%3E%20%3Cb%3EFe%3C%2Fb%3E%20Capital::::"
       "&landingPath=&filterCount=2&viewMode=listViewMode")


def _coordenadas(prop):
    """Prueba los nombres de campo habituales; GeoJSON guarda [lng, lat]."""
    for lat_k, lng_k in (('latitude', 'longitude'), ('lat', 'lng'), ('geoLat', 'geoLong')):
        if prop.get(lat_k) is not None:
            return prop.get(lat_k), prop.get(lng_k)
    loc = prop.get('location') or {}
    if isinstance(loc, dict) and isinstance(loc.get('coordinates'), list) and len(loc['coordinates']) == 2:
        return loc['coordinates'][1], loc['coordinates'][0]
    return None, None


class RemaxScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print("Buscando en Remax...")
        return recorrer_paginas('Remax', lambda _, pag: ('GET', self.url_base.format(pagina=pag - 1), None),
                                self._parsear, max_paginas=20)

    def _parsear(self, html, _):
        script = BeautifulSoup(html, 'html.parser').find('script', id='ng-state')
        if not script or not script.string:
            print("Error en Remax: no se encontró el script ng-state")
            return []
        listados = []
        for valor in json.loads(script.string).values():
            try:
                datos = valor.get('b', {}).get('data', {}).get('data', [])
            except AttributeError:
                continue
            if isinstance(datos, list) and datos and ('price' in datos[0] or 'listingStatus' in datos[0]):
                listados = datos
                break

        avisos = []
        for prop in listados:
            moneda = (prop.get('currency') or {}).get('value', '$')
            lat, lng = _coordenadas(prop)
            tipo = (prop.get('type') or {}).get('value') if isinstance(prop.get('type'), dict) else prop.get('type')
            avisos.append({
                'id': f"REMAX_{prop.get('id', '')}",
                'titulo': prop.get('title') or 'Sin título',
                'descripcion': prop.get('displayAddress') or '',
                'direccion': prop.get('displayAddress') or None,
                'precio': f"{moneda} {prop.get('price', 0)}" if prop.get('price') else 'Consultar',
                'tipo': None if not tipo else ('casa' if 'casa' in str(tipo).lower() else
                                               'departamento' if 'depart' in str(tipo).lower() else None),
                'dormitorios': prop.get('bedrooms'),
                'ambientes': prop.get('totalRooms'),
                'lat': lat, 'lng': lng,
                'link': f"https://www.remax.com.ar/listings/{prop['slug']}" if prop.get('slug') else URL,
                'portal': 'Remax',
            })
        return avisos
