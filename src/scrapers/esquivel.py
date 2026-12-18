"""Esquivel Inmobiliaria: resultados.php sin paginación; la tarjeta trae tipo, barrio y
dirección, y la ficha precio, dormitorios y coordenadas."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import coordenadas_en_html, entero, get, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.esquivelinmobiliaria.com.ar/resultados.php"
TIPOS = {'1': 'departamento', '2': 'casa'}


class EsquivelScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en Esquivel ({self.url_base})...")
        return recorrer_paginas(
            'Esquivel',
            lambda tipo, pag: ('GET', f"{self.url_base}?bus=av&op=A&tipo={tipo}&zona=&dor=", None) if pag == 1 else None,
            self._parsear, tipos=list(TIPOS))

    def _parsear(self, html, codigo_tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('.product-item'):
            a = card.find('a', href=re.compile(r'propiedad\.php\?id='))
            if not a:
                continue
            id_prop = re.search(r'id=(\d+)', a['href']).group(1)
            detalle = card.select_one('.propiedad-detalle p')
            # "<icono> Candioti <br/> Velez Sársfield 3466"
            lineas = [s.strip() for s in detalle.stripped_strings] if detalle else []
            barrio = lineas[0] if len(lineas) > 1 else None
            direccion = lineas[-1] if lineas else ''
            avisos.append({
                'id': f"ESQUIVEL_{id_prop}",
                'titulo': f"{TIPOS[codigo_tipo].capitalize()} en {direccion}",
                'precio': 'Consultar',
                'descripcion': direccion,
                'direccion': direccion,
                'barrio': barrio,
                'tipo': TIPOS[codigo_tipo],
                'link': urljoin(self.url_base, a['href']),
                'portal': 'Esquivel Inmobiliaria',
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
        prop['dormitorios'] = entero(r'Dormitorios:\s*(\d+)', texto)
        return prop
