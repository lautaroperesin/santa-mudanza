"""Plataforma de sitios con búsqueda en /listing?...&user_id=N (Gimenez, Raffin, Weidmann,
Administraciones y Mandatos). La tarjeta trae tipo y dormitorios; la ficha, coordenadas.
"""
import re
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper
from .comun import coordenadas_en_html, entero, get
from .wordpress_api import tipo_desde_slug

STATE_SANTA_FE, CITY_SANTA_FE = 21, 12432


class ListingScraper(BaseScraper):
    def __init__(self, url_base, prefijo, portal, user_id, max_paginas=15):
        super().__init__(url_base.rstrip('/'))
        self.prefijo, self.portal, self.user_id, self.max_paginas = prefijo, portal, user_id, max_paginas

    def url_pagina(self, pagina):
        params = {'state': STATE_SANTA_FE, 'city': CITY_SANTA_FE, 'purpose': 'rent', 'type': '', 'beds': '',
                  'q': '', 'user_id': self.user_id, 'shortBy': 'null', 'min_price': '', 'max_price': ''}
        if pagina > 1:
            params['page'] = pagina
        return f"{self.url_base}/listing?{urlencode(params)}"

    def scrapear(self):
        print(f"Buscando en {self.portal} ({self.url_base})...")
        resultados, vistos = [], set()
        try:
            for pagina in range(1, self.max_paginas + 1):
                r = get(self.url_pagina(pagina))
                if r.status_code != 200:
                    print(f"Error {r.status_code} al conectar con {self.portal}")
                    break
                nuevos = [p for p in self._parsear(r.text) if p['id'] not in vistos]
                if not nuevos:
                    break
                for p in nuevos:
                    vistos.add(p['id'])
                    if p['tipo']:
                        resultados.append(p)
        except Exception as e:
            print(f"Error scrapeando {self.portal}: {e}")
        return resultados

    def _parsear(self, html):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('.thumbnail_one'):
            a = card.select_one('.thum_title h5 a')
            if not a:
                continue
            titulo = a.get('title') or a.get_text(strip=True)
            link = a['href']
            cod = card.select_one('.thum_title h7')
            id_prop = (cod.get_text(strip=True).replace('Código:', '').strip() if cod
                       else link.rstrip('/').split('/')[-1])

            precio_tag = card.select_one('.area_price .sale')
            precio = ' '.join(precio_tag.get_text(' ', strip=True).split()) if precio_tag else 'Consultar'

            datos = [d.get_text(' ', strip=True) for d in card.select('.post_author')]
            tipo_txt = datos[0] if datos else ''
            texto = ' '.join(datos)

            # "General Urquiza N°2309, 4° Piso al frente, Santa Fe (Capital), Prop. 475"
            direccion = re.sub(r',?\s*Santa Fe.*$', '', titulo).strip(' ,')

            avisos.append({
                'id': f"{self.prefijo}_{id_prop}",
                'titulo': titulo,
                'precio': precio,
                'descripcion': direccion,
                'direccion': direccion,
                'tipo': tipo_desde_slug(tipo_txt.lower()),
                'dormitorios': entero(r'(\d+)\s*Dormitorios?', texto),
                'link': link,
                'portal': self.portal,
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code == 200:
            prop['lat'], prop['lng'] = coordenadas_en_html(r.text)
        return prop
