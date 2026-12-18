"""Santa Fe Propiedades (sitio nuevo): /propiedades?operacion=alquiler&tipo=...&pagina=N.
La ficha trae coordenadas en JSON-LD."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, get, json_ld_geo, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.santafe-propiedades.com.ar"
TIPOS = {'departamento': 'departamento', 'casa': 'casa'}


class SantaFePropiedadesScraper(BaseScraper):
    prefijo = 'SFPROP'  # histórico: no cambiar

    def __init__(self, url_base=URL):
        super().__init__(url_base.rstrip('/'))

    def scrapear(self):
        print(f"Buscando en Santa Fe Propiedades ({self.url_base})...")
        return recorrer_paginas(
            'Santa Fe Propiedades',
            lambda tipo, pag: ('GET', f"{self.url_base}/propiedades?operacion=alquiler&tipo={tipo}&pagina={pag}", None),
            self._parsear, tipos=list(TIPOS))

    def _parsear(self, html, tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('article.tarjeta'):
            a = card.find('a', href=re.compile(r'^/propiedad/'))
            if not a:
                continue
            slug = a['href'].strip('/').split('/')[-1]
            titulo_tag = card.select_one('.tarjeta__titulo')
            ubic_tag = card.select_one('.tarjeta__ubicacion')
            precio_tag = card.select_one('.tarjeta__precio')
            titulo = titulo_tag.get_text(strip=True) if titulo_tag else slug.replace('-', ' ')
            ubicacion = ubic_tag.get_text(' ', strip=True) if ubic_tag else ''   # "Centro · Gelabert, obispo 3400"
            barrio, _, direccion = ubicacion.partition('·')
            texto = ' '.join(card.stripped_strings)
            avisos.append({
                'id': f"SFPROP_{slug}",
                'titulo': titulo,
                'precio': precio_tag.get_text(strip=True) if precio_tag else 'Consultar',
                'descripcion': ubicacion,
                'direccion': direccion.strip() or None,
                'barrio': barrio.strip() or None,
                'tipo': tipo,
                'dormitorios': entero(r'(\d+)\s*dorm', texto),
                'link': urljoin(self.url_base, a['href']),
                'portal': 'Santa Fe Propiedades',
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code == 200:
            prop['lat'], prop['lng'] = json_ld_geo(r.text)
        return prop
