from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
import logging

from .models import Customer
from .serializers import CustomerRegistrationSerializer, CustomerResponseSerializer

logger = logging.getLogger(__name__)


class RegisterCustomerView(APIView):
    """
    API endpoint for customer registration.
    POST /register
    """

    def post(self, request):
        """
        Register a new customer.
        """
        try:
            # Validate input data
            serializer = CustomerRegistrationSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'error': 'Validation failed',
                        'details': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            validated_data = serializer.validated_data

            # Calculate approved limit
            approved_limit = Customer.calculate_approved_limit(
                validated_data['monthly_income']
            )

            # Create customer
            with transaction.atomic():
                customer, created = Customer.objects.update_or_create(
                    phone_number=validated_data['phone_number'],
                    defaults={
                        'first_name': validated_data['first_name'],
                        'last_name': validated_data['last_name'],
                        'age': validated_data['age'],
                        'monthly_salary': validated_data['monthly_income'],
                        'approved_limit': approved_limit,
                        'current_debt': 0
                    }
                )
                
                if created:
                    logger.info(f"New customer registered: {customer.customer_id}")
                else:
                    logger.info(f"Customer updated: {customer.customer_id}")
            
            # Return response
            response_serializer = CustomerResponseSerializer(customer)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            logger.error(f"Error registering customer: {str(e)}")
            return Response(
                {
                    'error': 'Internal server error',
                    'message': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
