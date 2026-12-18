"""Migone Inmobiliaria (plataforma Xintel): 6 avisos por página (p=0, 1, ...).

La tarjeta solo trae código y tipo; precio y dormitorios salen de la ficha. El sitio
no publica dirección ni coordenadas, así que estos avisos no llegan al mapa
(sí a la base y a Telegram) salvo que la ficha indique el barrio.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, get, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.migoneinmobiliaria.com.ar/propiedades"
TIPOS = {'D': 'departamento', 'C': 'casa'}


class MigoneScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en Migone ({self.url_base})...")
        return recorrer_paginas(
            'Migone',
            lambda tipo, pag: ('GET', f"{self.url_base}?p={pag - 1}&b=All&ope=A&tipo={tipo}&a1=All&cod=", None),
            self._parsear, tipos=list(TIPOS), max_paginas=30)

    def _parsear(self, html, codigo_tipo):
        avisos, vistos = [], set()
        for a in BeautifulSoup(html, 'html.parser').find_all('a', href=re.compile(r'ficha-mig\d+', re.I)):
            href = a['href']
            codigo = re.search(r'(mig\d+)', href, re.I).group(1).lower()
            if codigo in vistos:
                continue
            vistos.add(codigo)
            tarjeta = a.find_parent(class_='hotels-layout') or a.parent
            texto_tag = tarjeta.select_one('.content p.text')
            descripcion = ' '.join(texto_tag.get_text(' ', strip=True).split()) if texto_tag else ''
            avisos.append({
                'id': f"MIGONE_{codigo}",
                'titulo': f"{TIPOS[codigo_tipo].capitalize()} en alquiler {codigo.upper()}",
                'descripcion': descripcion,
                'precio': 'Consultar',
                'tipo': TIPOS[codigo_tipo],
                'link': urljoin(self.url_base, href),
                'portal': 'Migone',
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code != 200:
            return prop
        texto = ' '.join(BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True).split())
        m = re.search(r'Precio:\s*((?:U\$S|USD|\$)\s*[\d.,]+)', texto)
        if m:
            prop['precio'] = m.group(1)
        prop['dormitorios'] = entero(r'(\d+)\s*dormitorios', texto)
        prop['ambientes'] = entero(r'(\d+)\s*ambientes', texto)
        m = re.search(r'Alquiler\s+(?:Departamento|Casa)\s+en\s+([^,]+?)\s*,\s*Ciudad de Santa Fe', texto)
        if m and m.group(1).strip():
            prop['barrio'] = m.group(1).strip()
        return prop
