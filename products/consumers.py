import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Product, SearchSession


class ProductsConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer для отправки событий о товарах"""
    
    async def connect(self):
        """Подключение к WebSocket"""
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.room_group_name = f'search_session_{self.session_id}'
        
        # Присоединяемся к группе
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Отправляем информацию о подключении
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'session_id': self.session_id
        }))
    
    async def disconnect(self, close_code):
        """Отключение от WebSocket"""
        # Покидаем группу
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        """Получение сообщения от клиента"""
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get('type', '')
        
        if message_type == 'ping':
            await self.send(text_data=json.dumps({
                'type': 'pong',
                'session_id': self.session_id
            }))
    
    async def product_found(self, event):
        """Отправка события о найденном товаре"""
        await self.send(text_data=json.dumps({
            'type': 'product_found',
            'product': event['product']
        }))
    
    async def search_status_update(self, event):
        """Отправка обновления статуса поиска"""
        await self.send(text_data=json.dumps({
            'type': 'search_status_update',
            'status': event['status'],
            'found_products': event['found_products'],
            'total_products': event['total_products']
        }))
    
    async def search_completed(self, event):
        """Отправка события о завершении поиска"""
        await self.send(text_data=json.dumps({
            'type': 'search_completed',
            'total_products': event['total_products'],
            'found_products': event['found_products']
        })) 