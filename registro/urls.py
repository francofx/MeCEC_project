
from django.urls import path
from django.views.generic import RedirectView
from registro import views
from . import views

app_name = 'registro'

urlpatterns = [
    
    path('', views.home, name="home"),
    path('formulario/', views.formulario, name='formulario'),
    path('listado/', views.listado_registros, name='listado_registros'),
    path('registro/<int:id>/', views.registro_detalle, name='registro_detalle'),
    path('carnet/<int:dni>/', views.carnet_view, name='carnet'),
    # El QR impreso en los carnets apunta a /control/: ahí vive la consulta.
    path('control/', views.consulta, name='control'),
    path('control/<str:dni>/', views.consulta_resultado, name='consulta_resultado'),
    path('control/<str:dni>/lugares/', views.consulta_lugares, name='consulta_lugares'),
    path('consulta/', RedirectView.as_view(pattern_name='registro:control', permanent=False)),
]
