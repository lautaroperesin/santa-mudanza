import pytest

from src.normalizador import (barrio_canonico, barrio_en_texto, coordenadas_validas, inferir_dormitorios,
                              inferir_tipo, moneda, normalizar, precio_numerico)


@pytest.mark.parametrize('texto, esperado', [
    ('$ 700.000 + $ 90.000 expensas', 700000),   # el primer monto, no la suma de dígitos
    ('$ 600,000', 600000),                       # coma de miles (Salas)
    ('$680.000CAP7645956', 680000),               # código pegado (Tokko)
    ('$ 75000,00', 75000),
    ('USD 1.200', 1200),
    ('Consultar', None),
    ('2 dormitorios', None),                     # números chicos no son precio
    (550000, 550000),
])
def test_precio_numerico(texto, esperado):
    assert precio_numerico(texto) == esperado


def test_moneda():
    assert moneda('USD 500') == 'USD'
    assert moneda('U$S 500') == 'USD'
    assert moneda('$ 500.000') == 'ARS'


@pytest.mark.parametrize('texto, esperado', [
    ('depto 2 dormitorios', 2), ('dos dormitorios', 2), ('monoambiente', 0),
    ('3 ambientes', 2), ('1 dorm.', 1), ('departamento luminoso', None),
])
def test_inferir_dormitorios(texto, esperado):
    assert inferir_dormitorios(texto) == esperado


@pytest.mark.parametrize('texto, esperado', [
    ('casa con patio', 'casa'), ('duplex en barrio norte', 'casa'), ('depto centrico', 'departamento'),
    ('monoambiente', 'departamento'), ('local comercial', None),
])
def test_inferir_tipo(texto, esperado):
    assert inferir_tipo(texto) == esperado


def test_barrios():
    assert barrio_canonico('Candioti Sur') == 'Candioti Sud'
    assert barrio_canonico('Barrio Centro') == 'Centro'
    assert barrio_canonico('Inexistente') is None
    assert barrio_en_texto('lindo depto en barrio candioti sur') == 'Candioti Sud'
    # "San Martín" es barrio y calle: sin la palabra "barrio" no se asigna
    assert barrio_en_texto('san martin 1878') is None


def test_coordenadas_fuera_de_santa_fe_se_descartan():
    assert coordenadas_validas(-31.63, -60.70)
    assert not coordenadas_validas(25.68, -80.43)         # demo del tema Houzez (Miami)
    p = normalizar({'id': 'X_1', 'titulo': 'Depto', 'precio': '$ 1', 'lat': '25.6', 'lng': '-80.4'})
    assert p['lat'] is None and p['lng'] is None


def test_normalizar_respeta_datos_del_scraper():
    p = normalizar({'id': 'X_1', 'titulo': 'Casa 3 dormitorios', 'precio': '$ 900.000',
                    'tipo': 'departamento', 'dormitorios': '2', 'lat': -31.63, 'lng': -60.70})
    assert p['tipo'] == 'departamento'
    assert p['dormitorios'] == 2
    assert p['precio_num'] == 900000 and p['moneda'] == 'ARS'
    assert p['barrio']  # asignado por coordenadas


def test_ambientes_a_dormitorios():
    assert normalizar({'id': 'X_1', 'titulo': 'Depto', 'precio': '', 'ambientes': 3})['dormitorios'] == 2
