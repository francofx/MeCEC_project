
from django.contrib import admin
from .models import Registro

@admin.register(Registro)
class RegistroAdmin(admin.ModelAdmin):
    list_display = ('apellido', 'nombres', 'dni', 'ciudad', 'provincia')  # Añade aquí los campos que quieras mostrar en la lista
    search_fields = ('nombres', 'apellido')  # Campos en los que puedes buscar en el panel de administración


# ---------------------------------------------------------------------------
# Habilitaciones (padrón cargado desde Excel)
# ---------------------------------------------------------------------------
from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import path

from .habilitaciones import importar
from .models import Habilitacion


class ImportarExcelForm(forms.Form):
    archivo = forms.FileField(label='Excel de unidades / vigencia (.xlsx)')


@admin.register(Habilitacion)
class HabilitacionAdmin(admin.ModelAdmin):
    list_display = ('apellido', 'nombres', 'dni', 'unidades', 'autorizado')
    list_filter = ('autorizado', 'iglesia')
    search_fields = ('apellido', 'nombres', 'dni')
    change_list_template = 'admin/registro/habilitacion/change_list.html'

    def get_urls(self):
        propias = [path('importar/', self.admin_site.admin_view(self.importar_view),
                        name='registro_habilitacion_importar')]
        return propias + super().get_urls()

    def importar_view(self, request):
        if not self.has_add_permission(request) or not self.has_delete_permission(request):
            messages.error(request, 'No tenés permiso para importar.')
            return redirect('admin:registro_habilitacion_changelist')
        form = ImportarExcelForm(request.POST or None, request.FILES or None)
        if request.method == 'POST' and form.is_valid():
            try:
                r = importar(form.cleaned_data['archivo'])
            except Exception as e:  # archivo dañado, columnas faltantes, etc.
                messages.error(request, f'No se pudo importar: {e}')
            else:
                messages.success(request, f"Padrón actualizado: {r['total']} personas "
                                          f"({r['autorizados']} autorizadas, "
                                          f"{r['no_autorizados']} no autorizadas).")
                for a in r['avisos']:
                    messages.warning(request, a)
                return redirect('admin:registro_habilitacion_changelist')
        ctx = dict(self.admin_site.each_context(request), form=form,
                   opts=self.model._meta, title='Importar Excel de habilitaciones')
        return render(request, 'admin/registro/habilitacion/importar.html', ctx)
