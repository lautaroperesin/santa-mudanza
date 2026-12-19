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


def test_esperas_largas_ante_429_si_se_piden(monkeypatch):
    respuestas = [_Resp(429), _Resp(429), _Resp(200)]
    esperas = []
    monkeypatch.setattr(requests, 'request', lambda *a, **k: respuestas.pop(0))
    monkeypatch.setattr(comun.time, 'sleep', esperas.append)
    assert comun.get('https://x', esperas_429=(40, 70)).status_code == 200
    assert esperas == [40, 70]


def test_429_persistente_devuelve_el_ultimo_429(monkeypatch):
    monkeypatch.setattr(requests, 'request', lambda *a, **k: _Resp(429))
    monkeypatch.setattr(comun.time, 'sleep', lambda s: None)
    assert comun.get('https://x', esperas_429=(40, 70)).status_code == 429
