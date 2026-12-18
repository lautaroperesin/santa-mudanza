"""Portales scrapeados: URL de búsqueda y clase de cada uno."""
from src.plataformas.listing import ListingScraper
from src.plataformas.tokko import TokkoScraper
from src.plataformas.wordpress_api import WordPressApiScraper
from src.scrapers.orcu import OrcuScraper
from src.scrapers.salas import SalasScraper
from src.scrapers.remax import RemaxScraper
from src.scrapers.bottai import BottaiScraper
from src.scrapers.menzella import MenzellaScraper
from src.scrapers.migone import MigoneScraper
from src.scrapers.argenprop import ArgenpropScraper
from src.scrapers.esquivel import EsquivelScraper
from src.scrapers.samar import SamarScraper
from src.scrapers.sauce import SauceScraper
from src.scrapers.penalva import PenalvaScraper
from src.scrapers.lenarduzzi import LenarduzziScraper
from src.scrapers.uretacortes import UretacortesScraper
from src.scrapers.apl import AplScraper
from src.scrapers.sarricchio import SarricchioScraper
from src.scrapers.santafe_propiedades import SantaFePropiedadesScraper

URL_MENZELLA = "https://www.menzellainmobiliaria.com.ar/?u=208&pag=propiedades&op=2&idtipo2=777&idciudad=2013&idbarrio=0&dorm=0&banios=0&moneda=1&desde=&hasta=&searcher_code="
# Sauce, Menzella y Lenarduzzi no respondían al reescribir los scrapers (dic. 2026): sus URLs
# se ampliaron (sin filtro de dormitorios) sin poder verificarlas.
URL_SAUCE = "https://www.sauce.com.ar/properties/?filter-contract=RENT&filter-property-type=24&filter-location="
URL_LENARDUZZI = "https://lenarduzzi.com.ar/half-map/?location=santa-fe&status=alquiler"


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
        TokkoScraper("https://www.pinomaglione.com.ar", "PINOMAGLIONE", "Pino Maglione"),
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
        MenzellaScraper(URL_MENZELLA),
        MigoneScraper(),
        ArgenpropScraper(),
        EsquivelScraper(),
        SamarScraper(),
        SauceScraper(URL_SAUCE),
        PenalvaScraper(),
        LenarduzziScraper(URL_LENARDUZZI),
        AplScraper(),
        SarricchioScraper(),
        UretacortesScraper(),
        SantaFePropiedadesScraper(),
    ]
