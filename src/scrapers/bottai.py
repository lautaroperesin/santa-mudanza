"""Bottai: la página de listado embebe `var inmuebles = [...]` con id, precio y coordenadas."""
import html
import json
import re

from src.plataformas.comun import recorrer_paginas
from .base_scraper import BaseScraper

URL = "https://www.bottai.com.ar"
TIPOS = {'Departamentos': 'departamento', 'Casas': 'casa'}


class BottaiScraper(BaseScraper):
    def __init__(self, url_base=URL):
        super().__init__(url_base.rstrip('/'))

    def scrapear(self):
        print(f"Buscando en Bottai ({self.url_base})...")
        return recorrer_paginas(
            'Bottai',
            lambda tipo, pag: ('GET', f"{self.url_base}/inmuebles_list_Alquiler_{tipo}_seleccione_seleccione_0_0",
                               None) if pag == 1 else None,
            self._parsear, tipos=list(TIPOS))

    def _parsear(self, texto, categoria):
        m = re.search(r'var inmuebles = (\[.*?\]);', texto, re.S)
        if not m:
            print("Error en Bottai: no se encontró el JSON de inmuebles")
            return []
        avisos = []
        for inm in json.loads(m.group(1)):
            titulo = html.unescape(inm.get('titulo') or '').strip()
            descripcion = html.unescape(inm.get('descripcion') or '')
            avisos.append({
                'id': f"BOTTAI_{inm['id']}",
                'titulo': titulo,
                'descripcion': descripcion,
                'direccion': titulo,  # el título es la dirección ("RIVADAVIA 2465")
                'precio': inm.get('precio') or 'Consultar',
                'tipo': TIPOS[categoria],
                'lat': inm.get('lat'), 'lng': inm.get('lng'),
                'link': f"{self.url_base}/inmueble_{inm['id']}",
                'portal': 'Bottai',
            })
        return avisos
