"""Corrida completa: scrapea, completa fichas, notifica lo nuevo, ubica y exporta el mapa.

    python main.py             # corrida normal (la que hace el workflow cada hora)
    python main.py --inicial   # registra todo sin notificar (primera carga o tras ampliar portales)
    python main.py --sin-telegram
"""
import argparse
import contextlib
import io
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

import requests

import config
from src.deduplicador import agrupar
from src.geocodificador import Geocodificador
from src.gestor_datos import GestorDatos
from src.normalizador import barrio_por_coordenadas, centroide_barrio, normalizar
from src.notificador import Notificador
from src.portales import construir_scrapers
from src.salud import Salud
from src.scrapers.base_scraper import BaseScraper

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')


def cumple_filtro_telegram(prop, filtro=config.FILTRO_TELEGRAM) -> bool:
    """Un dato faltante no descarta el aviso (mejor un mensaje de más que perder uno)."""
    p = normalizar(prop)
    if p.get('tipo') is not None and p['tipo'] not in filtro['tipos']:
        return False
    if p.get('dormitorios') is not None and p['dormitorios'] not in filtro['dormitorios']:
        return False
    if p.get('precio_num') is not None:
        if p['moneda'] == 'USD':
            return filtro['incluir_usd']
        if p['precio_num'] > filtro['precio_max_ars']:
            return False
    return True


class _UltimaRespuesta:
    """Recuerda la última respuesta HTTP mientras corre un scraper: si devuelve 0 avisos sin
    imprimir errores (p. ej. un 200 con una página anti-bots), explica qué recibió."""

    def __enter__(self):
        self.r, self._original = None, requests.Session.request
        yo = self

        def request(sesion, *a, **k):
            yo.r = yo._original(sesion, *a, **k)
            return yo.r
        requests.Session.request = request
        return self

    def __exit__(self, *_):
        requests.Session.request = self._original

    def resumen(self):
        if self.r is None:
            return 'sin respuestas HTTP'
        r, texto = self.r, self.r.text
        titulo = re.search(r'<title[^>]*>(.*?)</title>', texto, re.S | re.I)
        muestra = titulo.group(1) if titulo else texto[:300]
        return (f"0 avisos; última respuesta {r.status_code} {r.headers.get('content-type', '')}, "
                f"{len(texto) // 1024} KB ({r.url[:100]}): {' '.join(muestra.split())[:120]}")


class _Copia(io.TextIOBase):
    """Escribe en la salida real y además guarda las líneas que parecen errores."""

    def __init__(self, real):
        self.real, self.lineas = real, []

    def write(self, texto):
        self.real.write(texto)
        self.lineas += [l for l in texto.splitlines() if re.search(r'error|excep|bloque|\b[45]\d\d\b', l, re.I)]
        return len(texto)

    def errores(self):
        return ' | '.join(dict.fromkeys(self.lineas))[:500] or None


def avisos_externos(nombre, carpeta='data/externos', ahora=None):
    """Avisos que publicó la corrida local (herramientas/corrida_local.py) para un portal que
    bloquea a GitHub Actions; None si no hay o son más viejos que config.HORAS_AVISOS_EXTERNOS."""
    try:
        with open(os.path.join(carpeta, f'{nombre}.json'), encoding='utf-8') as f:
            datos = json.load(f)
        generado = datetime.fromisoformat(datos['generado'])
    except (IOError, ValueError, KeyError):
        return None
    horas = ((ahora or datetime.now(timezone.utc)) - generado).total_seconds() / 3600
    if horas > config.HORAS_AVISOS_EXTERNOS or not datos.get('avisos'):
        return None
    return datos['avisos'], horas


def enriquecer(scraper, props, gestor, presupuesto):
    """Visita la ficha de los avisos que todavía no la tienen, hasta agotar el presupuesto."""
    if type(scraper).enriquecer is BaseScraper.enriquecer:
        return [dict(p, enriquecido=True) for p in props]  # este portal no tiene nada que completar
    salida = []
    for p in props:
        if not p.get('enriquecido') and presupuesto[0] > 0 and gestor.necesita_ficha(p['id']):
            presupuesto[0] -= 1
            try:
                p = dict(scraper.enriquecer(dict(p)), enriquecido=True)
            except Exception as e:  # una ficha rota no debe frenar la corrida
                print(f"Error leyendo ficha {p['id']}: {e}")
            time.sleep(config.PAUSA_FICHAS_SEG)
        salida.append(p)
    return salida


