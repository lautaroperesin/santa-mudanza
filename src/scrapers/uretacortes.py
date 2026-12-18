"""Ureta Cortes (WordPress con tema propio, sin API REST pública): /page/N/?operacion=alquiler.
Cada tarjeta (.box.propiedad) trae tipo y barrio en sus clases CSS y los rasgos con title=..."""
import re

from bs4 import BeautifulSoup

from src.plataformas.comun import recorrer_paginas
from src.plataformas.wordpress_api import tipo_desde_slug
from .base_scraper import BaseScraper

URL = "https://uretacortes.com.ar"


class UretacortesScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base.rstrip('/'))

    def scrapear(self):
        print(f"Buscando en Ureta Cortes ({self.url_base})...")
        return recorrer_paginas(
            'Ureta Cortes',
            lambda _, pag: ('GET', f"{self.url_base}/{f'page/{pag}/' if pag > 1 else ''}"
                                   f"?s=&tipo=&operacion=alquiler&location=santa-fe&moneda=&price_low=&price_high=",
                            None),
            self._parsear, max_paginas=30)

    def _parsear(self, html, _):
        avisos = []
        for box in BeautifulSoup(html, 'html.parser').select('.box.propiedad'):
            clases = box.get('class', [])
            id_post = next((c[5:] for c in clases if re.match(r'post-\d+$', c)), None)
            a = box.select_one('.title-container a[href]')
            if not id_post or not a:
                continue
            slug_tipo = next((c[5:] for c in clases if c.startswith('tipo-')), '')
            barrios = [c[9:] for c in clases if c.startswith('location-') and c != 'location-santa-fe']
            rasgo = lambda t: (box.find('span', title=t).get_text(strip=True) if box.find('span', title=t) else None)
            precio_tag = box.select_one('.price-block .highlight')
            titulo = a.get_text(strip=True)
            avisos.append({
                'id': f"URETACORTES_{id_post}",
                'titulo': titulo,
                'precio': precio_tag.get_text(strip=True) if precio_tag else 'Consultar',
                'descripcion': titulo,
                'direccion': titulo,
                'barrio': barrios[0].replace('-', ' ') if barrios else None,
                # sin clase tipo-*: se infiere del texto en el normalizador
                'tipo': tipo_desde_slug(slug_tipo) if slug_tipo else None,
                'tipo_desconocido': not slug_tipo,
                'dormitorios': rasgo('Dormitorios'),
                'ambientes': rasgo('Ambientes'),
                'link': a['href'],
                'portal': 'Ureta Cortes Inmobiliaria',
            })
        # descartar locales, cocheras, etc. (los que sí tienen tipo y no es vivienda)
        return [dict(p, tipo=p['tipo']) for p in avisos if p.pop('tipo_desconocido') or p['tipo']]
