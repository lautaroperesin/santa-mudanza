import json
import os
from datetime import datetime, timedelta, timezone

from .normalizador import normalizar

# Se actualizan en cada corrida (pueden cambiar en el portal)
CAMPOS_VARIABLES = ('portal', 'titulo', 'descripcion', 'link')
# Solo se completan si faltan: pueden venir de la ficha (enriquecer) y el listado no
# siempre los trae, así que una corrida posterior no debe borrarlos ni pisarlos
CAMPOS_ESTABLES = ('direccion', 'barrio', 'tipo', 'dormitorios', 'lat', 'lng')

# Los registros inactivos más viejos que esto se borran (no vuelven a notificarse
# porque el portal ya no los publica; si reaparecen, cuentan como nuevos).
DIAS_RETENCION_INACTIVOS = 90


def _ahora() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class GestorDatos:
    """Guarda un registro por aviso en data/propiedades.json.

    Si existe el viejo departamentos.json (lista de IDs vistos) y todavía no
    hay base nueva, se migra: esos IDs quedan como inactivos para no volver a
    notificarlos.
    """

    def __init__(self, archivo='data/propiedades.json', archivo_legacy='departamentos.json'):
        self.archivo = archivo
        # True si todavía no existía la base nueva: la primera corrida no debe notificar
        self.base_nueva = not os.path.exists(archivo)
        self.propiedades = self._cargar(archivo_legacy)

    def _cargar(self, archivo_legacy) -> dict:
        if os.path.exists(self.archivo):
            try:
                with open(self.archivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}

        if os.path.exists(archivo_legacy):
            try:
                with open(archivo_legacy, 'r', encoding='utf-8') as f:
                    ids = json.load(f)
                ahora = _ahora()
                return {i: {'id': i, 'activo': False, 'primera_vez': ahora, 'ultima_vez': ahora}
                        for i in ids}
            except (json.JSONDecodeError, IOError):
                pass
        return {}

    def es_nuevo(self, id_propiedad: str) -> bool:
        """True si el ID nunca se vio (los dados de baja no cuentan como nuevos)."""
        return id_propiedad not in self.propiedades

    def registrar(self, prop: dict):
        """Crea o actualiza el registro de un aviso y lo marca como activo."""
        ahora = _ahora()
        prop = normalizar(prop)
        reg = self.propiedades.setdefault(prop['id'], {'id': prop['id'], 'primera_vez': ahora})
        for campo in CAMPOS_VARIABLES:
            if prop.get(campo) is not None:
                reg[campo] = prop[campo]
        # El precio se actualiza solo si llega un monto: "Consultar" en el listado no
        # debe borrar el precio que se obtuvo de la ficha
        if prop.get('precio_num') is not None or 'precio' not in reg:
            reg['precio'], reg['precio_num'], reg['moneda'] = prop.get('precio'), prop.get('precio_num'), prop.get('moneda')
        if prop.get('lat') is not None and (reg.get('lat') is None or reg.get('precision') in ('barrio', 'sin_ubicacion')):
            # las coordenadas del portal mandan sobre el centroide de barrio que se puso a falta de dirección
            reg['lat'], reg['lng'], reg['precision'] = prop['lat'], prop['lng'], 'exacta'
        for campo in CAMPOS_ESTABLES:
            if reg.get(campo) is None and prop.get(campo) is not None:
                reg[campo] = prop[campo]
        if prop.get('enriquecido'):
            reg['enriquecido'] = True
        reg['ultima_vez'] = ahora
        reg['activo'] = True

    def necesita_ficha(self, id_propiedad: str) -> bool:
        """True si el aviso es nuevo o todavía no se le visitó la ficha."""
        return not self.propiedades.get(id_propiedad, {}).get('enriquecido')

    def dar_de_baja(self, portal_ids_vistos: dict):
        """Marca inactivos los avisos que ya no aparecen en su portal.

        portal_ids_vistos: {'Argenprop': {ids...}, ...}. Solo se procesan los
        portales que devolvieron al menos un aviso, para que un scraper roto
        (0 resultados) no dé de baja todo su catálogo.
        """
        prefijos = {}
        for ids in portal_ids_vistos.values():
            for i in ids:
                prefijos[i.split('_', 1)[0]] = None
        for reg in self.propiedades.values():
            if not reg.get('activo'):
                continue
            prefijo = reg['id'].split('_', 1)[0]
            if prefijo not in prefijos:
                continue
            if not any(reg['id'] in ids for ids in portal_ids_vistos.values()):
                reg['activo'] = False

    def desactivar_ajenos(self, prefijos) -> int:
        """Marca inactivos los avisos de portales que ya no están en la lista de scrapers (dados de
        baja): ningún scraper los va a volver a ver, así que dar_de_baja nunca los alcanzaría."""
        n = 0
        for reg in self.propiedades.values():
            if reg.get('activo') and reg['id'].split('_', 1)[0] not in prefijos:
                reg['activo'] = False
                n += 1
        return n

    def purgar_inactivos(self, dias=DIAS_RETENCION_INACTIVOS):
        limite = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime('%Y-%m-%dT%H:%M:%SZ')
        viejos = [i for i, r in self.propiedades.items()
                  if not r.get('activo') and r.get('ultima_vez', '') < limite]
        for i in viejos:
            del self.propiedades[i]
        return len(viejos)

    def activos(self) -> list:
        return [r for r in self.propiedades.values() if r.get('activo')]

    def guardar_cambios(self):
        os.makedirs(os.path.dirname(self.archivo) or '.', exist_ok=True)
        with open(self.archivo, 'w', encoding='utf-8') as f:
            json.dump(self.propiedades, f, indent=1, ensure_ascii=False, sort_keys=True)
