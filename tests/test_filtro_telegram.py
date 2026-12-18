from main import cumple_filtro_telegram

FILTRO = {'tipos': {'departamento'}, 'dormitorios': {2}, 'precio_max_ars': 750_000, 'incluir_usd': False}


def _f(**p):
    return cumple_filtro_telegram({'id': 'X_1', 'titulo': 'Aviso', **p}, FILTRO)


def test_cumple():
    assert _f(tipo='departamento', dormitorios=2, precio='$ 700.000')


def test_no_cumple():
    assert not _f(tipo='casa', dormitorios=2, precio='$ 700.000')
    assert not _f(tipo='departamento', dormitorios=1, precio='$ 700.000')
    assert not _f(tipo='departamento', dormitorios=2, precio='$ 800.000')
    assert not _f(tipo='departamento', dormitorios=2, precio='USD 700')


def test_dato_faltante_se_notifica_igual():
    assert _f(titulo='Departamento', precio='Consultar')
