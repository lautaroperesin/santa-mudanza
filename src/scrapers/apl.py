"""APL Inmobiliaria: /propiedades con IDs de catálogo (operación, ciudad, tipo) en la URL.
La tarjeta trae dirección, dormitorios y baños; precio y coordenadas salen de la ficha."""
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.plataformas.comun import coordenadas_en_html, get, recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.aplinmobiliaria.com/propiedades"
ALQUILER = '58f554bf615347788ff291d2'
CIUDAD_SANTA_FE = '58bac0b35a9f803452303225'
TIPOS = {  # ids del formulario de búsqueda
    '58f5563d988e744fda7edae3': 'departamento', '624d9510ec26865f17d09e1a': 'departamento',  # depto / depto interno
    '59fb5447785c9c533ce97827': 'departamento',                                              # monoambiente
    '58f5563e2a90f5cb1104b49c': 'casa', '624d9528ec26865f17d09e1b': 'casa',                  # casa / casa interna
    '5a03854e4f363a3c4c1357fe': 'casa',                                                      # dúplex
}


class AplScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base)

    def scrapear(self):
        print(f"Buscando en APL Inmobiliaria ({self.url_base})...")
        return recorrer_paginas(
            'APL Inmobiliaria',
            lambda tipo, pag: ('GET', f"{self.url_base}?" + urlencode(
                {'operacion': ALQUILER, 'ciudad[]': CIUDAD_SANTA_FE, 'tipo_propiedad[]': tipo, 'page': pag}), None),
            self._parsear, tipos=list(TIPOS), max_paginas=10)

    def _parsear(self, html, id_tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('.card-property'):
            a = card.select_one('.card-title a[href]')
            if not a or '/propiedades/' not in a['href']:
                continue
            oculto = a.select_one('.visually-hidden')
            if oculto:
                oculto.extract()
            direccion = a.get_text(' ', strip=True)
            rasgo = lambda t: next((s.get_text(strip=True) for s in card.select('.property-detail')
                                    if s.get('title') == t), None)
            avisos.append({
                'id': f"APL_{a['href'].rstrip('/').split('/')[-1].split('_')[-1]}",
                'titulo': f"{TIPOS[id_tipo].capitalize()} en {direccion}",
                'precio': 'Consultar',
                'descripcion': direccion,
                'direccion': re.split(r'\s+-\s+', direccion)[0],  # "Avellaneda 4027 - Piso 1 - Depto B"
                'tipo': TIPOS[id_tipo],
                'dormitorios': rasgo('Dormitorios'),
                'link': a['href'],
                'portal': 'APL Inmobiliaria',
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code != 200:
            return prop
        prop['lat'], prop['lng'] = coordenadas_en_html(r.text)
        texto = ' '.join(BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True).split())
        m = re.search(r'((?:U\$S|USD|\$)\s*[\d.,]{4,})', texto)
        if m:
            prop['precio'] = m.group(1)
        return prop
