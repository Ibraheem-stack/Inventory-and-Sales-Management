from django.core.exceptions import ValidationError
from django.db import models


class Product(models.Model):
    CONSTRUCTION_CHOICES = [
        ('Bare Core', 'Bare Core'),
        ('2 Core Flat', '2 Core Flat'),
        ('3 Core Round', '3 Core Round'),
        ('4 Core Round', '4 Core Round'),
        ('Other', 'Other'),
    ]
    COLOUR_CHOICES = [
        ('Red', 'Red'),
        ('Black', 'Black'),
        ('White', 'White'),
        ('Yellow', 'Yellow'),
        ('Green', 'Green'),
        ('Blue', 'Blue'),
    ]

    name = models.CharField(max_length=200)
    strand_notation = models.CharField(max_length=50, default='', db_index=True)
    cable_size = models.CharField(max_length=50)
    construction_type = models.CharField(max_length=100, choices=CONSTRUCTION_CHOICES)
    colour = models.CharField(max_length=20, choices=COLOUR_CHOICES, default='Red', db_index=True)
    current_rating = models.CharField(max_length=20, blank=True)
    catalogue_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    available_stock = models.PositiveIntegerField(default=0)
    minimum_stock_threshold = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['cable_size', 'construction_type']
        constraints = [
            models.UniqueConstraint(
                fields=['strand_notation', 'construction_type', 'colour'],
                name='unique_strand_construction_colour',
            )
        ]

    def clean(self):
        if self.selling_price is not None and self.selling_price < 0:
            raise ValidationError({'selling_price': 'Selling price cannot be negative.'})
        if self.purchase_cost is not None and self.purchase_cost < 0:
            raise ValidationError({'purchase_cost': 'Purchase cost cannot be negative.'})
        if self.catalogue_price is not None and self.catalogue_price < 0:
            raise ValidationError({'catalogue_price': 'Catalogue price cannot be negative.'})

    @property
    def low_stock(self):
        return self.available_stock <= self.minimum_stock_threshold

    @property
    def complete_variant_name(self):
        return f'{self.strand_notation} | {self.cable_size} mm² | {self.construction_type} | {self.colour}'

    def __str__(self):
        return self.complete_variant_name


class StockTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('received', 'Stock Received'),
        ('sale', 'Sale'),
        ('adjustment', 'Adjustment'),
        ('reversal', 'Sale Reversal'),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='stock_transactions')
    quantity = models.IntegerField()
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    notes = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
