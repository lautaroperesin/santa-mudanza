"""Migone Inmobiliaria (plataforma Xintel): 6 avisos por página (p=0, 1, ...).

La tarjeta solo trae código y tipo. La ficha carga sus datos con JavaScript desde la API
de Xintel (xintelapi.com.ar), con la clave pública que el sitio entrega a cualquier
visitante: de ahí salen dirección, coordenadas, barrio, precio y dormitorios. Las
claves se leen de la ficha en cada visita (no se guardan acá) por si el sitio las rota.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, get, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.migoneinmobiliaria.com.ar/propiedades"
API = "https://xintelapi.com.ar/"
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
        ficha = self._ficha_api(r.text)
        if ficha:
            return self._desde_api(prop, ficha)
        # respaldo: el texto que la ficha trae renderizado (sin dirección)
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

    @staticmethod
    def _ficha_api(html):
        """Pide a la API de Xintel los datos que la ficha muestra con JavaScript."""
        bloque = re.search(r"'json'\s*:\s*'fichas\.propiedades'.*?\}", html, re.S)
        if not bloque:
            return None
        params = dict(re.findall(r"'(suc|global|apiK|id)'\s*:\s*'([^']*)'", bloque.group(0)))
        if len(params) < 4:
            return None
        params.update({'json': 'fichas.propiedades', 'emprendimiento': 'True', 'compartida': 'false'})
        try:
            r = get(API, params=params)
            return r.json()['resultado']['ficha'][0] if r.status_code == 200 else None
        except (ValueError, KeyError, IndexError, TypeError):
            return None

    @staticmethod
    def _desde_api(prop, f):
        calle, numero = (f.get('in_cal') or '').strip(), (f.get('in_nro') or '').strip()
        if calle:
            prop['direccion'] = f"{calle.title()} {numero}".strip() if numero not in ('', '0', 's/n') else calle.title()
        try:
            lat, lng = (float(x) for x in (f.get('in_coo') or '').split(','))
            prop['lat'], prop['lng'] = lat, lng
        except ValueError:
            pass
        if (f.get('in_bar') or '').strip():
            prop['barrio'] = f['in_bar'].strip().title()
        if re.search(r'\d', f.get('precio') or ''):
            prop['precio'] = f['precio']
        prop['dormitorios'] = entero(r'(\d+)', f.get('dormitorios') or '')
        prop['ambientes'] = entero(r'(\d+)', f.get('ambientes') or '')
        if prop.get('direccion'):
            prop['titulo'] = f"{prop['tipo'].capitalize()} en alquiler · {prop['direccion']}"
        return prop
