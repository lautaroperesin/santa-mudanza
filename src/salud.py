"""Seguimiento de la salud de cada scraper entre corridas (data/salud.json)."""
import json
import os
from datetime import datetime, timedelta, timezone

from .normalizador import normalizar

CAMPOS_COBERTURA = ('precio_num', 'dormitorios', 'tipo', 'lat')


def _ahora():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class Salud:
    def __init__(self, archivo='data/salud.json'):
        self.archivo = archivo
        try:
            with open(archivo, encoding='utf-8') as f:
                self.estado = json.load(f)
        except (IOError, ValueError):
            self.estado = {}

    def registrar(self, nombre, portal, avisos, error=None):
        """avisos: lista cruda devuelta por el scraper (ya enriquecida si correspondía)."""
        e = self.estado.setdefault(nombre, {'ceros_seguidos': 0})
        if avisos or 'portal' not in e:  # sin avisos no hay nombre legible: se conserva el anterior
            e['portal'] = portal
        e['avisos'] = len(avisos)
        e['ultima_corrida'] = _ahora()
        if avisos:
            e['ceros_seguidos'] = 0
            e['ultimo_ok'] = e['ultima_corrida']
            norm = [normalizar(a) for a in avisos]
            e['cobertura'] = {c: round(sum(1 for a in norm if a.get(c) is not None) / len(norm), 2)
                              for c in CAMPOS_COBERTURA}
        else:
            e['ceros_seguidos'] = e.get('ceros_seguidos', 0) + 1
        e['error'] = error

    def quitar_ajenos(self, nombres):
        """Olvida los scrapers que ya no existen (portales dados de baja)."""
        for n in set(self.estado) - set(nombres):
            del self.estado[n]

    def rotos_recien(self, umbral):
        """Scrapers que acaban de llegar a `umbral` corridas seguidas sin avisos
        (se alerta una sola vez, no en cada corrida posterior)."""
        return [(n, e) for n, e in self.estado.items() if e.get('ceros_seguidos') == umbral]

    def guardar(self):
        os.makedirs(os.path.dirname(self.archivo) or '.', exist_ok=True)
        with open(self.archivo, 'w', encoding='utf-8') as f:
            json.dump(self.estado, f, indent=1, ensure_ascii=False, sort_keys=True)

    def vencidos(self, dias, ahora=None):
        """Scrapers que no devuelven avisos hace más de `dias` días."""
        limite = (ahora or datetime.now(timezone.utc)) - timedelta(days=dias)
        return {n for n, e in self.estado.items()
                if e.get('ultimo_ok') and datetime.fromisoformat(e['ultimo_ok'].replace('Z', '+00:00')) < limite}

    def resumen_publico(self, nombres=None, dias=None):
        """Lo que se publica en docs/estado.json (sin errores internos). `nombres`: prefijo -> nombre
        legible (sale de la base, porque un scraper en 0 no informa el suyo)."""
        nombres, vencidos = nombres or {}, self.vencidos(dias) if dias else set()
        return {nombres.get(n) or e.get('portal', n): {'avisos': e.get('avisos', 0), 'ultimo_ok': e.get('ultimo_ok'),
                                                    'al_dia': n not in vencidos}
                for n, e in sorted(self.estado.items())}
