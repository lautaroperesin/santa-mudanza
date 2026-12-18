"""Portales scrapeados: URL de búsqueda y clase de cada uno."""
from src.plataformas.listing import ListingScraper
from src.plataformas.tokko import TokkoScraper
from src.plataformas.wordpress_api import WordPressApiScraper
from src.scrapers.orcu import OrcuScraper
from src.scrapers.salas import SalasScraper
from src.scrapers.remax import RemaxScraper
from src.scrapers.bottai import BottaiScraper
from src.scrapers.migone import MigoneScraper
from src.scrapers.argenprop import ArgenpropScraper
from src.scrapers.esquivel import EsquivelScraper
from src.scrapers.samar import SamarScraper
from src.scrapers.penalva import PenalvaScraper
from src.scrapers.uretacortes import UretacortesScraper
from src.scrapers.apl import AplScraper
from src.scrapers.sarricchio import SarricchioScraper
from src.scrapers.santafe_propiedades import SantaFePropiedadesScraper



# Localidades vecinas que Benuzzi mezcla con los barrios en su taxonomía de "ciudad"
OTRAS_LOCALIDADES_BENUZZI = ['arroyo-leyes', 'monte-vera', 'rafaela', 'recreo', 'rincon', 'desvio-arijon',
                             'santo-tome', 'sauce-viejo', 'colastine', 'colastine-norte', 'san-jose-del-rincon']


def construir_scrapers():
    """Prefijos de ID y nombres de portal: no cambiarlos, la base histórica depende de ellos."""
    return [
        # WordPress (API REST)
        WordPressApiScraper("https://benuzzi.com", "BENUZZI", "Benuzzi", id_desde='cod_slug',
                            excluir_ciudades=OTRAS_LOCALIDADES_BENUZZI),
        WordPressApiScraper("https://guastavinoeimbert.com.ar", "GUASTAVINO", "Guastavino",
                            direccion_desde='titulo', ciudades=['santa-fe']),
        WordPressApiScraper("https://tavernainmobiliaria.com.ar", "TAVERNA", "Taverna",
                            tema='houzez', ciudades=['santa-fe']),
        # Tokko Broker
        TokkoScraper("https://www.christen.com.ar", "CHRISTEN", "Christen Inmobiliaria"),
        TokkoScraper("https://www.royoinmobiliaria.com.ar", "ROYO", "Royo Inmobiliaria"),
        TokkoScraper("https://www.alicandro.com.ar", "ALICANDRO", "Alicandro Inmobiliaria"),
        TokkoScraper("https://www.cofasainmobiliaria.com.ar", "COFASA", "Cofasa Inmobiliaria"),
        TokkoScraper("https://www.conceptonegociosinmobiliarios.com.ar", "CONCEPTO", "Concepto Inmobiliaria"),
        # Plataforma /listing
        ListingScraper("https://www.gimenezinmobiliaria.com.ar", "GIMENEZ", "Gimenez Inmobiliaria", 508),
        ListingScraper("https://www.raffininmobiliaria.com.ar", "RAFFIN", "Raffin Inmobiliaria", 1137),
        ListingScraper("https://inmobiliariaweidmann.com.ar", "WEIDMANN", "Weidmann Inmobiliaria", 416),
        ListingScraper("https://administracionesymandatos.com.ar", "ADMINYMANDATOS",
                       "Administraciones y Mandatos", 1566),
        # Scrapers propios (HTML)
        OrcuScraper(),
        SalasScraper(),
        RemaxScraper(),
        BottaiScraper(),
        MigoneScraper(),
        ArgenpropScraper(),
        EsquivelScraper(),
        SamarScraper(),
        # Sauce: rest_base "Propiedades"; el ID histórico es el "propNNN" del link
        WordPressApiScraper("https://sauce.com.ar", "SAUCE", "Sauce", tema='houzez', ruta='Propiedades',
                            id_desde='prop_slug', ciudades=['santa-fe-ciudad-de-argentina']),
        PenalvaScraper(),
        # Lenarduzzi: detrás de Cloudflare, que rechaza clientes que no son navegadores (520). Si
        # sigue fallando, se ve en data/salud.json; no se intenta evadir la protección.
        WordPressApiScraper("https://lenarduzzi.com.ar", "LENARDUZZI", "Lenarduzzi", tema='houzez',
                            ciudades=['santa-fe']),
        AplScraper(),
        SarricchioScraper(),
        UretacortesScraper(),
        SantaFePropiedadesScraper(),
    ]
