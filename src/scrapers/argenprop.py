"""Argenprop: listado por tipo en Santa Fe capital, 20 avisos por página (?pagina-N).

Las fichas devuelven 202 con contenido vacío (protección anti-bot), así que se usa solo
lo que trae la tarjeta: dirección, precio (data-precio/data-moneda), dormitorios y ambientes.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.argenprop.com"
TIPOS = {'departamentos': 'departamento', 'casas': 'casa'}


class ArgenpropScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base.rstrip('/'))

    def scrapear(self):
        print(f"Buscando en Argenprop ({self.url_base})...")
        return recorrer_paginas(
            'Argenprop',
            lambda tipo, pag: ('GET', f"{self.url_base}/{tipo}/alquiler/santa-fe-la-capital"
                                      + (f"?pagina-{pag}" if pag > 1 else ''), None),
            self._parsear, tipos=list(TIPOS), max_paginas=20)

    def _parsear(self, html, categoria):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('.listing__item'):
            a = card.find('a', class_='card')
            id_prop = card.get('id') or (a.get('data-item-card') if a else None)
            if not a or not id_prop:
                continue
            datos = card.find(attrs={'data-precio': True})
            if datos and datos.get('data-precio'):
                simbolo = 'USD' if datos.get('data-moneda') == 'USD' else '$'
                precio = f"{simbolo} {int(float(datos['data-precio'])):,}".replace(',', '.')
            else:
                precio_tag = a.select_one('.card__price')
                precio = ' '.join(precio_tag.get_text(' ', strip=True).split('+')[0].split()) if precio_tag else 'Consultar'

            titulo_tag = a.select_one('.card__title')
            dir_tag = a.select_one('.card__address')
            texto = ' '.join(card.stripped_strings)
            direccion = dir_tag.get_text(' ', strip=True) if dir_tag else None
            avisos.append({
                'id': f"ARGENPROP_{id_prop}",
                'titulo': titulo_tag.get_text(' ', strip=True) if titulo_tag else (direccion or 'Sin título'),
                'descripcion': direccion or '',
                'direccion': re.sub(r'\s*,\s*Santa Fe\s*$', '', direccion) if direccion else None,
                'precio': precio,
                'tipo': TIPOS[categoria],
                'dormitorios': 0 if re.search(r'monoambiente', texto, re.I) else entero(r'(\d+)\s*dorm\.', texto),
                'ambientes': entero(r'(\d+)\s*ambientes?', texto),
                'link': urljoin(self.url_base, a['href']),
                'portal': 'Argenprop',
            })
        return avisos
