from django.db import transaction

from django.core.management.base import BaseCommand

from inventory.models import Product, StockTransaction


class Command(BaseCommand):
    help = 'Sets every existing product variant to exactly 50 test coils.'

    def handle(self, *args, **options):
        updated = 0
        transaction_count = 0

        with transaction.atomic():
            products = list(Product.objects.all().select_for_update())
            for product in products:
                difference = 50 - product.available_stock
                if difference == 0:
                    continue

                product.available_stock = 50
                product.save(update_fields=['available_stock', 'updated_at'])
                StockTransaction.objects.create(
                    product=product,
                    quantity=difference,
                    transaction_type='adjustment',
                    notes='One-time development test stock set to 50 coils',
                )
                updated += 1
                transaction_count += 1

        variants = Product.objects.count()
        at_target = Product.objects.filter(available_stock=50).count()
        duplicates = variants - Product.objects.values(
            'strand_notation',
            'construction_type',
            'colour',
        ).distinct().count()

        self.stdout.write(self.style.SUCCESS(
            f'Updated {updated} product variant(s); '
            f'{transaction_count} stock adjustment(s) recorded.'
        ))
        self.stdout.write(
            f'Variants: {variants}; variants at exactly 50 coils: {at_target}; '
            f'duplicate variants: {duplicates}.'
        )
