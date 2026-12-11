from django.db import migrations, models


CATALOGUE = [
    ('1/0.44', '1.0', '5670', '13446', '24404', '32599', '5 A'),
    ('3/0.29', '1.55', '7083', '16911', '25878', '34026', '10 A'),
    ('3/0.36', '1.55', '10192', '25878', '37899', '50937', '15 A'),
    ('7/0.29', '2.5', '15333', '34229', '53243', '72260', '20 A'),
    ('7/0.36', '4.0', '21111', '48242', '76488', '102189', '28 A'),
    ('7/0.44', '6.0', '31222', '72012', '116101', '156701', '36 A'),
    ('7/0.52', '10.0', '51444', '109339', '171142', '228187', '43 A'),
    ('7/0.64', '16.0', '75778', '160049', '246526', '329603', '53 A'),
    ('19/0.44', '20', '101414', None, None, None, '60 A'),
]

CONSTRUCTIONS = ['Bare Core', '2 Core Flat', '3 Core Round', '4 Core Round']
COLOURS = ['Red', 'Black', 'White', 'Yellow', 'Green', 'Blue']

LEGACY_SIZE_TO_STRAND = {
    '1.0': '1/0.44',
    '1.5': '3/0.29',
    '1.55': '3/0.36',
    '2.5': '7/0.29',
    '4.0': '7/0.36',
    '6.0': '7/0.44',
    '10.0': '7/0.52',
    '16.0': '7/0.64',
    '20': '19/0.44',
}


def migrate_variants(apps, schema_editor):
    Product = apps.get_model('inventory', 'Product')

    for product in Product.objects.all():
        strand = LEGACY_SIZE_TO_STRAND.get(product.cable_size)
        if not strand:
            continue
        catalogue = next((row for row in CATALOGUE if row[0] == strand), None)
        if not catalogue:
            continue

        secondary_size = catalogue[1]
        construction = 'Bare Core' if product.construction_type in (
            'PVC Insulated Bare Copper',
            'Bare Core',
        ) else product.construction_type

        product.strand_notation = strand
        product.cable_size = secondary_size
        product.construction_type = construction
        product.colour = 'Red'
        product.name = strand
        product.current_rating = catalogue[6]
        product.save(update_fields=[
            'strand_notation', 'cable_size', 'construction_type', 'colour',
            'name', 'current_rating',
        ])

    for strand, secondary_size, bare, core2, core3, core4, rating in CATALOGUE:
        prices = [bare, core2, core3, core4]
        for construction, price in zip(CONSTRUCTIONS, prices):
            for colour in COLOURS:
                product, _ = Product.objects.get_or_create(
                    strand_notation=strand,
                    construction_type=construction,
                    colour=colour,
                    defaults={
                        'name': strand,
                        'cable_size': secondary_size,
                        'current_rating': rating,
                        'catalogue_price': price,
                        'selling_price': price,
                    },
                )
                if product.cable_size != secondary_size:
                    product.cable_size = secondary_size
                if product.name != strand:
                    product.name = strand
                if product.current_rating != rating:
                    product.current_rating = rating
                if product.catalogue_price is None and price is not None:
                    product.catalogue_price = price
                if product.selling_price is None and price is not None:
                    product.selling_price = price
                product.save(update_fields=[
                    'cable_size', 'name', 'current_rating',
                    'catalogue_price', 'selling_price',
                ])


class Migration(migrations.Migration):
    dependencies = [
        ('inventory', '0002_remove_product_unique_cable_size_construction_and_more'),
    ]

    operations = [
        migrations.RunPython(migrate_variants, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='product',
            constraint=models.UniqueConstraint(fields=('strand_notation', 'construction_type', 'colour'), name='unique_strand_construction_colour'),
        ),
    ]
