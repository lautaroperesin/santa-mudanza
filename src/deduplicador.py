import re

from .normalizador import moneda, precio_numerico  # noqa: F401 (reexportados)


def clave_direccion(direccion) -> str | None:
    """Normaliza 'San Jerónimo 3000, piso 2' -> 'san jeronimo 3000'. Requiere número."""
    from .geocodificador import limpiar_direccion
    calle = limpiar_direccion(direccion).lower()
    for a, b in zip('áéíóúñ', 'aeioun'):
        calle = calle.replace(a, b)
    calle = re.sub(r'[^a-z0-9 ]', '', calle)
    calle = re.sub(r'\s+', ' ', calle).strip()
    return calle if re.search(r'\d', calle) else None


def agrupar(propiedades: list, tolerancia_precio: float = 0.05) -> list:
    """Une avisos de distintos portales con misma dirección exacta y precio parecido.

    Devuelve una lista de grupos: cada uno es la primera propiedad con una
    clave 'enlaces' [{'portal','link'}] con todos los avisos equivalentes.
    Los avisos sin dirección exacta nunca se fusionan (es más seguro mostrar
    un duplicado que ocultar un departamento distinto).
    """
    grupos = []
    por_clave = {}
    for p in propiedades:
        enlace = {'portal': p.get('portal'), 'link': p.get('link')}
        clave = clave_direccion(p.get('direccion')) if p.get('precision') == 'exacta' else None
        precio = precio_numerico(p.get('precio'))

        destino = None
        if clave:
            for g in por_clave.get(clave, []):
                # dos avisos del mismo portal son dos unidades distintas (p. ej. pisos del mismo edificio)
                if any(e['portal'] == enlace['portal'] for e in g['enlaces']):
                    continue
                gp = precio_numerico(g.get('precio'))
                if moneda(g.get('precio')) == moneda(p.get('precio')) and (
                        gp is None or precio is None or abs(gp - precio) <= tolerancia_precio * gp):
                    destino = g
                    break

        if destino:
            if enlace not in destino['enlaces']:
                destino['enlaces'].append(enlace)
        else:
            g = dict(p)
            g['enlaces'] = [enlace]
            grupos.append(g)
            if clave:
                por_clave.setdefault(clave, []).append(g)
    return grupos
