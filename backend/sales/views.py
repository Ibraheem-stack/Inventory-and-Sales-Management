from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.db.models import Sum, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from customers.models import Customer
from inventory.models import Product, StockTransaction
from .models import Payment, Sale, SaleItem
from .serializers import SaleCreateSerializer


def next_bill_number():
    today = timezone.localdate()
    prefix = f'SC-{today.strftime("%Y%m%d")}-'
    latest = Sale.objects.filter(bill_number__startswith=prefix).order_by('-bill_number').first()
    if latest:
        try:
            number = int(latest.bill_number.rsplit('-', 1)[1]) + 1
        except (ValueError, IndexError):
            number = 1
    else:
        number = 1
    return f'{prefix}{number:04d}'


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.all().prefetch_related('items')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset().filter(is_reversed=False)
        search = request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(bill_number__icontains=search)
                | Q(customer__full_name__icontains=search)
                | Q(customer__phone__icontains=search)
                | Q(walk_in_name__icontains=search)
            ).distinct()
        data = [{
            'id': sale.id,
            'bill_number': sale.bill_number,
            'customer': {
                'id': sale.customer.id,
                'full_name': sale.customer.full_name,
                'phone': sale.customer.phone,
            } if sale.customer else None,
            'walk_in_name': sale.walk_in_name,
            'payment_type': sale.payment_type,
            'total': sale.total,
            'amount_paid': sale.amount_paid,
            'credit_amount': sale.credit_amount,
            'discount_percentage': sale.discount_percentage,
            'discount': sale.discount,
            'subtotal': sale.subtotal,
            'is_reversed': sale.is_reversed,
            'created_at': sale.created_at,
        } for sale in qs]
        return Response(data)

    def retrieve(self, request, *args, **kwargs):
        sale = self.get_object()
        if sale.is_reversed:
            raise ValidationError({'detail': 'This sale has been deleted.'})
        advance = Decimal(str(sale.amount_paid))
        if sale.customer_id:
            customer_sales = list(
                Sale.objects.filter(customer=sale.customer, is_reversed=False)
                .prefetch_related('payments')
                .order_by('created_at', 'id')
            )
            advances = {}
            residuals = {}
            for customer_sale in customer_sales:
                linked_total = sum(
                    (payment.amount for payment in customer_sale.payments.filter(is_reversed=False)),
                    Decimal('0'),
                )
                extra_linked = max(linked_total - Decimal(str(customer_sale.amount_paid)), Decimal('0'))
                advances[customer_sale.id] = Decimal(str(customer_sale.amount_paid)) + extra_linked
                residuals[customer_sale.id] = max(
                    Decimal(str(customer_sale.total)) - advances[customer_sale.id],
                    Decimal('0'),
                )

            unlinked_payments = Payment.objects.filter(
                customer=sale.customer,
                sale__isnull=True,
                is_reversed=False,
            ).order_by('created_at', 'id')
            for payment in unlinked_payments:
                remaining_payment = Decimal(str(payment.amount))
                for customer_sale in customer_sales:
                    if customer_sale.created_at > payment.created_at:
                        continue
                    residual = residuals[customer_sale.id]
                    allocated = min(residual, remaining_payment)
                    if allocated > 0:
                        advances[customer_sale.id] += allocated
                        residuals[customer_sale.id] -= allocated
                        remaining_payment -= allocated
                    if remaining_payment <= 0:
                        break
            advance = advances[sale.id]
        payable = max(Decimal(str(sale.total)) - advance, Decimal('0'))
        return Response({
            'id': sale.id, 'bill_number': sale.bill_number,
            'customer': {
                'id': sale.customer.id,
                'full_name': sale.customer.full_name,
                'phone': sale.customer.phone,
                'address': sale.customer.address,
            } if sale.customer else None,
            'walk_in_name': sale.walk_in_name, 'payment_type': sale.payment_type,
            'subtotal': sale.subtotal, 'discount': sale.discount,
            'discount_percentage': sale.discount_percentage, 'total': sale.total,
            'amount_paid': sale.amount_paid, 'credit_amount': sale.credit_amount,
            'advance': advance, 'payable': payable,
            'is_reversed': sale.is_reversed, 'created_at': sale.created_at,
            'items': [{
                'product_name': item.product_name, 'product_variant': item.product_variant,
                'quantity': item.quantity, 'unit_price': item.unit_price,
                'purchase_cost': item.purchase_cost, 'line_total': item.line_total,
            } for item in sale.items.all()],
        })

    def create(self, request, *args, **kwargs):
        serializer = SaleCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            with transaction.atomic():
                customer = None
                if data.get('customer'):
                    try:
                        customer = Customer.objects.select_for_update().get(
                            id=data['customer'],
                            is_active=True,
                        )
                    except Customer.DoesNotExist:
                        raise ValidationError({'customer': 'Customer not found.'})

                inline_name = data.get('customer_name', '').strip()
                inline_phone = data.get('customer_phone', '').strip()
                inline_address = data.get('customer_address', '').strip()

                if data['payment_type'] in ('partial', 'credit'):
                    if not inline_name and not customer:
                        raise ValidationError({'customer_name': 'Customer name is required.'})
                    if not inline_phone and not customer:
                        raise ValidationError({'customer_phone': 'Phone number is required.'})
                    if inline_phone:
                        phone_digits = ''.join(ch for ch in inline_phone if ch.isdigit())
                        if len(phone_digits) < 7:
                            raise ValidationError({'customer_phone': 'Enter a valid phone number with at least 7 digits.'})

                    if customer is None and inline_phone:
                        phone_digits = ''.join(ch for ch in inline_phone if ch.isdigit())
                        for existing in Customer.objects.select_for_update().filter(is_active=True):
                            existing_digits = ''.join(ch for ch in existing.phone if ch.isdigit())
                            if existing_digits == phone_digits:
                                if existing.full_name.strip().lower() == inline_name.lower():
                                    customer = existing
                                elif inline_name:
                                    raise ValidationError({
                                        'customer': 'This phone number belongs to a different existing customer.',
                                        'possible_customers': [{
                                            'id': existing.id,
                                            'full_name': existing.full_name,
                                            'phone': existing.phone,
                                            'address': existing.address,
                                        }],
                                    })
                                break

                    if customer is None and inline_name:
                        name_matches = list(
                            Customer.objects.select_for_update().filter(
                                is_active=True,
                                full_name__iexact=inline_name,
                            )
                        )
                        if len(name_matches) == 1:
                            raise ValidationError({
                                'customer': 'A customer with this name may already exist.',
                                'possible_customers': [{
                                    'id': match.id,
                                    'full_name': match.full_name,
                                    'phone': match.phone,
                                    'address': match.address,
                                } for match in name_matches],
                            })
                        if len(name_matches) > 1:
                            raise ValidationError({
                                'customer': 'Possible duplicate customers found. Select an existing customer.',
                                'possible_customers': [{
                                    'id': match.id,
                                    'full_name': match.full_name,
                                    'phone': match.phone,
                                    'address': match.address,
                                } for match in name_matches],
                            })

                    if customer is None:
                        customer = Customer.objects.create(
                            full_name=inline_name,
                            phone=inline_phone,
                            address=inline_address,
                        )

                if data['payment_type'] == 'credit':
                    data['payment_amount'] = Decimal('0')

                subtotal = Decimal('0')
                prepared_items = []
                for row in data['items']:
                    product = Product.objects.select_for_update().get(id=row['product'], is_active=True)
                    quantity = row['quantity']
                    if quantity > product.available_stock:
                        raise ValidationError({'items': f'Only {product.available_stock} coils of {product} are available.'})
                    if product.selling_price is None:
                        raise ValidationError({'items': f'A selling price is not set for {product}.'})
                    line_total = product.selling_price * quantity
                    subtotal += line_total
                    prepared_items.append((product, quantity, line_total))

                discount_percentage = data['discount_percentage']
                if discount_percentage < 0 or discount_percentage > 100:
                    raise ValidationError({'discount_percentage': 'Discount percentage must be between 0 and 100.'})
                discount = (subtotal * discount_percentage / Decimal('100')).quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP,
                )
                total = (subtotal - discount).quantize(Decimal('0.01'))

                payment_amount = data['payment_amount']
                if data['payment_type'] == 'cash':
                    payment_amount = total
                elif data['payment_type'] == 'credit':
                    payment_amount = Decimal('0')
                if payment_amount < 0:
                    raise ValidationError({'payment_amount': 'Payment amount cannot be negative.'})
                if payment_amount > total:
                    raise ValidationError({'payment_amount': 'Payment amount cannot exceed the bill total.'})

                credit_amount = total - payment_amount
                sale = Sale.objects.create(
                    bill_number=next_bill_number(), customer=customer,
                    walk_in_name='' if customer else data['walk_in_name'],
                    payment_type=data['payment_type'], subtotal=subtotal, discount=discount,
                    discount_percentage=discount_percentage,
                    total=total, amount_paid=payment_amount, credit_amount=credit_amount,
                    created_by=request.user,
                )

                if customer and payment_amount > 0:
                    Payment.objects.create(customer=customer, sale=sale, amount=payment_amount,
                                           method=data['payment_method'])

                for product, quantity, line_total in prepared_items:
                    SaleItem.objects.create(
                        sale=sale, product=product, product_name=product.name,
                        product_variant=product.complete_variant_name,
                        unit_price=product.selling_price, purchase_cost=product.purchase_cost,
                        quantity=quantity, line_total=line_total,
                    )
                    product.available_stock -= quantity
                    product.save(update_fields=['available_stock', 'updated_at'])
                    StockTransaction.objects.create(product=product, quantity=-quantity,
                                                    transaction_type='sale',
                                                    notes=f'Sale {sale.bill_number}')
        except Product.DoesNotExist:
            raise ValidationError({'items': 'One or more products do not exist or are inactive.'})

        return Response({'id': sale.id, 'bill_number': sale.bill_number,
                         'total': sale.total, 'amount_paid': sale.amount_paid,
                         'credit_amount': sale.credit_amount,
                         'subtotal': sale.subtotal, 'discount_percentage': sale.discount_percentage,
                         'discount': sale.discount}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def reverse(self, request, pk=None):
        reason = request.data.get('reason', '').strip()
        if not reason:
            raise ValidationError({'reason': 'A reversal reason is required.'})
        return self._reverse_sale(pk, reason)

    def destroy(self, request, *args, **kwargs):
        sale = self.get_object()
        return self._reverse_sale(sale.id, 'Deleted from Sales History')

    def _reverse_sale(self, sale_id, reason):
        with transaction.atomic():
            sale = Sale.objects.select_for_update().select_related('customer').get(id=sale_id)
            if sale.is_reversed:
                raise ValidationError({'detail': 'This sale has already been deleted.'})
            for item in sale.items.select_related('product').select_for_update():
                if item.product_id:
                    product = Product.objects.select_for_update().get(id=item.product_id)
                    product.available_stock += item.quantity
                    product.save(update_fields=['available_stock', 'updated_at'])
                    StockTransaction.objects.create(
                        product=product,
                        quantity=item.quantity,
                        transaction_type='reversal',
                        notes=f'{reason}: {sale.bill_number}',
                    )
            sale.is_reversed = True
            sale.reversal_reason = reason
            sale.reversed_at = timezone.now()
            sale.save(update_fields=['is_reversed', 'reversal_reason', 'reversed_at'])
            sale.payments.update(is_reversed=True, reversal_reason=reason, reversed_at=timezone.now())
        return Response({'detail': 'Sale reversed and stock restored.'})


class PaymentView(APIView):
    def post(self, request):
        customer_id = request.data.get('customer')
        amount = Decimal(str(request.data.get('amount', '0')))
        method = request.data.get('method', 'cash')
        notes = request.data.get('notes', '')
        try:
            customer = Customer.objects.get(id=customer_id, is_active=True)
        except Customer.DoesNotExist:
            raise ValidationError({'customer': 'Customer not found.'})
        if amount <= 0:
            raise ValidationError({'amount': 'Payment amount must be greater than zero.'})

        sale_total = sum(
            (s.total for s in Sale.objects.filter(customer=customer, is_reversed=False)),
            Decimal('0'),
        )
        paid = sum(
            (p.amount for p in Payment.objects.filter(customer=customer, is_reversed=False)),
            Decimal('0'),
        )
        outstanding = max(sale_total - paid, Decimal('0'))
        if amount > outstanding:
            raise ValidationError({'amount': 'Payment cannot exceed the customer outstanding balance.'})
        with transaction.atomic():
            customer = Customer.objects.select_for_update().get(id=customer.id)
            sale_total = sum(
                (s.total for s in Sale.objects.select_for_update().filter(customer=customer, is_reversed=False)),
                Decimal('0'),
            )
            paid = sum(
                (p.amount for p in Payment.objects.select_for_update().filter(customer=customer, is_reversed=False)),
                Decimal('0'),
            )
            outstanding = max(sale_total - paid, Decimal('0'))
            if amount > outstanding:
                raise ValidationError({'amount': 'Payment cannot exceed the customer outstanding balance.'})
            payment = Payment.objects.create(customer=customer, amount=amount, method=method, notes=notes)
        return Response({'id': payment.id, 'amount': payment.amount,
                         'outstanding': outstanding - amount}, status=status.HTTP_201_CREATED)


class PaymentReverseView(APIView):
    def post(self, request, pk=None):
        try:
            with transaction.atomic():
                payment = Payment.objects.select_for_update().select_related('customer').get(
                    id=pk,
                    is_reversed=False,
                )
                payment.is_reversed = True
                payment.reversal_reason = request.data.get('reason', 'Deleted from Customer Khata').strip()
                payment.reversed_at = timezone.now()
                payment.save(update_fields=['is_reversed', 'reversal_reason', 'reversed_at'])
        except Payment.DoesNotExist:
            raise ValidationError({'detail': 'Payment not found or already reversed.'})
        sale_total = sum((s.total for s in Sale.objects.filter(customer=payment.customer, is_reversed=False)), Decimal('0'))
        paid = sum((p.amount for p in Payment.objects.filter(customer=payment.customer, is_reversed=False)), Decimal('0'))
        return Response({'detail': 'Payment reversed.', 'outstanding': max(sale_total - paid, Decimal('0'))})


class DashboardView(APIView):
    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        products = Product.objects.filter(is_active=True)
        sales = Sale.objects.filter(is_reversed=False)
        today_sales = sales.filter(created_at__date=today).aggregate(total=Sum('total'))['total'] or 0
        month_sales = sales.filter(created_at__date__gte=month_start).aggregate(total=Sum('total'))['total'] or 0

        paid = sum((p.amount for p in Payment.objects.filter(is_reversed=False)), Decimal('0'))
        credit = sum((s.total for s in sales), Decimal('0'))
        estimated_profit = Decimal('0')
        profit_available = True
        for item in SaleItem.objects.filter(sale__is_reversed=False):
            if item.purchase_cost is None:
                profit_available = False
            else:
                estimated_profit += (item.unit_price - item.purchase_cost) * item.quantity

        return Response({
            'total_products': products.count(),
            'total_stock_units': products.aggregate(total=Sum('available_stock'))['total'] or 0,
            'low_stock_products': sum(1 for p in products if p.low_stock),
            'out_of_stock_products': products.filter(available_stock=0).count(),
            'today_sales': today_sales,
            'monthly_sales': month_sales,
            'total_money_received': paid,
            'outstanding_credit': max(credit - paid, 0),
            'estimated_profit': estimated_profit if profit_available else None,
            'profit_status': 'available' if profit_available else 'incomplete',
            'recent_sales': [{
                'id': s.id, 'bill_number': s.bill_number, 'total': s.total,
                'created_at': s.created_at,
            } for s in sales.order_by('-created_at')[:5]],
            'low_stock': [{
                'id': p.id, 'name': p.name, 'strand_notation': p.strand_notation,
                'cable_size': p.cable_size, 'construction_type': p.construction_type,
                'colour': p.colour, 'available_stock': p.available_stock,
            } for p in products if p.low_stock][:10],
        })


class ReportsView(APIView):
    def get(self, request):
        start = request.query_params.get('start')
        end = request.query_params.get('end')
        sales = Sale.objects.filter(is_reversed=False)
        if start:
            sales = sales.filter(created_at__date__gte=start)
        if end:
            sales = sales.filter(created_at__date__lte=end)

        total_bills = sales.count()
        total_sales = sales.aggregate(total=Sum('total'))['total'] or Decimal('0')
        payments = Payment.objects.filter(is_reversed=False)
        if start:
            payments = payments.filter(created_at__date__gte=start)
        if end:
            payments = payments.filter(created_at__date__lte=end)
        cash_received = sum((p.amount for p in payments), Decimal('0'))
        sale_total = sum((s.total for s in sales), Decimal('0'))
        payments_for_report = Payment.objects.filter(is_reversed=False)
        if start:
            payments_for_report = payments_for_report.filter(created_at__date__gte=start)
        if end:
            payments_for_report = payments_for_report.filter(created_at__date__lte=end)
        report_payments = sum((p.amount for p in payments_for_report), Decimal('0'))
        outstanding = max(sale_total - report_payments, Decimal('0'))
        product_rows = {}
        profit = Decimal('0')
        profit_available = True
        for item in SaleItem.objects.filter(sale__in=sales):
            key = item.product_variant
            row = product_rows.setdefault(key, {'product': key, 'quantity': 0, 'sales': Decimal('0')})
            row['quantity'] += item.quantity
            row['sales'] += item.line_total
            if item.purchase_cost is None:
                profit_available = False
            else:
                profit += (item.unit_price - item.purchase_cost) * item.quantity

        return Response({
            'total_bills': total_bills,
            'total_sales': total_sales,
            'total_discount': sum((sale.discount for sale in sales), Decimal('0')),
            'cash_received': cash_received,
            'total_outstanding_credit': outstanding,
            'profit': profit if profit_available else None,
            'profit_status': 'available' if profit_available else 'incomplete',
            'product_sales': list(product_rows.values()),
        })
