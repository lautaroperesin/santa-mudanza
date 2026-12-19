# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

Santa Mudanza: scraper de ~21 inmobiliarias y portales de Santa Fe capital (Argentina) que junta departamentos y casas en alquiler, los publica en un mapa web (app en `web/`, desplegada en Vercel con cada push que toca `web/`; lee `docs/propiedades.json` del repo) y avisa por Telegram (bot personal) los nuevos que cumplen un filtro. Código, comentarios y mensajes en español.

## Comandos

```powershell
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                                  # tests offline (fixtures grabadas, sin red)
python -m pytest tests/test_scrapers.py -k ARGENPROP
python -m herramientas.diagnostico                # corre todos los scrapers contra los sitios reales y mide cobertura
python -m herramientas.diagnostico remax tokko    # solo algunos (por nombre/prefijo)
python -m herramientas.diagnostico --grabar       # regenera tests/fixtures/ (primeras 5 respuestas + 1 ficha por portal)
python main.py --inicial --sin-telegram           # corrida completa sin notificar
python main.py --solo benuzzi guastavino --sin-telegram  # solo algunos scrapers (no olvida a los demás en salud)
python -m http.server -d docs                     # ver el mapa en http://localhost:8000
python -m herramientas.generar_barrios            # regenera data/barrios.json desde OpenStreetMap (a mano, rara vez)
python -m herramientas.generar_imagenes           # regenera web/public/og.png e íconos (requiere pillow)
```

`python main.py` a secas notifica por Telegram y escribe `data/` y `docs/`: para probar usar `--sin-telegram` y una copia de `data/`. Requiere `.env` con `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID` (en CI vienen de GitHub Secrets).

## Arquitectura

Flujo de `main.py` (corre en `.github/workflows/scraper_cron.yml`, que luego commitea `data/` y `docs/`). El disparo principal es externo: un cron de cron-job.org llama cada 4 horas a la API `workflow_dispatch` con un token fine-grained (Actions: write) del dueño; el `schedule` del workflow (cada 6 h, minuto 37) es solo respaldo, porque GitHub demora o descarta los cron programados. El paso de guardar reintenta el push con `-X theirs` (dos corridas solapadas no deben dejar una sin guardar):

1. `src/portales.py:construir_scrapers()` lista todos los portales. Cada scraper devuelve dicts con `id`, `titulo`, `precio`, `descripcion`, `link`, `portal` (los usa el Notificador) y opcionalmente `direccion`, `barrio`, `tipo`, `dormitorios`, `ambientes`, `lat`, `lng` (contrato en `src/scrapers/base_scraper.py`).
2. `enriquecer()`: para avisos que aún no tienen la ficha visitada (`GestorDatos.necesita_ficha`), algunos scrapers piden la ficha para sacar coordenadas/precio/dormitorios. Hay un tope por corrida (`config.py`); lo que no entra se completa en corridas siguientes.
3. `src/gestor_datos.py` guarda un registro por aviso en `data/propiedades.json`. `registrar()` normaliza (ver abajo); `precio` se actualiza solo si llega un monto (un "Consultar" del listado no pisa el precio de la ficha); `tipo/dormitorios/barrio/lat/lng` solo se completan si faltan. `dar_de_baja()` marca inactivo lo que desapareció de su portal, **solo para portales que devolvieron algo** (un scraper roto no da de baja todo). Inactivos de más de 90 días se purgan.
4. Telegram: solo avisos nuevos que cumplen `config.FILTRO_TELEGRAM` (un dato faltante no descarta). Si la base es nueva o se pasa `--inicial`, no se notifica nada; si hay más de `MAX_NOTIFICACIONES_POR_CORRIDA`, se manda un resumen.
5. `src/salud.py` (`data/salud.json`): alerta por Telegram cuando un scraper llega a N corridas seguidas sin avisos. Guarda en `error` las líneas de error que imprimió cada scraper en la última corrida o, si devolvió 0 sin errores, un resumen de la última respuesta HTTP (status, tipo, tamaño, `<title>`: delata páginas anti-bots). Los logs de Actions piden permisos de admin; este archivo es público y el workflow también lo vuelca en el resumen del job.
6. `geocodificar_pendientes`: Nominatim con caché (`data/geocache.json`, `src/geocodificador.py`) para avisos sin coordenadas; si falla, centroide del barrio (`precision='barrio'`).
7. `exportar_mapa`: `src/deduplicador.py` agrupa el mismo inmueble publicado en varios portales (misma dirección exacta + precio ±5%) y escribe `docs/propiedades.json` y `docs/estado.json`. Los avisos de un portal que no devuelve nada hace más de `config.DIAS_PORTAL_VENCIDO` días no se exportan (pueden estar alquilados; siguen en la base y vuelven cuando el portal responde) y `estado.json` lo marca con `al_dia: false`. `docs/index.html` filtra todo en el navegador.

