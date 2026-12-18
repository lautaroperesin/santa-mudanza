"""Sarricchio (Joomla + componente siiweb). Búsqueda por tipo en la localidad Santa Fe."""
import re
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://sarricchio.com/index.php"
LOCALIDAD_SANTA_FE = '18308'
TIPOS = {'1': 'departamento', '15': 'departamento', '2': 'casa'}  # depto, depto dúplex, casa


class SarricchioScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en Sarricchio ({self.url_base})...")
        return recorrer_paginas(
            'Sarricchio',
            lambda tipo, pag: ('GET', f"{self.url_base}?operation_type=2&id_tipo_propiedad={tipo}"
                                      f"&numero_ambientes_propiedad=&id_localidad={LOCALIDAD_SANTA_FE}&Itemid=101"
                                      f"&option=com_siiweb&view=properties&mod_inteliarsii_search=1"
                                      f"&limitstart={(pag - 1) * 20}", None),
            self._parsear, tipos=list(TIPOS), max_paginas=10)

    def _parsear(self, html, id_tipo):
        avisos = []
        soup = BeautifulSoup(html, 'html.parser')
        for card in soup.select('.property_container') or soup.select('.property_item'):
            a = card.select_one('.property_title_link, a.title')
            if not a:
                continue
            link = urljoin(self.url_base, a['href'])
            id_prop = parse_qs(urlparse(link).query).get('id', [None])[0]
            if not id_prop:
                continue
            titulo = a.get_text(' ', strip=True)  # "DEPARTAMENTO EN SAN MARTIN 1900 PISO 8 DPTO. 2, SANTA FE, SANTA FE"
            texto = ' '.join(card.stripped_strings)
            precio_tag = card.select_one('.price_container, .price')
            precio = precio_tag.get_text(' ', strip=True) if precio_tag else 'Consultar'
            direccion = re.sub(r'^.*?\bEN\s+', '', titulo.split(',')[0], flags=re.I)
            avisos.append({
                'id': f"SARRICCHIO_{id_prop}",
                'titulo': titulo,
                'precio': precio if re.search(r'\d', precio) else 'Consultar',
                'descripcion': titulo,
                'direccion': direccion,
                'tipo': TIPOS[id_tipo],
                'dormitorios': entero(r'(\d+)\s*dormitorio', texto),
                'link': link,
                'portal': 'Sarricchio Inmobiliaria',
            })
        return avisos
