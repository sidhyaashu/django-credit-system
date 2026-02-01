from rest_framework import serializers
from .models import Customer


class CustomerRegistrationSerializer(serializers.Serializer):
    """
    Serializer for customer registration input.
    """
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    age = serializers.IntegerField(min_value=18, max_value=100)
    monthly_income = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    phone_number = serializers.IntegerField(min_value=1000000000, max_value=9999999999)

    def validate_phone_number(self, value):
        """
        Validate phone number is unique.
        """
        if Customer.objects.filter(phone_number=value).exists():
            raise serializers.ValidationError("A customer with this phone number already exists.")
        return value


class CustomerResponseSerializer(serializers.ModelSerializer):
    """
    Serializer for customer response.
    """
    name = serializers.SerializerMethodField()
    monthly_income = serializers.DecimalField(source='monthly_salary', max_digits=12, decimal_places=2)

    class Meta:
        model = Customer
        fields = ['customer_id', 'name', 'age', 'monthly_income', 'approved_limit', 'phone_number']

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"
