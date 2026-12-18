"""Salas Inmobiliaria: listado.php con &pag=N (8 avisos por página)."""
import re

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.salasinmobiliaria.com.ar/listado.php"
TIPOS = {'5': 'departamento', '2': 'casa'}  # id_tipo del formulario


class SalasScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en Salas ({self.url_base})...")
        return recorrer_paginas(
            'Salas',
            lambda tipo, pag: ('GET', f"{self.url_base}?id_operacion=3&id_tipo={tipo}&dormitorios=&monoambientes="
                                      f"&id_zona=&rango=&pag={pag}", None),
            self._parsear, tipos=list(TIPOS), max_paginas=30)

    def _parsear(self, html, codigo_tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('#posts .entry'):
            h3 = card.select_one('.real-estate-item-price h3')
            a = card.select_one('.real-estate-item-image a[href]')
            if not h3 or not a:
                continue
            link = a['href']
            titulo = h3.get_text(' ', strip=True)  # "Pje Castrobarro 3300, Barranquitas"
            texto = ' '.join(card.stripped_strings)
            precio_tag = card.select_one('.real-estate-item-desc .thumb-icono-2 span')
            direccion, _, barrio = titulo.partition(',')
            avisos.append({
                'id': f"SALAS_{link.rstrip('/').split('/')[-1].split('-')[0]}",
                'titulo': titulo,
                'precio': precio_tag.get_text(strip=True) if precio_tag else 'Consultar',
                'descripcion': titulo,
                'direccion': direccion.strip(),
                'barrio': barrio.strip() or None,
                'tipo': TIPOS[codigo_tipo],
                'dormitorios': 0 if re.search(r'monoambiente', texto, re.I) else entero(r'(\d+)\s*Dorm', texto),
                'link': link,
                'portal': 'Salas Inmobiliaria',
            })
        return avisos
