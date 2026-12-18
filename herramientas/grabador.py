"""Graba y reproduce respuestas HTTP de `requests` para tests offline de scrapers.

Grabar:  with Grabador('tests/fixtures/ArgenpropScraper'): scraper.scrapear()
Reproducir: with Reproductor('tests/fixtures/ArgenpropScraper'): scraper.scrapear()

Cada directorio tiene un indice.json {clave: archivo} donde la clave es
"METODO URL" (más el cuerpo, para POST). Los cuerpos se guardan aparte.
"""
import hashlib
import json
import os
from unittest import mock

import requests

_get_original = requests.get
_post_original = requests.post
_request_original = requests.request


def _clave(metodo, url, params=None, data=None):
    clave = f"{metodo.upper()} {url}"
    if params:
        clave += ' ?' + json.dumps(params, sort_keys=True, default=str)
    if data:
        clave += ' #' + json.dumps(data, sort_keys=True, default=str)
    return clave


def _archivo(clave):
    return hashlib.sha1(clave.encode('utf-8')).hexdigest()[:16] + '.txt'


class _Base:
    def __init__(self, directorio):
        self.dir = directorio
        self.indice_path = os.path.join(directorio, 'indice.json')

    def __enter__(self):
        self._parches = [
            mock.patch('requests.get', side_effect=lambda url, **k: self._hacer('GET', url, **k)),
            mock.patch('requests.post', side_effect=lambda url, **k: self._hacer('POST', url, **k)),
            mock.patch('requests.request', side_effect=lambda metodo, url, **k: self._hacer(metodo.upper(), url, **k)),
        ]
        for p in self._parches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self._parches:
            p.stop()
        return False


def _respuesta_vacia(url, status=404):
    resp = requests.models.Response()
    resp.url, resp.status_code, resp._content = url, status, b''
    return resp


def _recortar(resp, max_items=20):
    """Las listas JSON largas (API de WordPress, 100 avisos con todo el contenido) se guardan
    recortadas para que los fixtures no pesen megas; el scraper recibe la respuesta completa."""
    if 'json' in resp.headers.get('content-type', ''):
        try:
            datos = resp.json()
        except ValueError:
            return resp.text
        if isinstance(datos, list) and len(datos) > max_items:
            return json.dumps(datos[:max_items], ensure_ascii=False)
    return resp.text


class Grabador(_Base):
    """limite: máximo de respuestas a grabar (las siguientes devuelven 404 sin pedirse),
    para que los fixtures no ocupen megas. Se puede cambiar entre llamadas (None = sin tope)."""

    def __init__(self, directorio, limite=None):
        super().__init__(directorio)
        self.limite = limite

    def __enter__(self):
        os.makedirs(self.dir, exist_ok=True)
        self.indice = {}
        self.grabadas_con_tope = 0
        return super().__enter__()

    def _hacer(self, metodo, url, **kwargs):
        if self.limite is not None:
            if self.grabadas_con_tope >= self.limite:
                return _respuesta_vacia(url)
            self.grabadas_con_tope += 1
        resp = _request_original(metodo, url, **kwargs)
        clave = _clave(metodo, url, kwargs.get('params'), kwargs.get('data'))
        nombre = _archivo(clave)
        with open(os.path.join(self.dir, nombre), 'w', encoding='utf-8') as f:
            f.write(_recortar(resp))
        self.indice[clave] = {'archivo': nombre, 'status': resp.status_code,
                              'headers': {k: v for k, v in resp.headers.items()
                                          if k.lower() in ('content-type', 'x-wp-total', 'x-wp-totalpages')}}
        return resp

    def __exit__(self, *exc):
        super().__exit__(*exc)
        with open(self.indice_path, 'w', encoding='utf-8') as f:
            json.dump(self.indice, f, indent=1, ensure_ascii=False)
        return False


class Reproductor(_Base):
    """Devuelve las respuestas grabadas; lo no grabado responde 404 (sin red)."""

    def __enter__(self):
        with open(self.indice_path, encoding='utf-8') as f:
            self.indice = json.load(f)
        return super().__enter__()

    def _hacer(self, metodo, url, **kwargs):
        clave = _clave(metodo, url, kwargs.get('params'), kwargs.get('data'))
        resp = requests.models.Response()
        resp.url = url
        entrada = self.indice.get(clave)
        if not entrada:
            return _respuesta_vacia(url)
        with open(os.path.join(self.dir, entrada['archivo']), encoding='utf-8') as f:
            resp._content = f.read().encode('utf-8')
        resp.status_code = entrada['status']
        resp.encoding = 'utf-8'
        resp.headers.update(entrada.get('headers', {}))
        return resp
