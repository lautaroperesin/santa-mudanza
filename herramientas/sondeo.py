"""Sondeo puntual desde GitHub Actions (workflow sondeo.yml): ¿qué rutas de Benuzzi y Guastavino
responden desde la IP del runner, y los sitios de la plataforma "listing" aceptan la conexión?
Imprime una tabla Markdown para el resumen del job. No toca datos."""
import re
import sys
import time

import requests

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/131.0 Safari/537.36',
           'Accept-Language': 'es-AR,es;q=0.9'}
WP = ['https://benuzzi.com', 'https://guastavinoeimbert.com.ar']
LISTING = ['https://www.gimenezinmobiliaria.com.ar', 'http://www.gimenezinmobiliaria.com.ar',
           'https://www.raffininmobiliaria.com.ar', 'https://inmobiliariaweidmann.com.ar']
RUTAS = ['/', '/wp-json/wp/v2/types', '/wp-json/wp/v2/properties?per_page=1', '/?rest_route=/wp/v2/properties&per_page=1',
         '/?feed=rss2&post_type=property', '/feed/?post_type=property', '/sitemap_index.xml', '/wp-sitemap.xml',
         '/propiedades/', '/alquiler/']


def sondear(url, conexion=8):
    try:
        r = requests.get(url, headers=HEADERS, timeout=(conexion, 20))
        titulo = re.search(r'<title[^>]*>(.*?)</title>', r.text, re.S | re.I)
        muestra = ' '.join((titulo.group(1) if titulo else r.text[:80]).split())[:60]
        return f"{r.status_code} | {len(r.text) // 1024} KB | {r.headers.get('content-type', '')[:25]} | {muestra}"
    except requests.RequestException as e:
        return f"ERROR | - | - | {type(e).__name__}"


print('IP de salida:', requests.get('https://api.ipify.org', timeout=10).text)
print('\n| URL | Status | Tamaño | Tipo | Título |\n|---|---|---|---|---|')
for base in WP:
    for ruta in RUTAS:
        print(f"| {base}{ruta} | {sondear(base + ruta).replace(' | ', ' | ')} |")
        time.sleep(3)  # una pausa entre pedidos: el 429 puede ser por ráfaga
for url in LISTING:
    print(f"| {url}/ | {sondear(url + '/')} |")
sys.stdout.flush()
