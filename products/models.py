from django.db import models


class Product(models.Model):
    """Модель товара"""
    product_id = models.CharField(max_length=50, unique=True)
    product_base_price = models.CharField(max_length=100)
    product_discount_price = models.CharField(max_length=100)
    product_url = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Товар {self.product_id}"


class SearchSession(models.Model):
    """Модель сессии поиска"""
    query = models.CharField(max_length=200)
    status = models.CharField(max_length=50, default='pending')  # pending, running, completed, failed
    total_products = models.IntegerField(default=0)
    found_products = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Поиск: {self.query} ({self.status})" 