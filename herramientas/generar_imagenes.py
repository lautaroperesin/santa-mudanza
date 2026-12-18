"""Genera las imágenes para compartir de la web (web/public/og.png, 1200x630, y los íconos).

Los puntos del mapa son las ubicaciones reales de docs/propiedades.json, así que la imagen
se puede regenerar cuando cambie mucho el catálogo:

    python -m herramientas.generar_imagenes
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLICO = os.path.join(RAIZ, 'web', 'public')
FUENTE = os.path.join(RAIZ, 'web', 'node_modules', '@fontsource-variable', 'inter', 'files',
                      'inter-latin-wght-normal.woff2')
TEAL, TEAL_OSCURO, TINTA, GRIS = (13, 148, 136), (15, 118, 110), (15, 23, 42), (100, 116, 139)
CAJA = (-31.72, -31.55, -60.78, -60.62)  # lat mín/máx, lng mín/máx (casco urbano)


def fuente(tamano, peso):
    f = ImageFont.truetype(FUENTE, tamano)
    try:
        f.set_variation_by_axes([peso])
    except OSError:
        pass
    return f


def casita(d, x, y, lado, fondo=TEAL):
    """El mismo ícono que web/public/favicon.svg, escalado."""
    k = lado / 32
    d.rounded_rectangle([x, y, x + lado, y + lado], radius=8 * k, fill=fondo)
    pts = [(16, 7), (7, 14.2), (7, 25), (13.5, 25), (13.5, 19), (18.5, 19), (18.5, 25), (25, 25), (25, 14.2)]
    d.polygon([(x + px * k, y + py * k) for px, py in pts], fill='white')


def imagen_og(avisos):
    W, H = 1200, 630
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)

    # mapa: panel derecho con un punto por aviso
    px0, py0, px1, py1 = 640, 40, 1160, 590
    d.rounded_rectangle([px0, py0, px1, py1], radius=28, fill=(240, 247, 246))
    for i in range(1, 6):
        x = px0 + (px1 - px0) * i / 6
        d.line([(x, py0 + 10), (x, py1 - 10)], fill=(225, 236, 234), width=2)
        y = py0 + (py1 - py0) * i / 6
        d.line([(px0 + 10, y), (px1 - 10, y)], fill=(225, 236, 234), width=2)
    lat0, lat1, lng0, lng1 = CAJA
    puntos = [(px0 + 20 + (a['lng'] - lng0) / (lng1 - lng0) * (px1 - px0 - 40),
               py1 - 20 - (a['lat'] - lat0) / (lat1 - lat0) * (py1 - py0 - 40))
              for a in avisos if a.get('lat') and lat0 < a['lat'] < lat1 and lng0 < a['lng'] < lng1]
    puntos = [(x, y) for x, y in puntos if px0 + 14 < x < px1 - 14 and py0 + 14 < y < py1 - 14]
    for x, y in puntos:
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(*TEAL, ), outline='white', width=2)
    # tres "pines" de precio como los de la web
    for (fx, fy), texto in zip([(0.30, 0.32), (0.62, 0.55), (0.42, 0.74)], ['$ 480 mil', '$ 650 mil', '$ 720 mil']):
        x, y = px0 + fx * (px1 - px0), py0 + fy * (py1 - py0)
        f = fuente(26, 700)
        ancho = d.textlength(texto, font=f) + 32
        d.rounded_rectangle([x - ancho / 2, y, x + ancho / 2, y + 48], radius=24, fill=TINTA)
        d.text((x, y + 24), texto, font=f, fill='white', anchor='mm')

    # texto
    casita(d, 70, 78, 72)
    d.text((160, 114), 'Santa ', font=fuente(54, 800), fill=TINTA, anchor='lm')
    d.text((160 + d.textlength('Santa ', font=fuente(54, 800)), 114), 'Mudanza', font=fuente(54, 800),
           fill=TEAL, anchor='lm')
    y = 220
    for linea in ['Todos los alquileres', 'de Santa Fe en', 'un solo mapa']:
        d.text((70, y), linea, font=fuente(58, 800), fill=TINTA)
        y += 70
    portales = len({e['portal'] for a in avisos for e in a.get('enlaces', [])})
    d.text((70, 455), f'Departamentos y casas de {portales}', font=fuente(28, 500), fill=GRIS)
    d.text((70, 492), 'inmobiliarias y portales, con filtros.', font=fuente(28, 500), fill=GRIS)
    d.text((70, 556), 'santa-mudanza.vercel.app', font=fuente(28, 700), fill=TEAL_OSCURO)
    img.save(os.path.join(PUBLICO, 'og.png'), optimize=True)


def iconos():
    for lado, nombre in [(180, 'apple-touch-icon.png'), (192, 'icono-192.png'), (512, 'icono-512.png')]:
        img = Image.new('RGB', (lado, lado), TEAL)
        casita(ImageDraw.Draw(img), 0, 0, lado)
        img.save(os.path.join(PUBLICO, nombre), optimize=True)


if __name__ == '__main__':
    with open(os.path.join(RAIZ, 'docs', 'propiedades.json'), encoding='utf-8') as f:
        datos = json.load(f)
    imagen_og(datos['propiedades'])
    iconos()
    print('Listo: web/public/og.png e íconos')
