"""Orcu Inmobiliaria: búsqueda por POST (sin paginación); la tarjeta no trae precio,
así que precio, zona, dormitorios y coordenadas salen de la ficha."""
import re

from bs4 import BeautifulSoup

from src.plataformas.comun import coordenadas_en_html, entero, get, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.orcuinmobiliaria.com.ar/resultados"
TIPOS = {'1': 'casa', '2': 'departamento'}  # códigos del formulario de búsqueda


class OrcuScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en Orcu ({self.url_base})...")
        return recorrer_paginas(
            'Orcu',
            lambda tipo, pag: ('POST', self.url_base, {'operacion': 'A', 'tipos[]': [tipo]}) if pag == 1 else None,
            self._parsear, tipos=list(TIPOS))

    def _parsear(self, html, codigo_tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('.card-deck .card'):
            h5 = card.find('h5', class_='card-title')
            a = h5.find('a', href=True) if h5 else None
            if not a or '/detalles/' not in a['href']:
                continue
            desc = card.find('p', class_='card-text')
            titulo = h5.get_text(strip=True)
            avisos.append({
                'id': f"ORCU_{a['href'].split('/detalles/')[1].split('/')[0]}",
                'titulo': titulo,
                'descripcion': desc.get_text(' ', strip=True) if desc else '',
                'direccion': re.split(r'\s+-\s+', titulo)[0],  # "CORRIENTES 3149 - 1º PISO"
                'precio': 'Consultar',
                'tipo': TIPOS[codigo_tipo],
                'link': a['href'],
                'portal': 'Orcu Inmobiliaria',
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code != 200:
            return prop
        texto = ' '.join(BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True).split())
        prop['lat'], prop['lng'] = coordenadas_en_html(r.text)
        m = re.search(r'Precio:\s*((?:U\$S|USD|\$)\s*[\d.,]+)', texto)
        if m:
            prop['precio'] = m.group(1)
        m = re.search(r'Zona:\s*(.+?)\s+Direcci', texto)
        if m:
            prop['barrio'] = m.group(1).title()
        prop['dormitorios'] = entero(r'Dormitorios:\s*(\d+)', texto)
        if prop['dormitorios'] is None and re.search(r'Dormitorios:\s*Monoambiente', texto):
            prop['dormitorios'] = 0
        return prop
