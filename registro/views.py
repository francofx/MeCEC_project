from django.shortcuts import render, redirect, get_object_or_404
from .forms import RegistroForm, Registro 
from django.contrib.auth.decorators import login_required
from .models import Registro
from django.urls import reverse



def home(request):
    return render(request, 'home.html')



def formulario(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return render(request, 'home.html')
    else:
        form = RegistroForm()
    return render(request, 'formulario.html', {'form': form})

@login_required
def listado_registros(request):
    query = request.GET.get('q')
    if query:
        registros = Registro.objects.filter(nombres__icontains=query)
    else:
        registros = Registro.objects.all().order_by('ministerio')
        #filtros
        nombre = request.GET.get('nombre')
        apellido = request.GET.get('apellido')
        dni = request.GET.get('dni')
        activo = request.GET.get('activo')

        if nombre:
            registros = registros.filter(nombres__icontains=nombre)
        if apellido:
            registros = registros.filter(apellido__icontains=apellido)
        if dni:
            registros = registros.filter(dni__icontains=dni)
        if activo is not None:
            registros = registros.filter(activo=activo)
        #end filtros
    return render(request, 'listado.html', {'registros': registros})

def registro_detalle(request, id):
    registro = get_object_or_404(Registro, id=id)
    return render(request, 'registro_detalle.html', {'registro': registro})

def carnet_view(request, dni):
    registro = get_object_or_404(Registro, dni=dni)  # Buscar por DNI en el modelo Registro
    return render(request, 'registro/carnet.html', {'registro': registro})

# ---------------------------------------------------------------------------
# Consulta pública de habilitación (QR -> DNI -> resultado -> lugares)
# ---------------------------------------------------------------------------
import re

from .models import Habilitacion


def _limpiar_dni(valor):
    return re.sub(r'\D', '', valor or '')


def consulta(request):
    error = None
    dni = ''
    if request.method == 'POST':
        dni = _limpiar_dni(request.POST.get('dni'))
        if not 6 <= len(dni) <= 9:
            error = 'Ingresá un número de documento válido, sin puntos.'
        elif Habilitacion.objects.filter(dni=dni).exists():
            return redirect('registro:consulta_resultado', dni=dni)
        else:
            error = 'No encontramos ese DNI en el padrón vigente.'
    return render(request, 'consulta/consulta.html', {'error': error, 'dni': dni})


def consulta_resultado(request, dni):
    hab = get_object_or_404(Habilitacion, dni=_limpiar_dni(dni))
    return render(request, 'consulta/resultado.html', {'hab': hab})


def consulta_lugares(request, dni):
    hab = get_object_or_404(Habilitacion, dni=_limpiar_dni(dni), autorizado=True)
    return render(request, 'consulta/lugares.html', {'hab': hab})
