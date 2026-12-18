"""Sitios de inmobiliarias hechos con Tokko Broker (búsqueda en /Buscar).

Conviven dos plantillas de tarjeta (lista `.resultados-list li` y tarjetas
`feat_property`), así que no dependemos de clases CSS: cada aviso se ancla en
su enlace a la ficha `/p/<id>-<Tipo>-en-Alquiler-en-<Barrio>-<Dirección>`, y
el resto se lee del texto de la tarjeta. La ficha trae las coordenadas.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper
from .wordpress_api import tipo_desde_slug
from .comun import coordenadas_en_html, entero, get, precio_en_texto

# operation=2: alquiler. No filtramos por tipo en la URL (los códigos varían entre
# sitios): se descartan en el código los que no son departamento ni casa.
RUTA_BUSQUEDA = "/Buscar?operation=2&o=2,2&1=1"

_ENLACE = re.compile(r'^(?:https?://[^/]+)?/p/(\d+)-')
_ENLACE_TIPO = re.compile(r'/p/\d+-([A-Za-z]+)')


class TokkoScraper(BaseScraper):
    def __init__(self, url_base, prefijo, portal, ruta=RUTA_BUSQUEDA, max_paginas=15):
        super().__init__(url_base.rstrip('/'))
        self.prefijo, self.portal, self.ruta, self.max_paginas = prefijo, portal, ruta, max_paginas

    def scrapear(self):
        print(f"Buscando en {self.portal} (Tokko {self.url_base})...")
        resultados, vistos = [], set()
        try:
            for pagina in range(1, self.max_paginas + 1):
                url = self.url_base + self.ruta + (f"&p={pagina}" if pagina > 1 else '')
                r = get(url)
                if r.status_code != 200:
                    print(f"Error {r.status_code} al conectar con {self.portal}")
                    break
                nuevos = [p for p in self._parsear(r.text) if p['id'] not in vistos]
                if not nuevos:
                    break  # Tokko repite la última página cuando se pasa del final
                for p in nuevos:
                    vistos.add(p['id'])
                    if p['tipo'] and not p.pop('fuera_de_ciudad'):
                        resultados.append(p)
        except Exception as e:
            print(f"Error scrapeando {self.portal}: {e}")
        return resultados

    def _tarjeta(self, enlace, id_prop):
        """Sube desde el enlace hasta el contenedor más grande que solo habla de este aviso."""
        nodo = enlace
        while nodo.parent is not None and nodo.parent.name not in ('body', 'html', '[document]'):
            ids = {m.group(1) for a in nodo.parent.find_all('a', href=True)
                   if (m := _ENLACE.match(a['href']))}
            if ids - {id_prop}:
                break
            nodo = nodo.parent
        return nodo

    def _parsear(self, html):
        soup = BeautifulSoup(html, 'html.parser')
        avisos, ids = [], set()
        for a in soup.find_all('a', href=True):
            m = _ENLACE.match(a['href'])
            if not m or m.group(1) in ids:
                continue
            id_prop = m.group(1)
            ids.add(id_prop)
            tarjeta = self._tarjeta(a, id_prop)
            texto = ' '.join(tarjeta.get_text(' ', strip=True).split())
            link = urljoin(self.url_base + '/', a['href'])

            # "Departamento en Alquiler en Candioti Sur, Santa Fe ..." (alt de la foto o título)
            descriptor = ' '.join(filter(None, [*(img.get('alt') for img in tarjeta.find_all('img')), texto]))
            # "... en <Barrio>, Santa Fe" -> barrio; "... en Santa Fe, La Capital" -> sin barrio;
            # "... en Arroyo Aguiar, La Capital" -> otra localidad, se descarta
            barrio, fuera_de_ciudad = None, False
            mb = re.search(r'en Alquiler en ([^,]+),\s*([A-Za-zÁÉÍÓÚáéíóúñ ]+)', descriptor)
            if mb:
                lugar, region = mb.group(1).strip(), mb.group(2).strip()
                if lugar.lower() == 'santa fe':
                    pass
                elif region.lower().startswith('santa fe'):
                    barrio = lugar
                else:
                    fuera_de_ciudad = True

            dir_tag = tarjeta.select_one('.card-address, .prop-desc-dir')
            direccion = dir_tag.get_text(' ', strip=True) if dir_tag else None
            if not direccion:  # el slug termina en la dirección: ...-en-Roma-Mendoza-3981-Piso-6
                slug = link.rsplit('/p/', 1)[-1].split('-', 1)[-1].replace('-', ' ')
                direccion = re.sub(r'^.*? en Alquiler en ', '', slug)

            titulo_tag = tarjeta.select_one('.prop-desc-tipo-ub, h4, h3')
            titulo = titulo_tag.get_text(' ', strip=True) if titulo_tag else direccion

            avisos.append({
                'id': f"{self.prefijo}_{id_prop}",
                'titulo': titulo,
                'precio': precio_en_texto(texto),
                'descripcion': direccion,
                'direccion': direccion,
                'barrio': barrio,
                'tipo': tipo_desde_slug(_ENLACE_TIPO.search(a['href']).group(1).lower())
                        if _ENLACE_TIPO.search(a['href']) else None,
                'dormitorios': entero(r'Dormitorios?:?\s*(\d+)', texto),
                'ambientes': entero(r'Ambientes:?\s*(\d+)', texto),
                'link': link,
                'portal': self.portal,
                'fuera_de_ciudad': fuera_de_ciudad,
            })
        return avisos

    def enriquecer(self, prop):
        r = get(prop['link'])
        if r.status_code == 200:
            prop['lat'], prop['lng'] = coordenadas_en_html(r.text)
            texto = ' '.join(BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True).split())
            if prop.get('dormitorios') is None:
                prop['dormitorios'] = entero(r'Dormitorios\s*:?\s*(\d+)', texto)
            if prop.get('ambientes') is None:
                prop['ambientes'] = entero(r'Ambientes\s*:?\s*(\d+)', texto)
        return prop
