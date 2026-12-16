from django.core.management.base import BaseCommand, CommandError

from registro.habilitaciones import importar


class Command(BaseCommand):
    help = 'Reemplaza el padrón de habilitaciones con el Excel indicado.'

    def add_arguments(self, parser):
        parser.add_argument('archivo', help='Ruta al .xlsx (ej. EXCEL_UNIDADES_VIGENCIA.xlsx)')

    def handle(self, *args, archivo, **opts):
        try:
            r = importar(archivo)
        except (ValueError, FileNotFoundError) as e:
            raise CommandError(str(e))
        for a in r['avisos']:
            self.stdout.write(self.style.WARNING(a))
        self.stdout.write(self.style.SUCCESS(
            f"Importados {r['total']}: {r['autorizados']} autorizados, "
            f"{r['no_autorizados']} no autorizados."))
