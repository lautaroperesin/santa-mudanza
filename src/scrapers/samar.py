"""Samar Propiedades (sitio Next.js). Tarjetas por categoría, 12 por página (&pagina=N);
la ficha trae coordenadas en JSON-LD.

El ID es el slug de la URL (/inmueble/<slug>/), igual que en la versión anterior del sitio.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.plataformas.comun import entero, get, json_ld_geo
from .base_scraper import BaseScraper

URL_BASE = "https://www.samarpropiedades.com.ar"
CATEGORIAS = {'departamentos': 'departamento', 'casas': 'casa'}


class SamarScraper(BaseScraper):
    def __init__(self, url_base=URL_BASE, max_paginas=15):
        super().__init__(url_base.rstrip('/'))
        self.max_paginas = max_paginas

    def scrapear(self):
        print(f"Buscando en Samar ({self.url_base})...")
        resultados, vistos = [], set()
        try:
            for categoria, tipo in CATEGORIAS.items():
                for pagina in range(1, self.max_paginas + 1):
                    url = f"{self.url_base}/categoria-inmueble/{categoria}/?operacion=alquiler"
                    if pagina > 1:
                        url += f"&pagina={pagina}"
                    r = get(url)
                    if r.status_code != 200:
                        if pagina == 1:  # en páginas siguientes, 404 = no hay más
                            print(f"Error {r.status_code} al conectar con Samar")
                        break
                    nuevos = [p for p in self._parsear(r.text, tipo) if p['id'] not in vistos]
                    if not nuevos:
                        break
                    for p in nuevos:
                        vistos.add(p['id'])
                        resultados.append(p)
        except Exception as e:
            print(f"Error scrapeando Samar: {e}")
        return resultados

    def _parsear(self, html, tipo):
        avisos = []
        for card in BeautifulSoup(html, 'html.parser').select('article'):
            a = card.find('a', href=re.compile(r'^/inmueble/'))
            if not a:
                continue
            slug = a['href'].strip('/').split('/')[-1]
            partes = list(card.stripped_strings)
            texto = ' '.join(partes)
            if 'alquiler' not in texto.lower():
                continue
            h3 = card.find('h3')
            titulo = h3.get_text(strip=True) if h3 else slug.replace('-', ' ')
            precio_tag = card.find(class_=re.compile('text-precio'))
            precio = precio_tag.get_text(strip=True) if precio_tag else 'Consultar'
            avisos.append({
                'id': f"SAMAR_{slug}",
                'titulo': titulo,
                'precio': precio,
                'descripcion': titulo,
                'direccion': titulo,  # el título de Samar es la dirección
                'tipo': tipo,
                'dormitorios': entero(r'(\d+)\s*dorm', texto),
                'link': urljoin(self.url_base, a['href']),
                'portal': 'Samar',
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code == 200:
            prop['lat'], prop['lng'] = json_ld_geo(r.text)
        return prop
