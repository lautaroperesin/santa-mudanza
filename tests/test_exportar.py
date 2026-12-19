import json
from datetime import datetime, timedelta, timezone

from main import exportar_mapa
from src.gestor_datos import GestorDatos
from src.salud import Salud


def _hace(dias):
    return (datetime.now(timezone.utc) - timedelta(days=dias)).strftime('%Y-%m-%dT%H:%M:%SZ')


def _aviso(id_, portal, lat):
    return {'id': id_, 'titulo': 'Departamento 2 dormitorios', 'precio': '$ 500.000', 'link': f'https://x/{id_}',
            'portal': portal, 'tipo': 'departamento', 'direccion': f'Calle {id_}', 'lat': lat, 'lng': -60.70}


def test_portal_sin_actualizar_no_se_exporta(tmp_path):
    gestor = GestorDatos(archivo=str(tmp_path / 'p.json'), archivo_legacy=str(tmp_path / 'no.json'))
    gestor.registrar(_aviso('ALDIA_1', 'Al Día', -31.64))
    gestor.registrar(_aviso('VIEJO_1', 'Viejo SRL', -31.63))
    salud = Salud(str(tmp_path / 'salud.json'))
    salud.estado = {'ALDIA': {'portal': 'Al Día', 'avisos': 1, 'ultimo_ok': _hace(0)},
                    'VIEJO': {'portal': 'VIEJO', 'avisos': 0, 'ultimo_ok': _hace(5), 'ceros_seguidos': 40}}

    exportar_mapa(gestor, salud, carpeta=str(tmp_path / 'docs'))

    propiedades = json.load(open(tmp_path / 'docs' / 'propiedades.json', encoding='utf-8'))['propiedades']
    assert [p['id'] for p in propiedades] == ['ALDIA_1']
    estado = json.load(open(tmp_path / 'docs' / 'estado.json', encoding='utf-8'))['portales']
    assert estado['Viejo SRL']['al_dia'] is False       # nombre legible tomado de la base
    assert estado['Al Día']['al_dia'] is True


def test_avisos_externos_vigentes_y_vencidos(tmp_path):
    from main import avisos_externos
    ahora = datetime.now(timezone.utc)
    (tmp_path / 'BENUZZI.json').write_text(json.dumps(
        {'generado': (ahora - timedelta(hours=5)).isoformat(), 'avisos': [{'id': 'BENUZZI_1'}]}), encoding='utf-8')
    (tmp_path / 'VIEJO.json').write_text(json.dumps(
        {'generado': (ahora - timedelta(days=3)).isoformat(), 'avisos': [{'id': 'VIEJO_1'}]}), encoding='utf-8')
    avisos, horas = avisos_externos('BENUZZI', carpeta=str(tmp_path))
    assert avisos == [{'id': 'BENUZZI_1'}] and round(horas) == 5
    assert avisos_externos('VIEJO', carpeta=str(tmp_path)) is None
    assert avisos_externos('NOEXISTE', carpeta=str(tmp_path)) is None
