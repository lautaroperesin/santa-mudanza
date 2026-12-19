"""Configuración del bot y de la corrida horaria."""

# Avisos nuevos que se notifican por Telegram (bot personal). Un aviso al que le falta
# un dato (p. ej. sin dormitorios) se notifica igual, para no perder oportunidades.
FILTRO_TELEGRAM = {
    'tipos': {'departamento'},
    'dormitorios': {2},
    'precio_max_ars': 750_000,
    'incluir_usd': False,
}

# Si en una corrida aparecen más avisos nuevos que esto, se manda un solo resumen en
# vez de un mensaje por aviso (protege de un cambio de IDs en un portal).
MAX_NOTIFICACIONES_POR_CORRIDA = 25

# Fichas visitadas por corrida (coordenadas, precio, dormitorios) y pausa entre ellas.
MAX_FICHAS_POR_CORRIDA = 150
PAUSA_FICHAS_SEG = 1.0

# Nominatim permite 1 consulta/s: el resto queda para la próxima corrida.
MAX_GEOCODIFICACIONES_POR_CORRIDA = 150

# Corridas seguidas con 0 avisos antes de alertar que un scraper está roto.
CORRIDAS_SIN_AVISOS_PARA_ALERTA = 3

# Si un portal no devuelve avisos hace más de estos días, sus avisos dejan de mostrarse en el
# mapa (siguen en la base y vuelven cuando el portal responde): pueden estar ya alquilados.
DIAS_PORTAL_VENCIDO = 3

# Portales que bloquean las IPs de GitHub Actions: se corren desde una PC en Argentina
# (herramientas/corrida_local.py) y CI usa sus avisos si tienen menos de HORAS_AVISOS_EXTERNOS.
PORTALES_LOCALES = ['BENUZZI', 'GUASTAVINO', 'GIMENEZ', 'RAFFIN', 'WEIDMANN', 'ADMINYMANDATOS']
HORAS_AVISOS_EXTERNOS = 36
