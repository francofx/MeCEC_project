import io

import openpyxl
from openpyxl.styles import PatternFill
from django.contrib.auth.models import User
from django.test import TestCase

from .habilitaciones import importar, separar_lugares
from .models import Habilitacion

ROJO = PatternFill('solid', fgColor='FFFF0000')
CAB = ['Nº', 'APELLIDO', 'NOMBRES', 'Nº Dni', 'UNIDAD', 'PABELLON', 'IGLESIA', 'FICHERO', 'MINISTROS FE', 'DATOS QR']


def excel(filas, rojas=()):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(CAB)
    for i, f in enumerate(filas, start=2):
        ws.append(f)
        if i - 2 in rojas:
            for c in ws[i]:
                c.fill = ROJO
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


class ImportacionTests(TestCase):
    def test_importa_y_marca_rojos(self):
        r = importar(excel([
            [1, 'Pérez', 'Juan', 32456789, 'U1-U2', 'U1: 2, 5S U2: 1, 2', 'X', 1, 1, 'AUTORIZADO'],
            [2, 'Gómez', 'Ana', '20.111.222', 'U9', 'U9: 5, 6', 'X', 1, 2, 'AUTORIZADO / NUEVO ASISTENTE'],
            [3, 'Ruiz', 'Luis', 30111222, 'U2', 'U2: 6', 'X', 1, 3, 'NO AUTORIZADO'],
            [None, 'ACTIVOS', 320, None, None, None, None, None, None, None],
        ], rojas=(2,)))
        self.assertEqual((r['total'], r['autorizados'], r['no_autorizados']), (3, 2, 1))
        self.assertTrue(Habilitacion.objects.get(dni='20111222').autorizado)
        self.assertFalse(Habilitacion.objects.get(dni='30111222').autorizado)

    def test_reemplaza_padron(self):
        importar(excel([[1, 'A', 'B', 11111111, 'U1', 'U1: 1', '', '', '', 'AUTORIZADO']]))
        importar(excel([[1, 'C', 'D', 22222222, 'U1', 'U1: 1', '', '', '', 'AUTORIZADO']]))
        self.assertEqual(list(Habilitacion.objects.values_list('dni', flat=True)), ['22222222'])

    def test_separar_lugares(self):
        self.assertEqual(separar_lugares('U1: 2, 5S U5 Sub1: 8, 10 Sub3: 1 CERJP: 1'),
                         [('U1', ['2, 5S']), ('U5', ['Sub1: 8, 10', 'Sub3: 1']), ('CERJP', ['1'])])
        self.assertEqual(separar_lugares('TODOS'), [('', ['TODOS'])])


class ConsultaTests(TestCase):
    def setUp(self):
        Habilitacion.objects.create(apellido='Pérez', nombres='Juan', dni='32456789',
                                    pabellones='U1: 2, 5S U2: 1, 2', autorizado=True)
        Habilitacion.objects.create(apellido='Ruiz', nombres='Luis', dni='30111222',
                                    pabellones='U2: 6', autorizado=False)

    def test_flujo_autorizado(self):
        r = self.client.post('/control/', {'dni': '32.456.789'})
        self.assertRedirects(r, '/control/32456789/')
        r = self.client.get('/control/32456789/')
        self.assertContains(r, 'AUTORIZADO')
        self.assertContains(r, '32.456.789')
        self.assertContains(r, '/control/32456789/lugares/')
        r = self.client.get('/control/32456789/lugares/')
        self.assertContains(r, 'U2')
        self.assertContains(r, '5S')

    def test_no_autorizado_no_muestra_lugares(self):
        r = self.client.get('/control/30111222/')
        self.assertContains(r, 'NO AUTORIZADO')
        self.assertNotContains(r, '/lugares/')
        self.assertEqual(self.client.get('/control/30111222/lugares/').status_code, 404)

    def test_consulta_redirige_a_control(self):
        self.assertRedirects(self.client.get('/consulta/'), '/control/')

    def test_dni_inexistente_e_invalido(self):
        self.assertContains(self.client.post('/control/', {'dni': '99999999'}), 'No encontramos')
        self.assertContains(self.client.post('/control/', {'dni': 'abc'}), 'válido')

    def test_importar_desde_admin(self):
        User.objects.create_superuser('admin', 'a@a.com', 'x')
        self.client.login(username='admin', password='x')
        self.assertContains(self.client.get('/admin/registro/habilitacion/'), 'Importar Excel')
        f = excel([[1, 'Nuevo', 'Uno', 40111222, 'U9', 'U9: 1', '', '', '', 'AUTORIZADO']])
        f.name = 'padron.xlsx'
        r = self.client.post('/admin/registro/habilitacion/importar/', {'archivo': f}, follow=True)
        self.assertContains(r, 'Padrón actualizado: 1 personas')
        self.assertEqual(Habilitacion.objects.count(), 1)
