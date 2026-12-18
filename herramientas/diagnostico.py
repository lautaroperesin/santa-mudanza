"""Corre cada scraper sin notificar ni escribir la base y mide la calidad de los datos.

Uso:
    python -m herramientas.diagnostico                 # todos los portales
    python -m herramientas.diagnostico Argenprop Remax # solo los que contengan esos nombres
    python -m herramientas.diagnostico --grabar        # además guarda fixtures en tests/fixtures/
    python -m herramientas.diagnostico --json salida.json
"""
import argparse
import contextlib
import io
import json
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

from herramientas.grabador import Grabador
from src.normalizador import normalizar
from src.portales import construir_scrapers

CAMPOS = ('precio_num', 'dormitorios', 'tipo', 'direccion', 'barrio', 'lat')


def medir(scraper, grabar=False):
    nombre = scraper.nombre
    # al grabar fixtures: las primeras 5 respuestas (taxonomías + páginas) y una ficha (para testear enriquecer)
    ctx = Grabador(f'tests/fixtures/{nombre}', limite=5) if grabar else contextlib.nullcontext()
    salida = io.StringIO()
    t0 = time.time()
    with ctx as grabador, contextlib.redirect_stdout(salida):
        try:
            props = scraper.scrapear()
            if grabar and props:
                grabador.limite = None
                scraper.enriquecer(dict(props[0]))
        except Exception as e:  # los scrapers no deberían lanzar, pero por las dudas
            print(f"EXCEPCION: {e}")
            props = []
    props = [normalizar(p) for p in props]
    n = len(props)
    cobertura = {c: (sum(1 for p in props if p.get(c) not in (None, '')) / n if n else 0) for c in CAMPOS}
    errores = [l for l in salida.getvalue().splitlines() if 'error' in l.lower() or 'excep' in l.lower()]
    return {'scraper': nombre, 'avisos': n, 'segundos': round(time.time() - t0, 1),
            'cobertura': cobertura, 'errores': errores[:3], 'ids_repetidos': n - len({p['id'] for p in props})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('filtro', nargs='*')
    ap.add_argument('--grabar', action='store_true')
    ap.add_argument('--json')
    args = ap.parse_args()

    scrapers = [s for s in construir_scrapers()
                if not args.filtro or any(f.lower() in s.nombre.lower() for f in args.filtro)]
    resultados = []
    print(f"{'scraper':32} {'avisos':>6} {'seg':>5}  " + ' '.join(f'{c[:7]:>7}' for c in CAMPOS))
    for s in scrapers:
        r = medir(s, args.grabar)
        resultados.append(r)
        cob = ' '.join(f"{r['cobertura'][c]*100:6.0f}%" for c in CAMPOS)
        marca = '  <-- SIN AVISOS' if r['avisos'] == 0 else ''
        print(f"{r['scraper']:32} {r['avisos']:6} {r['segundos']:5}  {cob}{marca}")
        for e in r['errores']:
            print(f"    ! {e[:150]}")
        if r['ids_repetidos']:
            print(f"    ! {r['ids_repetidos']} IDs repetidos")
    total = sum(r['avisos'] for r in resultados)
    print(f"\nTotal: {total} avisos en {len(resultados)} portales; "
          f"{sum(1 for r in resultados if r['avisos'] == 0)} sin avisos.")
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(resultados, f, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
