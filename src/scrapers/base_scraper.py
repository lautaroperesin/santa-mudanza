from abc import ABC, abstractmethod
from typing import List, Dict

class BaseScraper(ABC):
    """Clase abstracta que define cómo debe comportarse un scraper."""

    def __init__(self, url_base):
        self.url_base = url_base

    @property
    def nombre(self) -> str:
        """Identificador único del portal (= prefijo de sus IDs): ARGENPROP, CHRISTEN..."""
        return getattr(self, 'prefijo', None) or type(self).__name__.replace('Scraper', '').upper()

    @abstractmethod
    def scrapear(self) -> List[Dict]:
        """
        Debe devolver una lista de diccionarios con formato estandarizado:
        [
            {
                # Obligatorios (los usa el Notificador)
                'id': 'PORTAL_123',          # único, con prefijo del portal
                'titulo': 'Depto centro',
                'precio': '$ 500.000',       # texto tal cual lo muestra el portal
                'descripcion': 'San Jerónimo 3000',
                'link': 'https://...',
                'portal': 'Argenprop',

                # Opcionales (los usan el mapa y los filtros; si faltan, src/normalizador.py
                # los infiere del título/descripción o quedan vacíos)
                'direccion': 'San Jerónimo 3000',  # calle y número si se conoce
                'tipo': 'departamento',            # 'departamento' | 'casa'
                'dormitorios': 2,                  # 0 = monoambiente
                'ambientes': 3,                    # se usa si no hay dormitorios (ambientes - 1)
                'barrio': 'Centro',
                'lat': -31.63, 'lng': -60.70,      # solo si el portal las expone
            },
            ...
        ]
        """
        pass

    def enriquecer(self, prop: Dict) -> Dict:
        """Completa un aviso visitando su ficha (p. ej. coordenadas).

        main.py lo llama solo para avisos nuevos o sin ubicar, con un tope por
        corrida. Por defecto no hace nada; lo sobrescriben las plataformas cuya
        ficha trae datos que el listado no tiene.
        """
        return prop
