"""Penalva (sitio Next.js de la plataforma Kubbo).

La página /mapa embebe el catálogo completo como JSON (tipo, dormitorios, moneda,
coordenadas), así que no hace falta parsear tarjetas ni paginar.
"""
from src.plataformas.comun import get, objetos_json_next
from src.plataformas.wordpress_api import tipo_desde_slug
from .base_scraper import BaseScraper

URL_BASE = "https://penalvainmobiliaria.com.ar"


class PenalvaScraper(BaseScraper):
    def __init__(self, url_base=URL_BASE):
        super().__init__(url_base.rstrip('/'))

    def scrapear(self):
        print(f"Buscando en Penalva ({self.url_base}/mapa)...")
        try:
            r = get(f"{self.url_base}/mapa")
            if r.status_code != 200:
                print(f"Error {r.status_code} al conectar con Penalva")
                return []
            objetos = objetos_json_next(r.text, ('id', 'propertyType', 'type', 'price'))
        except Exception as e:
            print(f"Error scrapeando Penalva: {e}")
            return []

        resultados = []
        for o in objetos:
            tipo = tipo_desde_slug((o.get('propertyType') or '').lower())
            if (o.get('type') or '').lower() != 'alquiler' or not tipo or not o.get('published', True):
                continue
            if o.get('city') and 'santa fe' not in o['city'].lower():
                continue
            simbolo = 'USD' if (o.get('currency') or 'ARS') == 'USD' else '$'
            precio = f"{simbolo} {o['price']:,}".replace(',', '.') if o.get('price') else 'Consultar'
            resultados.append({
                'id': f"PENALVA_{o['id']}",
                'titulo': (o.get('title') or '').strip(),
                'precio': precio,
                'descripcion': o.get('address') or '',
                'direccion': o.get('address'),
                'tipo': tipo,
                'dormitorios': o.get('bedrooms'),
                'lat': o.get('lat'), 'lng': o.get('lng'),
                'link': f"{self.url_base}/propiedad/{o['id']}",
                'portal': 'Penalva',
            })
        return resultados
