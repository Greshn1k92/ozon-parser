from rest_framework import serializers
from .models import Product, SearchSession


class ProductSerializer(serializers.ModelSerializer):
    """Сериализатор для товара"""
    class Meta:
        model = Product
        fields = ['product_id', 'product_base_price', 'product_discount_price', 'product_url', 'created_at']


class SearchSessionSerializer(serializers.ModelSerializer):
    """Сериализатор для сессии поиска"""
    class Meta:
        model = SearchSession
        fields = ['id', 'query', 'status', 'total_products', 'found_products', 'created_at', 'completed_at'] 