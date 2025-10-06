from django.urls import path
from . import views

urlpatterns = [
    # Главная страница
    path('', views.index, name='index'),
    
    # API endpoints
    path('products/', views.get_products, name='get_products'),
    path('search/', views.start_search, name='start_search'),
    path('search/sessions/', views.get_search_sessions, name='get_search_sessions'),
    path('search/sessions/<int:session_id>/', views.get_search_session, name='get_search_session'),
] 