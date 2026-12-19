"""Corre desde una IP argentina (una PC en casa) los portales que bloquean a GitHub Actions y
publica lo que encontró en data/externos/<NOMBRE>.json. La corrida de CI usa esos avisos cuando
el portal no le responde (ver main.py:avisos_externos).

Solo escribe en data/externos/, que el workflow nunca toca: no hay conflictos de git.

    python -m herramientas.corrida_local              # portales de config.PORTALES_LOCALES, commit y push
    python -m herramientas.corrida_local benuzzi      # solo algunos
    python -m herramientas.corrida_local --sin-push   # solo genera los archivos

En Windows se programa con el Programador de tareas (ver CLAUDE.md).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import config  # noqa: E402
from src.portales import construir_scrapers  # noqa: E402
from src.scrapers.base_scraper import BaseScraper  # noqa: E402

CARPETA = os.path.join(RAIZ, 'data', 'externos')


def git(*args):
    return subprocess.run(['git', *args], cwd=RAIZ, capture_output=True, text=True, encoding='utf-8')


def generar(nombres):
    pedidos = [n.upper() for n in nombres]
    scrapers = [s for s in construir_scrapers() if any(s.nombre.startswith(p) for p in pedidos)]
    os.makedirs(CARPETA, exist_ok=True)
    generados = []
    for scraper in scrapers:
        try:
            avisos = scraper.scrapear()
        except Exception as e:
            print(f"Error en {scraper.nombre}: {e}")
            continue
        if not avisos:
            print(f"{scraper.nombre}: sin avisos, no se publica nada (CI conserva el archivo anterior)")
            continue
        if type(scraper).enriquecer is not BaseScraper.enriquecer:
            completos = []
            for a in avisos:
                try:
                    a = scraper.enriquecer(dict(a))
                except Exception as e:
                    print(f"Error leyendo ficha {a['id']}: {e}")
                completos.append(a)
                time.sleep(config.PAUSA_FICHAS_SEG)
            avisos = completos
        with open(os.path.join(CARPETA, f'{scraper.nombre}.json'), 'w', encoding='utf-8') as f:
            json.dump({'generado': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                       'avisos': [dict(a, enriquecido=True) for a in avisos]},
                      f, ensure_ascii=False, indent=1)
        print(f"{scraper.nombre}: {len(avisos)} avisos")
        generados.append(scraper.nombre)
    return generados


def publicar(generados):
    git('add', 'data/externos')
    if git('diff', '--staged', '--quiet').returncode == 0:
        print('Sin cambios para publicar.')
        return True
    git('commit', '-m', f"Local: avisos de {', '.join(generados)}")
    for _ in range(3):  # el workflow pudo pushear mientras tanto
        rebase = git('pull', '--rebase', '--autostash', 'origin', 'main')
        if rebase.returncode != 0:
            git('rebase', '--abort')
            print(f"No se pudo actualizar desde origin: {rebase.stderr.strip()}")
            return False
        if git('push', 'origin', 'HEAD:main').returncode == 0:
            print('Publicado.')
            return True
        time.sleep(10)
    print('No se pudo pushear (se reintenta en la próxima corrida).')
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('portales', nargs='*', help='nombres o prefijos (por defecto config.PORTALES_LOCALES)')
    ap.add_argument('--sin-push', action='store_true', help='no commitear ni pushear')
    args = ap.parse_args()
    if not args.sin_push:
        git('pull', '--rebase', '--autostash', 'origin', 'main')
    generados = generar(args.portales or config.PORTALES_LOCALES)
    if generados and not args.sin_push:
        sys.exit(0 if publicar(generados) else 1)


if __name__ == '__main__':
    main()
