from django.db.models import Sum
from decimal import Decimal
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Customer
from .serializers import CustomerSerializer
from sales.models import Sale, Payment


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(full_name__icontains=search) | qs.filter(phone__icontains=search)
        return qs

    @action(detail=True, methods=['get'])
    def ledger(self, request, pk=None):
        customer = self.get_object()
        sales = Sale.objects.filter(customer=customer, is_reversed=False).prefetch_related('items').order_by('created_at')
        payments = Payment.objects.filter(customer=customer, is_reversed=False).order_by('created_at')

        total_purchases = sum((sale.total for sale in sales), 0)
        total_payments = sum((payment.amount for payment in payments), 0)
        outstanding = sum((sale.total for sale in sales), 0) - total_payments

        events = []
        running_balance = 0
        for sale in sales:
            running_balance += sale.total
            events.append({
                'type': 'purchase',
                'id': sale.id,
                'date': sale.created_at,
                'bill_number': sale.bill_number,
                'description': f'Sale {sale.bill_number}',
                'debit': sale.total,
                'credit': Decimal('0'),
                'subtotal': sale.subtotal,
                'discount_percentage': sale.discount_percentage,
                'discount': sale.discount,
                'items': [{
                    'product_name': item.product_name,
                    'product_variant': item.product_variant,
                    'quantity': item.quantity,
                    'unit_price': item.unit_price,
                    'line_total': item.line_total,
                } for item in sale.items.all()],
                'total': sale.total,
                'paid': sale.amount_paid,
                'credit': sale.credit_amount,
                'balance_after': running_balance,
            })
        for payment in payments:
            events.append({
                'type': 'payment',
                'id': payment.id,
                'date': payment.created_at,
                'bill_number': payment.sale.bill_number if payment.sale else '-',
                'description': 'Payment received',
                'debit': Decimal('0'),
                'amount': payment.amount,
                'credit': payment.amount,
                'method': payment.method,
                'notes': payment.notes,
                'balance_after': running_balance,
            })
        events.sort(key=lambda event: event['date'])
        running_balance = 0
        for event in events:
            if event['type'] == 'purchase':
                running_balance += event['debit']
            else:
                running_balance -= event['credit']
            event['balance_after'] = running_balance

        return Response({
            'customer': CustomerSerializer(customer).data,
            'total_purchases': total_purchases,
            'total_payments': total_payments,
            'outstanding': max(outstanding, 0),
            'ledger': events,
        })

    @action(detail=False, methods=['get'])
    def credit(self, request):
        rows = []
        for customer in self.get_queryset():
            sales = Sale.objects.filter(customer=customer, is_reversed=False)
            payments = Payment.objects.filter(customer=customer, is_reversed=False)
            total_purchases = sum((sale.total for sale in sales), 0)
            total_paid = sum((payment.amount for payment in payments), 0)
            sale_total = sum((sale.total for sale in sales), 0)
            outstanding = max(sale_total - total_paid, 0)
            rows.append({
                'id': customer.id,
                'full_name': customer.full_name,
                'phone': customer.phone,
                'total_purchases': total_purchases,
                'total_paid': total_paid,
                'outstanding': outstanding,
            })
        return Response(rows)
