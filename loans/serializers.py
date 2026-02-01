from rest_framework import serializers
from .models import Loan
from customers.models import Customer


class LoanEligibilityRequestSerializer(serializers.Serializer):
    """
    Serializer for loan eligibility check request.
    """
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    tenure = serializers.IntegerField(min_value=1, max_value=360)

    def validate_customer_id(self, value):
        """Validate that customer exists."""
        if not Customer.objects.filter(customer_id=value).exists():
            raise serializers.ValidationError("Customer not found")
        return value


class LoanEligibilityResponseSerializer(serializers.Serializer):
    """
    Serializer for loan eligibility check response.
    """
    customer_id = serializers.IntegerField()
    approval = serializers.BooleanField()
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    corrected_interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2)
    tenure = serializers.IntegerField()
    monthly_installment = serializers.DecimalField(max_digits=12, decimal_places=2)


class CreateLoanRequestSerializer(serializers.Serializer):
    """
    Serializer for create loan request.
    """
    customer_id = serializers.IntegerField()
    loan_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    tenure = serializers.IntegerField(min_value=1, max_value=360)

    def validate_customer_id(self, value):
        """Validate that customer exists."""
        if not Customer.objects.filter(customer_id=value).exists():
            raise serializers.ValidationError("Customer not found")
        return value


class CreateLoanResponseSerializer(serializers.Serializer):
    """
    Serializer for create loan response.
    """
    loan_id = serializers.IntegerField(allow_null=True)
    customer_id = serializers.IntegerField()
    loan_approved = serializers.BooleanField()
    message = serializers.CharField()
    monthly_installment = serializers.DecimalField(max_digits=12, decimal_places=2)


class CustomerBriefSerializer(serializers.ModelSerializer):
    """
    Brief customer information for loan details.
    """
    id = serializers.IntegerField(source='customer_id')
    phone_number = serializers.IntegerField()
    
    class Meta:
        model = Customer
        fields = ['id', 'first_name', 'last_name', 'phone_number', 'age']


class LoanDetailSerializer(serializers.ModelSerializer):
    """
    Detailed loan information with customer details.
    """
    customer = CustomerBriefSerializer(read_only=True)
    
    class Meta:
        model = Loan
        fields = ['loan_id', 'customer', 'loan_amount', 'interest_rate', 'monthly_repayment', 'tenure']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Rename monthly_repayment to monthly_installment
        data['monthly_installment'] = data.pop('monthly_repayment')
        return data


class LoanListItemSerializer(serializers.ModelSerializer):
    """
    Serializer for individual loan in customer loans list.
    """
    repayments_left = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Loan
        fields = ['loan_id', 'loan_amount', 'interest_rate', 'monthly_repayment', 'repayments_left']
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Rename monthly_repayment to monthly_installment
        data['monthly_installment'] = data.pop('monthly_repayment')
        return data
