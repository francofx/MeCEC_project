"""Importación del Excel de habilitaciones y utilidades de formato."""
import re

from django.db import transaction

ROJO = 'FFFF0000'

# Cabeceras esperadas en la fila 1 del Excel (se buscan por nombre, no por posición).
COLUMNAS = {
    'apellido': 'APELLIDO',
    'nombres': 'NOMBRES',
    'dni': 'Nº DNI',
    'unidades': 'UNIDAD',
    'pabellones': 'PABELLON',
    'iglesia': 'IGLESIA',
    'estado': 'DATOS QR',
}

_UNIDAD = re.compile(r'(?<![\w])(U\d+|CERJP(?:\s+ST)?)\s*(?=[:\s])', re.IGNORECASE)


def separar_lugares(texto):
    """'U1: 3, 14 U2: 1, 4' -> [('U1', ['3, 14']), ('U2', ['1, 4'])].

    Cada unidad trae una lista de líneas (U5 se separa por Sub1, Sub2...).
    Si el texto no tiene unidades reconocibles, devuelve [('', [texto])].
    """
    texto = (texto or '').strip()
    if not texto:
        return []
    marcas = list(_UNIDAD.finditer(texto))
    if not marcas:
        return [('', [texto])]
    lugares = []
    inicio_libre = texto[:marcas[0].start()].strip(' ,;-')
    if inicio_libre:
        lugares.append(('', [inicio_libre]))
    for i, m in enumerate(marcas):
        fin = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        detalle = texto[m.end():fin].strip().lstrip(':').strip(' ,;')
        # U5 viene con subsecciones: 'Sub1: 8, 10 Sub3: 1, 2' -> una línea por Sub.
        lineas = [x.strip(' ,;') for x in re.split(r'\s+(?=Sub\s*\d)', detalle) if x.strip(' ,;')]
        lugares.append((' '.join(m.group(1).upper().split()), lineas))
    return lugares


def _texto(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return ' '.join(str(v).split())


def _es_rojo(celda):
    f = celda.fill
    return (f is not None and f.fill_type == 'solid'
            and f.fgColor is not None and f.fgColor.type == 'rgb'
            and f.fgColor.rgb == ROJO)


def leer_excel(archivo):
    """Lee el Excel y devuelve (filas, avisos). `archivo` puede ser ruta o file-like."""
    import openpyxl

    wb = openpyxl.load_workbook(archivo, data_only=True)
    ws = wb.worksheets[0]
    encabezados = {_texto(c.value).upper(): i for i, c in enumerate(ws[1]) if c.value}
    faltan = [v for v in COLUMNAS.values() if v.upper() not in encabezados]
    if faltan:
        raise ValueError('Faltan columnas en el Excel: ' + ', '.join(faltan))
    idx = {k: encabezados[v.upper()] for k, v in COLUMNAS.items()}

    filas, avisos, vistos = [], [], {}
    for row in ws.iter_rows(min_row=2):
        dni = re.sub(r'\D', '', _texto(row[idx['dni']].value))
        apellido = _texto(row[idx['apellido']].value)
        nombres = _texto(row[idx['nombres']].value)
        # Solo filas de personas: apellido y nombres con letras. Así se saltean
        # los totales del pie (ANTERIOR, NUEVOS, BAJAS, ACTIVOS).
        if not (re.search(r'[^\W\d_]', apellido) and re.search(r'[^\W\d_]', nombres)):
            continue
        if not 6 <= len(dni) <= 9:
            avisos.append(f'Fila {row[0].row}: {apellido}, {nombres} con DNI inválido '
                          f'({_texto(row[idx["dni"]].value)!r}), se omite.')
            continue
        estado = _texto(row[idx['estado']].value).upper()
        rojo = any(_es_rojo(row[i]) for i in (idx['apellido'], idx['dni']))
        autorizado = not (rojo or estado.startswith('NO AUTORIZADO'))
        if rojo != estado.startswith('NO AUTORIZADO'):
            avisos.append(f'Fila {row[0].row}: color y columna DATOS QR no coinciden '
                          f'({apellido}); se toma como NO autorizado.')
        dato = dict(
            apellido=apellido,
            nombres=nombres,
            dni=dni,
            unidades=_texto(row[idx['unidades']].value),
            pabellones=_texto(row[idx['pabellones']].value),
            iglesia=_texto(row[idx['iglesia']].value),
            autorizado=autorizado,
            estado_original=estado,
        )
        if dni in vistos:
            avisos.append(f'Fila {row[0].row}: DNI {dni} repetido (ya estaba en la fila '
                          f'{vistos[dni]}); se usa el último.')
            filas = [f for f in filas if f['dni'] != dni]
        vistos[dni] = row[0].row
        filas.append(dato)
    return filas, avisos


@transaction.atomic
def importar(archivo):
    """Reemplaza todo el padrón con el contenido del Excel. Devuelve un resumen."""
    from .models import Habilitacion

    filas, avisos = leer_excel(archivo)
    if not filas:
        raise ValueError('El Excel no tiene filas con DNI; no se modificó nada.')
    Habilitacion.objects.all().delete()
    Habilitacion.objects.bulk_create(Habilitacion(**f) for f in filas)
    autorizados = sum(f['autorizado'] for f in filas)
    return {
        'total': len(filas),
        'autorizados': autorizados,
        'no_autorizados': len(filas) - autorizados,
        'avisos': avisos,
    }