`src/normalizador.py` es la única fuente de verdad de los campos filtrables (`precio_num`, `moneda`, `tipo`, `dormitorios`, `barrio`): lo que trae el scraper tiene prioridad sobre lo inferido del texto. Los barrios canónicos son los de `data/barrios.json` (OSM) más `ALIAS_EXTRA`. El barrio **no** se busca suelto en el texto (muchos barrios se llaman como calles: San Martín, Alberdi), solo como "barrio X"/"B° X", por el campo del portal o por coordenadas. Coordenadas fuera de la caja de Santa Fe se descartan (p. ej. datos demo de temas de WordPress).

## Scrapers

Agrupados por plataforma en `src/plataformas/` (una clase configurable por plataforma):
- `wordpress_api.py`: temas RealHomes/Houzez vía `/wp-json/wp/v2/<ruta>` (Taverna, Sauce, Lenarduzzi). La ruta suele ser `properties`, pero Sauce usa `Propiedades`: verla en `/wp-json/wp/v2/types`.
- `tokko.py`: sitios Tokko Broker (`/Buscar?operation=2`, paginación `&p=N`); el aviso se ancla en el enlace `/p/<id>-...` porque conviven dos plantillas HTML. Descarta otras localidades leyendo "en Alquiler en <barrio>, <ciudad>".
- `comun.py`: `get`, `recorrer_paginas` (pagina hasta que no hay IDs nuevos), extracción de coordenadas/JSON-LD/JSON de Next.js.

El resto son scrapers propios en `src/scrapers/`, casi todos sobre `recorrer_paginas`.

**Los prefijos de ID (`ARGENPROP_`, `CHRISTEN_`, `SFPROP_`...) no se cambian**: la base histórica depende de ellos y un cambio re-notifica todo el catálogo. `BaseScraper.nombre` es el prefijo y sirve de clave en salud, diagnóstico y fixtures.

**IPs de GitHub Actions**: algunos sitios bloquean los rangos de Azure (cada corrida cae en otra IP: unos fallan de forma intermitente, como Argenprop o Remax, y otros siempre). Las peticiones pasan por `comun.pedir` (reintentos ante 429/5xx/timeouts, `esperas_429` para límites estrictos). Se eliminaron (dic. 2026) por bloqueo de IP, confirmado con un sondeo desde Actions: Gimenez, Raffin, Weidmann y Administraciones y Mandatos (plataforma /listing; el servidor no acepta conexiones ni por http) y Benuzzi y Guastavino (429 desde el tercer pedido, aun con 20 s de pausa y esperas de 110 s: bloqueo por IP, no por ritmo). Sumaban ~20 % de los pines; funcionan desde una IP argentina, pero se decidió no depender de hardware propio. Pedirles un feed sería la vía limpia para recuperarlos. `GestorDatos.desactivar_ajenos` inactiva los avisos de portales que ya no están en `construir_scrapers()`: sin eso quedarían activos para siempre.

Conocido (dic. 2026): Lenarduzzi está detrás de Cloudflare y le responde 520 a clientes que no son navegadores (no se intenta evadirlo); Remax devuelve 202/403 fuera de GitHub Actions; Argenprop bloquea las fichas (solo se usa el listado); Migone carga la ficha por JS desde `xintelapi.com.ar` y el scraper consulta esa API con la clave pública que trae la página. Menzella y Pino Maglione se dieron de baja (sitios caídos).

## Agregar un portal

1. Si es de una plataforma conocida, agregar una instancia en `src/portales.py`. Si no, crear `src/scrapers/<portal>.py` (subclase de `BaseScraper`, preferentemente con `recorrer_paginas`; implementar `enriquecer` si la ficha trae coordenadas) y sumarlo a `construir_scrapers()`.
2. Preferir datos estructurados (API de WordPress, JSON embebido, JSON-LD) a selectores CSS.
3. `python -m herramientas.diagnostico <nombre> --grabar` y `python -m pytest`.
4. La primera corrida con un portal nuevo notifica todo su catálogo si cumple el filtro: correr `main.py --inicial` o aceptar el resumen.
