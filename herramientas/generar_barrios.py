"""Genera data/barrios.json desde OpenStreetMap (Overpass). Se corre a mano, una vez.

    python -m herramientas.generar_barrios

Toma los place=suburb|neighbourhood|quarter dentro de la caja de Santa Fe
capital y guarda nombre, alias (sin tildes, sin prefijo "Barrio") y centroide.
Revisar el resultado a mano: OSM puede tener barrios faltantes o duplicados.
"""
import json
import re
import sys
import unicodedata

import requests

sys.stdout.reconfigure(encoding='utf-8')

SERVIDORES = ["https://overpass-api.de/api/interpreter",
              "https://overpass.kumi.systems/api/interpreter",
              "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
# sur, oeste, norte, este
CAJA = (-31.72, -60.80, -31.55, -60.60)
CONSULTA = f"""
[out:json][timeout:60];
(
  nwr["place"~"^(suburb|neighbourhood|quarter)$"]({CAJA[0]},{CAJA[1]},{CAJA[2]},{CAJA[3]});
);
out center tags;
"""


def sin_tildes(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def alias(nombre):
    base = sin_tildes(nombre).lower().strip()
    variantes = {base, re.sub(r'^barrio\s+', '', base)}
    return sorted(v for v in variantes if v)


def main():
    elementos = None
    for url in SERVIDORES:  # los servidores públicos de Overpass suelen saturarse
        try:
            r = requests.post(url, data={'data': CONSULTA},
                              headers={'User-Agent': 'mapa-departamentos-santafe/1.0'}, timeout=90)
            elementos = r.json()['elements'] if r.status_code == 200 else None
            if elementos:
                break
            print(f"{url}: HTTP {r.status_code} sin datos")
        except (requests.RequestException, ValueError, KeyError) as e:
            print(f"{url}: {e}")
    if not elementos:
        sys.exit("Ningún servidor Overpass respondió; reintentar más tarde.")
    barrios = {}
    for el in elementos:
        nombre = el.get('tags', {}).get('name')
        if not nombre:
            continue
        lat = el.get('lat') or el.get('center', {}).get('lat')
        lng = el.get('lon') or el.get('center', {}).get('lon')
        if lat is None:
            continue
        clave = sin_tildes(nombre).lower()
        # si hay duplicados (nodo + polígono), preferimos el polígono (centroide más fiel)
        if clave in barrios and el['type'] == 'node':
            continue
        barrios[clave] = {'nombre': nombre, 'alias': alias(nombre), 'lat': round(lat, 6), 'lng': round(lng, 6)}
    salida = sorted(barrios.values(), key=lambda b: b['nombre'])
    with open('data/barrios.json', 'w', encoding='utf-8') as f:
        json.dump(salida, f, indent=1, ensure_ascii=False)
    print(f"{len(salida)} barrios guardados en data/barrios.json")


if __name__ == '__main__':
    main()
