from src.deduplicador import agrupar, clave_direccion


def _p(id_, portal, direccion, precio, precision='exacta'):
    return {'id': id_, 'portal': portal, 'link': f'https://x/{id_}', 'direccion': direccion,
            'precio': precio, 'precision': precision}


def test_clave_direccion():
    assert clave_direccion('San Jerónimo 3000, piso 2') == 'san jeronimo 3000'
    assert clave_direccion('Centro') is None  # sin altura no se usa para agrupar


def test_agrupa_misma_direccion_y_precio_parecido():
    grupos = agrupar([_p('A_1', 'Argenprop', 'San Jerónimo 3000', '$ 700.000'),
                      _p('B_1', 'Benuzzi', 'San Jeronimo 3000 Piso 4', '$ 710.000')])
    assert len(grupos) == 1
    assert [e['portal'] for e in grupos[0]['enlaces']] == ['Argenprop', 'Benuzzi']


def test_no_agrupa_precio_distinto_moneda_distinta_o_ubicacion_aproximada():
    assert len(agrupar([_p('A_1', 'A', 'Mitre 3500', '$ 700.000'), _p('B_1', 'B', 'Mitre 3500', '$ 900.000')])) == 2
    assert len(agrupar([_p('A_1', 'A', 'Mitre 3500', '$ 700'), _p('B_1', 'B', 'Mitre 3500', 'USD 700')])) == 2
    assert len(agrupar([_p('A_1', 'A', 'Mitre 3500', '$ 700.000', 'barrio'),
                        _p('B_1', 'B', 'Mitre 3500', '$ 700.000', 'barrio')])) == 2


def test_no_agrupa_dos_avisos_del_mismo_portal():
    grupos = agrupar([_p('B_1', 'Benuzzi', 'Bv. Galvez 1362 Piso 2', '$ 750.000'),
                      _p('B_2', 'Benuzzi', 'Bv. Galvez 1362 Piso 6', '$ 750.000')])
    assert len(grupos) == 2