def geocodificar_pendientes(gestor):
    geo = Geocodificador()
    hechas = 0
    for reg in gestor.activos():
        if reg.get('lat') is not None and reg.get('lng') is not None:
            reg['precision'] = reg.get('precision') or 'exacta'
        elif hechas < config.MAX_GEOCODIFICACIONES_POR_CORRIDA and reg.get('precision') != 'sin_ubicacion':
            hechas += 1
            ubicacion = geo.ubicar(reg.get('direccion'))  # solo calle y número: el barrio va por la tabla
            if ubicacion:
                reg['lat'], reg['lng'], reg['precision'] = ubicacion
            elif reg.get('barrio') and centroide_barrio(reg['barrio']):
                reg['lat'], reg['lng'] = centroide_barrio(reg['barrio'])
                reg['precision'] = 'barrio'
            else:
                reg['precision'] = 'sin_ubicacion'
        if reg.get('lat') is not None and not reg.get('barrio'):
            reg['barrio'] = barrio_por_coordenadas(reg['lat'], reg['lng'])
    geo.guardar()
    print(f"Geocodificadas {hechas} direcciones.")


def _prefijo(id_aviso):
    return id_aviso.split('_', 1)[0]


def exportar_mapa(gestor, salud, carpeta='docs'):
    # portales que no responden hace días: sus avisos pueden estar alquilados, no se muestran
    vencidos = salud.vencidos(config.DIAS_PORTAL_VENCIDO)
    ubicados = [dict(r) for r in gestor.activos()
                if r.get('precision') in ('exacta', 'barrio') and r.get('tipo') in ('departamento', 'casa')
                and _prefijo(r['id']) not in vencidos]
    # el más antiguo primero, para que el grupo conserve la fecha de la primera publicación
    ubicados.sort(key=lambda r: r.get('primera_vez', ''))
    salida = [{
        'id': g['id'],  # el del aviso más antiguo del grupo: estable entre corridas
        'titulo': g.get('titulo'), 'precio': g.get('precio'),
        'precio_num': g.get('precio_num'), 'moneda': g.get('moneda'),
        'tipo': g.get('tipo'), 'dormitorios': g.get('dormitorios'), 'barrio': g.get('barrio'),
        'direccion': g.get('direccion'), 'primera_vez': g.get('primera_vez'),
        'lat': round(g['lat'], 6), 'lng': round(g['lng'], 6), 'precision': g['precision'],
        'enlaces': g['enlaces'],
    } for g in agrupar(ubicados)]
    ahora = datetime.now(timezone.utc).isoformat(timespec='seconds')
    nombres = {_prefijo(r['id']): r['portal'] for r in gestor.propiedades.values() if r.get('portal')}
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, 'propiedades.json'), 'w', encoding='utf-8') as f:
        json.dump({'actualizado': ahora, 'propiedades': salida}, f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(carpeta, 'estado.json'), 'w', encoding='utf-8') as f:
        json.dump({'actualizado': ahora, 'avisos_activos': len(gestor.activos()), 'pines': len(salida),
                   'portales': salud.resumen_publico(nombres, config.DIAS_PORTAL_VENCIDO)},
                  f, ensure_ascii=False, indent=1)
    print(f"Mapa exportado: {len(salida)} pines ({len(gestor.activos())} avisos activos)."
          + (f" Ocultos por portal sin actualizar: {', '.join(sorted(vencidos))}." if vencidos else ''))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--inicial', action='store_true', help='registrar todo sin notificar')
    ap.add_argument('--sin-telegram', action='store_true', help='no enviar mensajes (pruebas)')
    ap.add_argument('--solo', nargs='+', metavar='NOMBRE',
                    help='correr solo estos scrapers (por nombre o prefijo, p. ej. benuzzi guastavino)')
    args = ap.parse_args()

    print("Iniciando búsqueda...")
    gestor = GestorDatos()
    salud = Salud()
    notificador = Notificador()
    silencioso = args.inicial or gestor.base_nueva
    if gestor.base_nueva and not args.inicial:
        print("Base nueva: esta corrida registra los avisos sin notificar.")

    presupuesto_fichas = [config.MAX_FICHAS_POR_CORRIDA]
    nuevos, ids_por_scraper = [], {}

    scrapers = construir_scrapers()
    if args.solo:
        pedidos = [n.upper() for n in args.solo]
        scrapers = [s for s in scrapers if any(s.nombre.startswith(p) for p in pedidos)]
    else:
        salud.quitar_ajenos({s.nombre for s in scrapers})
    for scraper in scrapers:
        # lo que imprime el scraper se guarda en data/salud.json: en CI es la única forma de
        # ver por qué un portal falló sin entrar a los logs de GitHub Actions
        salida = _Copia(sys.stdout)
        with contextlib.redirect_stdout(salida), _UltimaRespuesta() as http:
            try:
                props = scraper.scrapear()
            except Exception as e:  # los scrapers capturan sus errores, pero por las dudas
                print(f"Error inesperado en {scraper.nombre}: {type(e).__name__}: {e}")
                props = []
        error = salida.errores() or (None if props else http.resumen())
        externos = None if props else avisos_externos(scraper.nombre)
        if externos:  # el portal bloquea a GitHub: se usan los avisos de la corrida local
            props, horas = externos
            error = f"Sin respuesta desde GitHub; avisos de la corrida local de hace {horas:.0f} h ({error})"
            print(f"{scraper.nombre}: {len(props)} avisos de la corrida local (hace {horas:.0f} h)")
        props = enriquecer(scraper, props, gestor, presupuesto_fichas)
        salud.registrar(scraper.nombre, props[0]['portal'] if props else scraper.nombre, props, error=error)
        ids_por_scraper[scraper.nombre] = {p['id'] for p in props}
        for p in props:
            if gestor.es_nuevo(p['id']):
                nuevos.append(p)
            gestor.registrar(p)
        if not props:
            print(f"AVISO: {scraper.nombre} no devolvió resultados (¿portal caído o selectores rotos?)")

    gestor.dar_de_baja({k: v for k, v in ids_por_scraper.items() if v})
    purgados = gestor.purgar_inactivos()
    print(f"{len(nuevos)} avisos nuevos; {len(gestor.activos())} activos; {purgados} inactivos purgados; "
          f"{config.MAX_FICHAS_POR_CORRIDA - presupuesto_fichas[0]} fichas visitadas.")

    # Telegram personal: solo lo nuevo que cumple el filtro
    a_notificar = [p for p in nuevos if cumple_filtro_telegram(p)]
    if silencioso or args.sin_telegram:
        print(f"Sin notificar {len(a_notificar)} avisos que cumplen el filtro.")
    elif len(a_notificar) > config.MAX_NOTIFICACIONES_POR_CORRIDA:
        notificador.enviar_mensaje(
            f"Hay {len(a_notificar)} avisos nuevos que cumplen tu filtro (demasiados para mandar uno por uno; "
            f"puede ser un cambio en algún portal). Revisalos en el mapa.")
    else:
        for p in a_notificar:
            notificador.formatear_y_enviar(normalizar(p))
            print(f" > Notificación enviada: {p['titulo']}")

    # Alerta de scrapers rotos
    rotos = salud.rotos_recien(config.CORRIDAS_SIN_AVISOS_PARA_ALERTA)
    if rotos and not args.sin_telegram:
        nombres = ', '.join(e.get('portal', n) for n, e in rotos)
        notificador.enviar_mensaje(f"⚠️ Sin avisos en las últimas {config.CORRIDAS_SIN_AVISOS_PARA_ALERTA} "
                                   f"corridas: {nombres}. Revisar con herramientas/diagnostico.py")

    geocodificar_pendientes(gestor)
    gestor.guardar_cambios()
    salud.guardar()
    exportar_mapa(gestor, salud)
    print("Base de datos actualizada.")


if __name__ == "__main__":
    main()
