"""Cada scraper parsea las respuestas grabadas en tests/fixtures/<NOMBRE>/ (sin red).

Para regenerar los fixtures: python -m herramientas.diagnostico --grabar
Un portal sin fixtures (caído al grabar) se saltea.
"""
import contextlib
import io
import os

import pytest

from herramientas.grabador import Reproductor
from src.normalizador import normalizar
from src.portales import construir_scrapers
from src.scrapers.base_scraper import BaseScraper

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')
SCRAPERS = {s.nombre: s for s in construir_scrapers()}


def _con_fixtures():
    return sorted(n for n in SCRAPERS if os.path.exists(os.path.join(FIXTURES, n, 'indice.json')))


def _correr(nombre, funcion):
    with Reproductor(os.path.join(FIXTURES, nombre)), contextlib.redirect_stdout(io.StringIO()):
        return funcion()


@pytest.mark.parametrize('nombre', _con_fixtures())
def test_scraper_parsea_fixtures(nombre):
    scraper = SCRAPERS[nombre]
    avisos = _correr(nombre, scraper.scrapear)
    if not avisos:
        pytest.skip(f'{nombre}: el portal no devolvió avisos al grabar los fixtures')
    ids = [a['id'] for a in avisos]
    assert len(ids) == len(set(ids)), 'IDs repetidos'
    prefijo = nombre + '_'
    for a in avisos:
        assert a['id'].startswith(prefijo), a['id']
        for campo in ('titulo', 'precio', 'link', 'portal'):  # los que usa el Notificador
            assert a.get(campo) is not None, (a['id'], campo)
        assert a['link'].startswith('http')
        n = normalizar(a)
        assert n['tipo'] in ('departamento', 'casa', None)
    # al menos la mitad de los avisos debe tener tipo y precio interpretables
    norm = [normalizar(a) for a in avisos]
    assert sum(n['tipo'] is not None for n in norm) >= len(norm) / 2


@pytest.mark.parametrize('nombre', _con_fixtures())
def test_enriquecer_con_ficha_grabada(nombre):
    scraper = SCRAPERS[nombre]
    avisos = _correr(nombre, scraper.scrapear)
    if not avisos:
        pytest.skip('sin avisos')
    antes = dict(avisos[0])
    despues = _correr(nombre, lambda: scraper.enriquecer(dict(antes)))
    assert despues['id'] == antes['id']
    if type(scraper).enriquecer is not BaseScraper.enriquecer:
        # las plataformas que visitan la ficha deben aportar algún dato
        aporta = [k for k in ('lat', 'precio', 'dormitorios') if despues.get(k) not in (None, 'Consultar')
                  and despues.get(k) != antes.get(k)]
        assert aporta or antes.get('lat') is not None, f'{nombre}: la ficha no aportó datos'
