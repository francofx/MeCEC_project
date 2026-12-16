from django.db import models

class Registro(models.Model):
    id = models.AutoField(primary_key=True)  # Este es el campo id
    apellido = models.CharField(max_length=100, blank=False, null=False)
    nombres = models.CharField(max_length=100, blank=False, null=False)
    dni = models.CharField(max_length=20, blank=False, null=False)
    fecha_nac = models.DateField()
    ciudad = models.CharField(max_length=100, blank=False, null=False)
    provincia = models.CharField(max_length=100, blank=False, null=False)
    nombre_apellido_paterno = models.CharField(max_length=100)
    nombre_apellido_materno = models.CharField(max_length=100)
    celular = models.CharField(max_length=20, blank=False, null=False)
    domicilio_actual = models.CharField(max_length=255, blank=False, null=False)
    correo_electronico = models.EmailField()
    foto = models.ImageField(upload_to='static/fotos/')
    ministerio = models.CharField(max_length=100, blank=False, null=False)
    registro = models.CharField(max_length=100, blank=False, null=False)
    unidad_carcelaria = models.CharField(max_length=100, blank=False, null=False)
    tipo_pabellon = models.CharField(max_length=100, blank=False, null=False)
    numero_pabellon = models.CharField(max_length=100, blank=False, null=False)
    seccion_pabellon = models.CharField(max_length=100, blank=False, null=False)
    otros_pabellon = models.CharField(max_length=255, blank=True, null=True)
    autorizacion_iglesia = models.FileField(upload_to='static/autorizaciones/')
    activo = models.BooleanField(default=True)  # Campo para marcar como activo o inactivo


    def __str__(self):
        return f'{self.apellido}, {self.nombres} ({self.dni})'


class Habilitacion(models.Model):
    """Padrón de asistentes habilitados, cargado desde el Excel de unidades/vigencia.

    Es independiente de Registro: el Excel es la fuente oficial y se reemplaza
    completo en cada importación.
    """
    apellido = models.CharField(max_length=100)
    nombres = models.CharField(max_length=100)
    dni = models.CharField(max_length=20, unique=True, db_index=True)
    unidades = models.CharField(max_length=200, blank=True)
    pabellones = models.TextField(blank=True)
    iglesia = models.CharField(max_length=255, blank=True)
    autorizado = models.BooleanField(default=True)
    estado_original = models.CharField(max_length=100, blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'habilitación'
        verbose_name_plural = 'habilitaciones'
        ordering = ['apellido', 'nombres']

    def __str__(self):
        return f'{self.apellido}, {self.nombres} ({self.dni})'

    @property
    def lugares(self):
        """Separa el texto de pabellones por unidad: [('U1', '3, 14'), ('U2', '1, 4')]."""
        from .habilitaciones import separar_lugares
        return separar_lugares(self.pabellones)

    @property
    def dni_formateado(self):
        d = self.dni
        if d.isdigit() and len(d) > 3:
            return f'{int(d):,}'.replace(',', '.')
        return d
