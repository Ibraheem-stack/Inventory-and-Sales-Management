from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError

from .models import Product, StockTransaction
from .serializers import ProductSerializer
from django.db.models import Q


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search')
        cable_size = self.request.query_params.get('cable_size')
        construction = self.request.query_params.get('construction_type')
        if search:
            for term in search.split():
                qs = qs.filter(
                    Q(name__icontains=term)
                    | Q(strand_notation__icontains=term)
                    | Q(cable_size__icontains=term)
                    | Q(construction_type__icontains=term)
                    | Q(colour__icontains=term)
                )
        if cable_size:
            qs = qs.filter(cable_size=cable_size)
        if construction:
            qs = qs.filter(construction_type=construction)
        return qs

    @action(detail=False, methods=['get'])
    def catalogue_price(self, request):
        from .catalogue import get_catalogue_price
        strand = request.query_params.get('strand_notation')
        construction = request.query_params.get('construction_type')
        price = get_catalogue_price(strand, construction)
        return Response({
            'strand_notation': strand,
            'construction_type': construction,
            'catalogue_price': price,
        })

    @action(detail=True, methods=['post'])
    def add_stock(self, request, pk=None):
        product = self.get_object()
        quantity = int(request.data.get('quantity', 0))
        notes = request.data.get('notes', '')
        if quantity <= 0:
            raise ValidationError({'quantity': 'Quantity must be greater than zero.'})
        with transaction.atomic():
            product.available_stock += quantity
            product.save(update_fields=['available_stock', 'updated_at'])
            StockTransaction.objects.create(product=product, quantity=quantity,
                                             transaction_type='received', notes=notes)
        return Response(ProductSerializer(product).data)

    @action(detail=True, methods=['post'])
    def set_stock(self, request, pk=None):
        product = self.get_object()
        quantity = int(request.data.get('quantity', -1))
        if quantity < 0:
            raise ValidationError({'quantity': 'Quantity cannot be negative.'})
        difference = quantity - product.available_stock
        with transaction.atomic():
            product.available_stock = quantity
            product.save(update_fields=['available_stock', 'updated_at'])
            StockTransaction.objects.create(product=product, quantity=difference,
                                             transaction_type='adjustment', notes=request.data.get('notes', ''))
        return Response(ProductSerializer(product).data)
