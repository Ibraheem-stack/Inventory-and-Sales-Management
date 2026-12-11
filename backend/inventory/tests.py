from django.contrib.auth.models import User
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Product


class ColourVariantApiTests(APITestCase):
    def setUp(self):
        Product.objects.all().delete()
        user = User.objects.create_user(username='inventory-tester', password='StrongPass123!')
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        self.red = Product.objects.create(
            name='3/0.29',
            strand_notation='3/0.29',
            cable_size='1.55',
            construction_type='2 Core Flat',
            colour='Red',
            selling_price='16911',
            available_stock=4,
        )
        self.black = Product.objects.create(
            name='3/0.29',
            strand_notation='3/0.29',
            cable_size='1.55',
            construction_type='2 Core Flat',
            colour='Black',
            selling_price='16911',
            available_stock=9,
        )

    def test_receive_stock_affects_only_selected_colour(self):
        response = self.client.post(
            f'/api/inventory/products/{self.red.id}/add_stock/',
            {'quantity': 3},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.red.refresh_from_db()
        self.black.refresh_from_db()
        self.assertEqual(self.red.available_stock, 7)
        self.assertEqual(self.black.available_stock, 9)

    def test_variant_search_supports_strand_construction_and_colour(self):
        response = self.client.get(
            '/api/inventory/products/',
            {'search': '3/0.29 Black 2 Core Flat'},
        )
        self.assertEqual(response.status_code, 200)

    def test_catalogue_price_uses_selected_strand_and_construction(self):
        response = self.client.get(
            '/api/inventory/products/catalogue_price/',
            {'strand_notation': '3/0.29', 'construction_type': '2 Core Flat'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(str(response.data['catalogue_price']), '16911')

        response = self.client.get(
            '/api/inventory/products/catalogue_price/',
            {'strand_notation': '3/0.29', 'construction_type': '3 Core Round'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(str(response.data['catalogue_price']), '25878')

    def test_missing_catalogue_price_is_not_inherited(self):
        response = self.client.get(
            '/api/inventory/products/catalogue_price/',
            {'strand_notation': '19/0.44', 'construction_type': '3 Core Round'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data['catalogue_price'])

    def test_apply_suggested_price_updates_after_construction_change(self):
        response = self.client.patch(
            f'/api/inventory/products/{self.red.id}/',
            {
                'construction_type': '3 Core Round',
                'apply_suggested_price': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.red.refresh_from_db()
        self.assertEqual(str(self.red.catalogue_price), '25878.00')
        self.assertEqual(str(self.red.selling_price), '25878.00')

    def test_custom_selling_price_is_preserved_when_not_applying_suggestion(self):
        response = self.client.patch(
            f'/api/inventory/products/{self.red.id}/',
            {
                'construction_type': '3 Core Round',
                'catalogue_price': '25878',
                'selling_price': '26000',
                'apply_suggested_price': False,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.red.refresh_from_db()
        self.assertEqual(str(self.red.selling_price), '26000.00')
        self.assertEqual(str(self.red.catalogue_price), '25878.00')

    def test_change_2_core_to_3_core_and_back_updates_suggested_price(self):
        round_response = self.client.patch(
            f'/api/inventory/products/{self.red.id}/',
            {'construction_type': '3 Core Round', 'apply_suggested_price': True},
            format='json',
        )
        self.assertEqual(round_response.status_code, 200)
        self.red.refresh_from_db()
        self.assertEqual(str(self.red.selling_price), '25878.00')

        flat_response = self.client.patch(
            f'/api/inventory/products/{self.red.id}/',
            {'construction_type': '2 Core Flat', 'apply_suggested_price': True},
            format='json',
        )
        self.assertEqual(flat_response.status_code, 200)
        self.red.refresh_from_db()
        self.assertEqual(str(self.red.selling_price), '16911.00')

    def test_apply_suggested_price_clears_missing_catalogue_price(self):
        response = self.client.patch(
            f'/api/inventory/products/{self.red.id}/',
            {
                'strand_notation': '19/0.44',
                'cable_size': '20',
                'construction_type': '3 Core Round',
                'selling_price': '16911',
                'apply_suggested_price': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.red.refresh_from_db()
        self.assertIsNone(self.red.selling_price)
        self.assertIsNone(self.red.catalogue_price)
