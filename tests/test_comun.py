import requests

from src.plataformas import comun


class _Resp:
    def __init__(self, status, headers=None):
        self.status_code, self.headers = status, headers or {}


def test_reintenta_429_y_timeouts(monkeypatch):
    respuestas = [_Resp(429, {'Retry-After': '1'}), requests.ConnectTimeout('colgado'), _Resp(200)]

    def falso(metodo, url, **kwargs):
        r = respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    esperas = []
    monkeypatch.setattr(requests, 'request', falso)
    monkeypatch.setattr(comun.time, 'sleep', esperas.append)
    assert comun.get('https://x').status_code == 200
    assert esperas == [1, 6]


def test_no_reintenta_un_404(monkeypatch):
    llamadas = []
    monkeypatch.setattr(requests, 'request', lambda *a, **k: llamadas.append(1) or _Resp(404))
    assert comun.get('https://x').status_code == 404 and len(llamadas) == 1
