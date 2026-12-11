from rest_framework import serializers
from .models import Product
from .catalogue import get_catalogue_price


class ProductSerializer(serializers.ModelSerializer):
    low_stock = serializers.BooleanField(read_only=True)
    complete_variant_name = serializers.CharField(read_only=True)
    apply_suggested_price = serializers.BooleanField(required=False, write_only=True)

    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ['available_stock']

    def validate(self, attrs):
        for field in ('selling_price', 'purchase_cost', 'catalogue_price'):
            if attrs.get(field) is not None and attrs[field] < 0:
                raise serializers.ValidationError({field: f'{field.replace("_", " ").title()} cannot be negative.'})
        apply_suggested = attrs.pop('apply_suggested_price', False)
        if apply_suggested:
            strand = attrs.get('strand_notation', getattr(self.instance, 'strand_notation', None))
            construction = attrs.get('construction_type', getattr(self.instance, 'construction_type', None))
            suggested = get_catalogue_price(strand, construction)
            if suggested is None:
                attrs['catalogue_price'] = None
                attrs['selling_price'] = None
            else:
                attrs['catalogue_price'] = suggested
                attrs['selling_price'] = suggested
        return attrs
