"""
URL configuration for ozon_api project.
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

def redirect_to_api(request):
    """Редирект с корня на /api/"""
    return redirect('/api/')

urlpatterns = [
    path('', redirect_to_api, name='home'),
    path('admin/', admin.site.urls),
    path('api/', include('products.urls')),
] 