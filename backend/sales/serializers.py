from rest_framework import serializers


class SaleItemInputSerializer(serializers.Serializer):
    product = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class SaleCreateSerializer(serializers.Serializer):
    customer = serializers.IntegerField(required=False, allow_null=True)
    customer_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    customer_phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    customer_address = serializers.CharField(required=False, allow_blank=True)
    walk_in_name = serializers.CharField(required=False, allow_blank=True, default='Walk-in Customer')
    payment_type = serializers.ChoiceField(choices=['cash', 'credit', 'partial'])
    payment_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, default=0)
    discount_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, default=0, min_value=0, max_value=100)
    payment_method = serializers.CharField(required=False, default='cash')
    items = SaleItemInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError('At least one product is required.')
        return value
