import json
import uuid
import asyncio
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Product, SearchSession
from .serializers import ProductSerializer, SearchSessionSerializer
from main import get_products_links
from functions import collect_product_info


def index(request):
    """Главная страница с интерфейсом для тестирования API"""
    return render(request, 'index.html')


@api_view(['GET'])
def get_products(request):
    """Получение списка товаров"""
    products = Product.objects.all()
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_search_sessions(request):
    """Получение списка сессий поиска"""
    sessions = SearchSession.objects.all()
    serializer = SearchSessionSerializer(sessions, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_search_session(request, session_id):
    """Получение информации о конкретной сессии поиска"""
    try:
        session = SearchSession.objects.get(id=session_id)
        serializer = SearchSessionSerializer(session)
        return Response(serializer.data)
    except SearchSession.DoesNotExist:
        return Response({'error': 'Сессия не найдена'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
def start_search(request):
    """Запуск поиска товаров"""
    query = request.data.get('query', '')
    if not query:
        return Response({'error': 'Не указан поисковый запрос'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Создаем сессию поиска
    session = SearchSession.objects.create(
        query=query,
        status='pending'
    )
    
    # Запускаем поиск в фоновом режиме
    import threading
    thread = threading.Thread(target=run_search, args=(session.id, query))
    thread.daemon = True
    thread.start()
    
    serializer = SearchSessionSerializer(session)
    return Response({
        'session_id': session.id,
        'websocket_url': f'/ws/search/{session.id}/',
        'session': serializer.data
    }, status=status.HTTP_201_CREATED)


def run_search(session_id, query):
    """Запуск поиска товаров в фоновом режиме"""
    try:
        # Обновляем статус на "running"
        session = SearchSession.objects.get(id=session_id)
        session.status = 'running'
        session.save()
        
        # Отправляем обновление статуса через WebSocket
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f'search_session_{session_id}',
            {
                'type': 'search_status_update',
                'status': 'running',
                'found_products': 0,
                'total_products': 0
            }
        )
        
        # Запускаем парсинг
        print(f'[INFO] Начинаем поиск товаров для запроса: {query}')
        
        # Получаем ссылки на товары
        product_links = get_products_links(query)
        
        if not product_links:
            # Обновляем статус на "failed"
            session.status = 'failed'
            session.save()
            
            async_to_sync(channel_layer.group_send)(
                f'search_session_{session_id}',
                {
                    'type': 'search_status_update',
                    'status': 'failed',
                    'found_products': 0,
                    'total_products': 0
                }
            )
            return
        
        # Обновляем общее количество товаров
        session.total_products = len(product_links)
        session.save()
        
        # Отправляем обновление
        async_to_sync(channel_layer.group_send)(
            f'search_session_{session_id}',
            {
                'type': 'search_status_update',
                'status': 'running',
                'found_products': 0,
                'total_products': len(product_links)
            }
        )
        
        # Обрабатываем каждый товар
        for i, product_url in enumerate(product_links):
            try:
                # Получаем информацию о товаре
                product_info = collect_product_info(product_url)
                
                if product_info:
                    # Сохраняем товар в базу
                    product, created = Product.objects.get_or_create(
                        product_id=product_info['product_id'],
                        defaults={
                            'product_base_price': product_info['product_base_price'],
                            'product_discount_price': product_info['product_discount_price'],
                            'product_url': product_info['product_url']
                        }
                    )
                    
                    # Обновляем счетчик найденных товаров
                    session.found_products += 1
                    session.save()
                    
                    # Отправляем информацию о найденном товаре через WebSocket
                    async_to_sync(channel_layer.group_send)(
                        f'search_session_{session_id}',
                        {
                            'type': 'product_found',
                            'product': {
                                'product_id': product.product_id,
                                'product_base_price': product.product_base_price,
                                'product_discount_price': product.product_discount_price,
                                'product_url': product.product_url
                            }
                        }
                    )
                    
                    # Отправляем обновление статуса
                    async_to_sync(channel_layer.group_send)(
                        f'search_session_{session_id}',
                        {
                            'type': 'search_status_update',
                            'status': 'running',
                            'found_products': session.found_products,
                            'total_products': session.total_products
                        }
                    )
                    
                    print(f'[INFO] Найден товар {i+1}/{len(product_links)}: {product_info["product_id"]}')
                
            except Exception as e:
                print(f'[ERROR] Ошибка при обработке товара {i+1}: {str(e)}')
                continue
        
        # Обновляем статус на "completed"
        session.status = 'completed'
        session.save()
        
        # Отправляем событие о завершении поиска
        async_to_sync(channel_layer.group_send)(
            f'search_session_{session_id}',
            {
                'type': 'search_completed',
                'total_products': session.total_products,
                'found_products': session.found_products
            }
        )
        
        print(f'[INFO] Поиск завершен. Найдено товаров: {session.found_products}/{session.total_products}')
        
    except Exception as e:
        print(f'[ERROR] Ошибка при выполнении поиска: {str(e)}')
        
        # Обновляем статус на "failed"
        session = SearchSession.objects.get(id=session_id)
        session.status = 'failed'
        session.save()
        
        # Отправляем обновление статуса
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f'search_session_{session_id}',
            {
                'type': 'search_status_update',
                'status': 'failed',
                'found_products': session.found_products,
                'total_products': session.total_products
            }
        ) 