from django.core.management.base import BaseCommand
from inventory.catalogue import CATALOGUE, CONSTRUCTION_PRICES
from inventory.models import Product


CONSTRUCTIONS = list(CONSTRUCTION_PRICES)
COLOURS = ['Red', 'Black', 'White', 'Yellow', 'Green', 'Blue']


class Command(BaseCommand):
    help = 'Seeds the SC PAK cable catalogue without creating duplicates.'

    def handle(self, *args, **options):
        created = 0
        for strand, catalogue_row in CATALOGUE.items():
            cable_size, bare, core2, core3, core4, rating = catalogue_row
            prices = [bare, core2, core3, core4]
            for construction, price in zip(CONSTRUCTIONS, prices):
                for colour in COLOURS:
                    product, was_created = Product.objects.get_or_create(
                        strand_notation=strand,
                        construction_type=construction,
                        colour=colour,
                        defaults={
                            'name': strand,
                            'cable_size': cable_size,
                            'current_rating': rating,
                            'catalogue_price': price,
                            'selling_price': price,
                        },
                    )
                    if was_created:
                        created += 1
        self.stdout.write(self.style.SUCCESS(f'Seed complete. Created {created} catalogue products.'))
