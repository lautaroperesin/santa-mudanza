import json

from src.gestor_datos import GestorDatos


def _gestor(tmp_path, legacy=None):
    archivo_legacy = tmp_path / 'departamentos.json'
    if legacy is not None:
        archivo_legacy.write_text(json.dumps(legacy), encoding='utf-8')
    return GestorDatos(archivo=str(tmp_path / 'data' / 'propiedades.json'), archivo_legacy=str(archivo_legacy))


def _aviso(id_, **extra):
    return {'id': id_, 'portal': 'P', 'titulo': 'Depto', 'precio': '$ 500.000', 'link': 'https://x', **extra}


def test_migracion_desde_lista_de_ids(tmp_path):
    g = _gestor(tmp_path, ['ARGENPROP_1', 'BENUZZI_2'])
    assert g.base_nueva
    assert not g.es_nuevo('ARGENPROP_1')   # ya visto: no se vuelve a notificar
    assert g.activos() == []


def test_alta_y_persistencia(tmp_path):
    g = _gestor(tmp_path)
    g.registrar(_aviso('ARGENPROP_1', direccion='Mitre 3500'))
    g.guardar_cambios()
    g2 = _gestor(tmp_path)
    assert not g2.base_nueva
    assert g2.propiedades['ARGENPROP_1']['precio_num'] == 500000


def test_consultar_no_pisa_precio_de_la_ficha(tmp_path):
    g = _gestor(tmp_path)
    g.registrar(_aviso('ORCU_1', precio='$ 600,000', dormitorios=2, enriquecido=True))
    g.registrar(_aviso('ORCU_1', precio='Consultar', dormitorios=None))
    reg = g.propiedades['ORCU_1']
    assert reg['precio_num'] == 600000
    assert reg['dormitorios'] == 2
    assert not g.necesita_ficha('ORCU_1')


def test_precio_se_actualiza_si_cambia(tmp_path):
    g = _gestor(tmp_path)
    g.registrar(_aviso('A_1', precio='$ 500.000'))
    g.registrar(_aviso('A_1', precio='$ 550.000'))
    assert g.propiedades['A_1']['precio_num'] == 550000


def test_bajas_solo_de_portales_que_respondieron(tmp_path):
    g = _gestor(tmp_path)
    for i in ('ARGENPROP_1', 'ARGENPROP_2', 'BENUZZI_9'):
        g.registrar(_aviso(i))
    # Argenprop respondió sin el 2; Benuzzi no respondió (scraper roto): no se toca
    g.dar_de_baja({'ARGENPROP': {'ARGENPROP_1'}})
    activos = {r['id'] for r in g.activos()}
    assert activos == {'ARGENPROP_1', 'BENUZZI_9'}


def test_purga_de_inactivos_viejos(tmp_path):
    g = _gestor(tmp_path)
    g.registrar(_aviso('A_1'))
    g.propiedades['A_1'].update(activo=False, ultima_vez='2020-01-01T00:00:00Z')
    g.registrar(_aviso('A_2'))
    assert g.purgar_inactivos() == 1
    assert set(g.propiedades) == {'A_2'}


def test_coordenadas_del_portal_reemplazan_centroide_de_barrio(tmp_path):
    g = _gestor(tmp_path)
    g.registrar({'id': 'X_1', 'titulo': 't', 'precio': '$ 1', 'link': 'l', 'portal': 'X'})
    reg = g.propiedades['X_1']
    reg['lat'], reg['lng'], reg['precision'] = -31.6, -60.7, 'barrio'
    g.registrar({'id': 'X_1', 'titulo': 't', 'precio': '$ 1', 'link': 'l', 'portal': 'X', 'lat': -31.64, 'lng': -60.71})
    assert (reg['lat'], reg['lng'], reg['precision']) == (-31.64, -60.71, 'exacta')


def test_avisos_de_portales_dados_de_baja_pasan_a_inactivos(tmp_path):
    g = _gestor(tmp_path)
    g.registrar(_aviso('VIVO_1'))
    g.registrar(_aviso('MUERTO_1'))
    assert g.desactivar_ajenos({'VIVO'}) == 1
    assert g.propiedades['VIVO_1']['activo'] and not g.propiedades['MUERTO_1']['activo']
