"""Portales scrapeados: URL de búsqueda y clase de cada uno."""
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



def construir_scrapers():
    """Prefijos de ID y nombres de portal: no cambiarlos, la base histórica depende de ellos."""
    return [
        # WordPress (API REST)
        WordPressApiScraper("https://tavernainmobiliaria.com.ar", "TAVERNA", "Taverna",
                            tema='houzez', ciudades=['santa-fe']),
        # Tokko Broker
        TokkoScraper("https://www.christen.com.ar", "CHRISTEN", "Christen Inmobiliaria"),
        TokkoScraper("https://www.royoinmobiliaria.com.ar", "ROYO", "Royo Inmobiliaria"),
        TokkoScraper("https://www.alicandro.com.ar", "ALICANDRO", "Alicandro Inmobiliaria"),
        TokkoScraper("https://www.cofasainmobiliaria.com.ar", "COFASA", "Cofasa Inmobiliaria"),
        TokkoScraper("https://www.conceptonegociosinmobiliarios.com.ar", "CONCEPTO", "Concepto Inmobiliaria"),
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
