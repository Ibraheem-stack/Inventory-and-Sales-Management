from django.contrib.auth.models import User
from decimal import Decimal
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from customers.models import Customer
from inventory.models import Product
from .models import Sale, Payment


class SaleApiTests(APITestCase):
    def setUp(self):
        Product.objects.all().delete()
        self.user = User.objects.create_user(username='tester', password='StrongPass123!')
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
        self.product = Product.objects.create(
            name='Test Cable',
            strand_notation='3/0.29',
            cable_size='1.55',
            construction_type='2 Core Flat',
            colour='Red',
            selling_price='16911',
            purchase_cost='12000',
            available_stock=10,
        )
        self.customer = Customer.objects.create(full_name='Ali', phone='03001234567')

    def test_partial_sale_reduces_stock_and_creates_credit(self):
        response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'partial',
            'payment_amount': '5000',
            'discount': '0',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.available_stock, 8)
        self.assertEqual(str(response.data['credit_amount']), '28822.00')

    def test_sale_cannot_exceed_stock(self):
        response = self.client.post('/api/sales/', {
            'payment_type': 'cash',
            'items': [{'product': self.product.id, 'quantity': 11}],
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_selling_red_does_not_deduct_black_stock(self):
        black = Product.objects.create(
            name='3/0.29',
            strand_notation='3/0.29',
            cable_size='1.55',
            construction_type='2 Core Flat',
            colour='Black',
            selling_price='16911',
            available_stock=7,
        )
        response = self.client.post('/api/sales/', {
            'payment_type': 'cash',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        black.refresh_from_db()
        self.assertEqual(self.product.available_stock, 8)
        self.assertEqual(black.available_stock, 7)

    def test_percentage_discount_calculates_amount_and_final_total(self):
        response = self.client.post('/api/sales/', {
            'payment_type': 'cash',
            'discount_percentage': '20',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(str(response.data['subtotal']), '33822.00')
        self.assertEqual(str(response.data['discount']), '6764.40')
        self.assertEqual(str(response.data['discount_percentage']), '20.00')
        self.assertEqual(str(response.data['total']), '27057.60')

    def test_decimal_percentage_discount_is_supported(self):
        response = self.client.post('/api/sales/', {
            'payment_type': 'cash',
            'discount_percentage': '12.5',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(str(response.data['discount']), '2113.88')
        self.assertEqual(str(response.data['total']), '14797.12')

    def test_discount_percentage_must_be_between_zero_and_one_hundred(self):
        for percentage in ('-1', '101'):
            response = self.client.post('/api/sales/', {
                'payment_type': 'cash',
                'discount_percentage': percentage,
                'items': [{'product': self.product.id, 'quantity': 1}],
            }, format='json')
            self.assertEqual(response.status_code, 400)

    def test_partial_sale_payment_and_customer_ledger_balances(self):
        self.product.selling_price = '6000'
        self.product.save(update_fields=['selling_price'])
        response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'partial',
            'payment_amount': '2000',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        sale_id = response.data['id']
        sale = Sale.objects.get(id=sale_id)
        self.assertEqual(str(sale.total), '12000.00')
        self.assertEqual(str(sale.credit_amount), '10000.00')
        self.assertEqual(Payment.objects.filter(customer=self.customer, sale=sale).count(), 1)

        ledger = self.client.get(f'/api/customers/{self.customer.id}/ledger/')
        self.assertEqual(ledger.status_code, 200)
        self.assertEqual(str(ledger.data['outstanding']), '10000.00')

        payment_3000 = self.client.post('/api/sales/payments/', {
            'customer': self.customer.id,
            'amount': '3000',
            'method': 'cash',
            'notes': 'First instalment',
        }, format='json')
        self.assertEqual(payment_3000.status_code, 201)
        self.assertEqual(str(payment_3000.data['outstanding']), '7000.00')

        payment_7000 = self.client.post('/api/sales/payments/', {
            'customer': self.customer.id,
            'amount': '7000',
            'method': 'bank',
            'notes': 'Final instalment',
        }, format='json')
        self.assertEqual(payment_7000.status_code, 201)
        self.assertEqual(str(payment_7000.data['outstanding']), '0.00')

        ledger = self.client.get(f'/api/customers/{self.customer.id}/ledger/')
        self.assertEqual(Decimal(str(ledger.data['outstanding'])), Decimal('0'))
        purchase_events = [event for event in ledger.data['ledger'] if event['type'] == 'purchase']
        payment_events = [event for event in ledger.data['ledger'] if event['type'] == 'payment']
        self.assertEqual(len(purchase_events), 1)
        self.assertEqual(len(payment_events), 3)

    def test_payment_cannot_exceed_outstanding(self):
        self.product.selling_price = '6000'
        self.product.save(update_fields=['selling_price'])
        sale_response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'credit',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(sale_response.status_code, 201)
        payment_response = self.client.post('/api/sales/payments/', {
            'customer': self.customer.id,
            'amount': '12001',
            'method': 'cash',
        }, format='json')
        self.assertEqual(payment_response.status_code, 400)

    def test_cash_sale_without_customer_details(self):
        response = self.client.post('/api/sales/', {
            'payment_type': 'cash',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        sale = Sale.objects.get(id=response.data['id'])
        self.assertIsNone(sale.customer)

    def test_partial_sale_registers_new_customer_without_duplicate(self):
        before = Customer.objects.count()
        response = self.client.post('/api/sales/', {
            'payment_type': 'partial',
            'payment_amount': '2000',
            'discount_percentage': '0',
            'customer_name': 'Bilal',
            'customer_phone': '0321-1234567',
            'customer_address': 'Test Address',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Customer.objects.count(), before + 1)
        sale = Sale.objects.get(id=response.data['id'])
        self.assertEqual(sale.customer.full_name, 'Bilal')
        self.assertEqual(str(sale.credit_amount), '31822.00')

        repeat = self.client.post('/api/sales/', {
            'payment_type': 'partial',
            'payment_amount': '1000',
            'customer_name': 'Bilal',
            'customer_phone': '03211234567',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(repeat.status_code, 201)
        repeat_sale = Sale.objects.get(id=repeat.data['id'])
        self.assertEqual(repeat_sale.customer_id, sale.customer_id)
        self.assertEqual(Customer.objects.count(), before + 1)

    def test_full_udhaar_registers_new_customer_and_sets_full_credit(self):
        before = Customer.objects.count()
        response = self.client.post('/api/sales/', {
            'payment_type': 'credit',
            'discount_percentage': '0',
            'customer_name': 'Usman',
            'customer_phone': '03111234567',
            'customer_address': '',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Customer.objects.count(), before + 1)
        sale = Sale.objects.get(id=response.data['id'])
        self.assertEqual(str(sale.amount_paid), '0.00')
        self.assertEqual(str(sale.credit_amount), '16911.00')
        self.assertEqual(Payment.objects.filter(sale=sale).count(), 0)

    def test_credit_sale_with_existing_customer_links_without_duplicate(self):
        before = Customer.objects.count()
        response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'credit',
            'customer_name': self.customer.full_name,
            'customer_phone': self.customer.phone,
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Customer.objects.count(), before)
        sale = Sale.objects.get(id=response.data['id'])
        self.assertEqual(sale.customer_id, self.customer.id)

    def test_credit_sale_requires_name_and_phone(self):
        response = self.client.post('/api/sales/', {
            'payment_type': 'credit',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(response.status_code, 400)

    def test_delete_partial_sale_restores_stock_and_reverses_initial_payment(self):
        create_response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'partial',
            'payment_amount': '5000',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(create_response.status_code, 201)
        sale = Sale.objects.get(id=create_response.data['id'])
        self.assertEqual(Payment.objects.filter(sale=sale, is_reversed=False).count(), 1)

        delete_response = self.client.delete(f'/api/sales/{sale.id}/')
        self.assertEqual(delete_response.status_code, 200)
        sale.refresh_from_db()
        self.product.refresh_from_db()
        self.assertTrue(sale.is_reversed)
        self.assertEqual(self.product.available_stock, 10)
        self.assertEqual(Payment.objects.filter(sale=sale, is_reversed=True).count(), 1)
        ledger = self.client.get(f'/api/customers/{self.customer.id}/ledger/')
        self.assertEqual(Decimal(str(ledger.data['outstanding'])), Decimal('0'))

    def test_delete_standalone_payment_reincreases_customer_outstanding(self):
        create_response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'credit',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        self.assertEqual(create_response.status_code, 201)
        sale = Sale.objects.get(id=create_response.data['id'])

        receive_response = self.client.post('/api/sales/payments/', {
            'customer': self.customer.id,
            'amount': '3000',
            'method': 'cash',
        }, format='json')
        self.assertEqual(receive_response.status_code, 201)
        payment_id = receive_response.data['id']

        reverse_response = self.client.post(
            f'/api/sales/payments/{payment_id}/reverse/',
            {'reason': 'Deleted test payment'},
            format='json',
        )
        self.assertEqual(reverse_response.status_code, 200)
        payment = Payment.objects.get(id=payment_id)
        self.assertTrue(payment.is_reversed)
        outstanding = reverse_response.data['outstanding']
        self.assertEqual(str(outstanding), str(sale.total))

    def test_sales_history_search_by_customer_phone_name_and_invoice(self):
        self.customer.full_name = 'Ali Khan'
        self.customer.save(update_fields=['full_name'])
        full_name_sale = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'cash',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(full_name_sale.status_code, 201)
        bill_number = Sale.objects.get(id=full_name_sale.data['id']).bill_number

        for query in ('Ali', 'Ali Khan', '03001234567', bill_number):
            response = self.client.get('/api/sales/', {'search': query})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.data), 1)

    def test_sales_history_search_supports_walk_in_customer(self):
        create_response = self.client.post('/api/sales/', {
            'walk_in_name': 'Walk-in Ahmed',
            'payment_type': 'cash',
            'discount_percentage': '0',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        self.assertEqual(create_response.status_code, 201)

        response = self.client.get('/api/sales/', {'search': 'ahmed'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['walk_in_name'], 'Walk-in Ahmed')

    def test_invoice_print_cash_discount_and_credit_calculations(self):
        walk_in = self.client.post('/api/sales/', {
            'walk_in_name': 'Walk-in Cash',
            'payment_type': 'cash',
            'discount_percentage': '10',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        walk_in_sale = Sale.objects.get(id=walk_in.data['id'])
        final_amount = Decimal(str(walk_in_sale.total))
        invoice = self.client.get(f'/api/sales/{walk_in_sale.id}/')
        self.assertEqual(Decimal(str(invoice.data['discount'])), Decimal(str(walk_in_sale.discount)))
        self.assertEqual(Decimal(str(invoice.data['advance'])), final_amount)
        self.assertEqual(Decimal(str(invoice.data['payable'])), Decimal('0'))
        self.assertEqual(Decimal(str(invoice.data['subtotal'])), Decimal('16911.00'))
        self.assertEqual(Decimal(str(invoice.data['discount'])), Decimal('1691.10'))
        self.assertEqual(Decimal(str(invoice.data['advance'])), Decimal('15219.90'))

        credit = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'credit',
            'discount_percentage': '10',
            'items': [{'product': self.product.id, 'quantity': 1}],
        }, format='json')
        credit_sale = Sale.objects.get(id=credit.data['id'])
        invoice = self.client.get(f'/api/sales/{credit_sale.id}/')
        self.assertEqual(Decimal(str(invoice.data['advance'])), Decimal('0'))
        self.assertEqual(Decimal(str(invoice.data['payable'])), Decimal(str(credit_sale.total)))

    def test_invoice_print_partial_and_later_payment_calculations(self):
        sale_response = self.client.post('/api/sales/', {
            'customer': self.customer.id,
            'payment_type': 'partial',
            'payment_amount': '5000',
            'discount_percentage': '10',
            'items': [{'product': self.product.id, 'quantity': 2}],
        }, format='json')
        sale = Sale.objects.get(id=sale_response.data['id'])
        initial_invoice = self.client.get(f'/api/sales/{sale.id}/')
        self.assertEqual(Decimal(str(initial_invoice.data['advance'])), Decimal('5000'))
        self.assertEqual(
            Decimal(str(initial_invoice.data['payable'])),
            Decimal(str(sale.total)) - Decimal('5000'),
        )

        later = self.client.post('/api/sales/payments/', {
            'customer': self.customer.id,
            'amount': '3000',
            'method': 'cash',
        }, format='json')
        self.assertEqual(later.status_code, 201)

        later_invoice = self.client.get(f'/api/sales/{sale.id}/')
        self.assertEqual(Decimal(str(later_invoice.data['advance'])), Decimal('8000'))
        self.assertEqual(
            Decimal(str(later_invoice.data['payable'])),
            Decimal(str(sale.total)) - Decimal('8000'),
        )
