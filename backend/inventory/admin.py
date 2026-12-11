from django.contrib import admin
from .models import Product, StockTransaction

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'strand_notation', 'cable_size', 'construction_type', 'colour',
                    'available_stock', 'selling_price', 'purchase_cost')
    list_filter = ('construction_type', 'colour', 'is_active')
    search_fields = ('name', 'strand_notation', 'cable_size', 'construction_type', 'colour')


@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ('product', 'quantity', 'transaction_type', 'notes', 'created_at')
    list_filter = ('transaction_type',)
