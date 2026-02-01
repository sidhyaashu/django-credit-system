from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from dateutil.relativedelta import relativedelta
import logging

from customers.models import Customer
from .models import Loan
from .serializers import (
    LoanEligibilityRequestSerializer,
    LoanEligibilityResponseSerializer,
    CreateLoanRequestSerializer,
    CreateLoanResponseSerializer,
    LoanDetailSerializer,
    LoanListItemSerializer,
)
from .services.eligibility import check_loan_eligibility
from .services.emi_calculator import calculate_emi

logger = logging.getLogger(__name__)


class CheckEligibilityView(APIView):
    """
    API endpoint to check loan eligibility.
    POST /check-eligibility
    """

    def post(self, request):
        """
        Check if customer is eligible for a loan.
        """
        try:
            # Validate input
            serializer = LoanEligibilityRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'error': 'Validation failed',
                        'details': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            validated_data = serializer.validated_data
            customer = Customer.objects.get(customer_id=validated_data['customer_id'])

            # Check eligibility
            eligibility_result = check_loan_eligibility(
                customer=customer,
                loan_amount=validated_data['loan_amount'],
                interest_rate=validated_data['interest_rate'],
                tenure=validated_data['tenure']
            )

            # Prepare response
            response_data = {
                'customer_id': customer.customer_id,
                'approval': eligibility_result['approved'],
                'interest_rate': eligibility_result['interest_rate'],
                'corrected_interest_rate': eligibility_result['corrected_interest_rate'],
                'tenure': eligibility_result['tenure'],
                'monthly_installment': eligibility_result['monthly_installment'],
            }

            # Log the result
            logger.info(
                f"Eligibility check for customer {customer.customer_id}: "
                f"{'Approved' if eligibility_result['approved'] else 'Rejected'} "
                f"(Credit Score: {eligibility_result['credit_score']})"
            )

            return Response(response_data, status=status.HTTP_200_OK)

        except Customer.DoesNotExist:
            return Response(
                {'error': 'Customer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error checking eligibility: {str(e)}")
            return Response(
                {
                    'error': 'Internal server error',
                    'message': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CreateLoanView(APIView):
    """
    API endpoint to create a new loan.
    POST /create-loan
    """

    def post(self, request):
        """
        Create a new loan after eligibility check.
        """
        try:
            # Validate input
            serializer = CreateLoanRequestSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    {
                        'error': 'Validation failed',
                        'details': serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            validated_data = serializer.validated_data
            customer = Customer.objects.get(customer_id=validated_data['customer_id'])

            # Check eligibility
            eligibility_result = check_loan_eligibility(
                customer=customer,
                loan_amount=validated_data['loan_amount'],
                interest_rate=validated_data['interest_rate'],
                tenure=validated_data['tenure']
            )

            if not eligibility_result['approved']:
                # Loan rejected
                response_data = {
                    'loan_id': None,
                    'customer_id': customer.customer_id,
                    'loan_approved': False,
                    'message': eligibility_result.get('rejection_reason', 'Loan not approved based on credit criteria'),
                    'monthly_installment': eligibility_result['monthly_installment'],
                }
                return Response(response_data, status=status.HTTP_200_OK)

            # Loan approved - create it
            with transaction.atomic():
                # Use corrected interest rate
                final_interest_rate = eligibility_result['corrected_interest_rate']
                monthly_emi = calculate_emi(
                    validated_data['loan_amount'],
                    final_interest_rate,
                    validated_data['tenure']
                )

                # Calculate start and end dates
                start_date = timezone.now().date()
                end_date = start_date + relativedelta(months=validated_data['tenure'])

                # Create loan
                loan = Loan.objects.create(
                    customer=customer,
                    loan_amount=validated_data['loan_amount'],
                    tenure=validated_data['tenure'],
                    interest_rate=final_interest_rate,
                    monthly_repayment=monthly_emi,
                    emis_paid_on_time=0,
                    start_date=start_date,
                    end_date=end_date,
                    is_active=True
                )

                # Update customer's current debt
                customer.current_debt += validated_data['loan_amount']
                customer.save()

            response_data = {
                'loan_id': loan.loan_id,
                'customer_id': customer.customer_id,
                'loan_approved': True,
                'message': 'Loan approved successfully',
                'monthly_installment': float(monthly_emi),
            }

            logger.info(f"Loan {loan.loan_id} created for customer {customer.customer_id}")
            return Response(response_data, status=status.HTTP_201_CREATED)

        except Customer.DoesNotExist:
            return Response(
                {'error': 'Customer not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error creating loan: {str(e)}")
            return Response(
                {
                    'error': 'Internal server error',
                    'message': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ViewLoanView(APIView):
    """
    API endpoint to view a specific loan.
    GET /view-loan/<loan_id>
    """

    def get(self, request, loan_id):
        """
        Get details of a specific loan.
        """
        try:
            loan = get_object_or_404(Loan, loan_id=loan_id)
            serializer = LoanDetailSerializer(loan)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error viewing loan {loan_id}: {str(e)}")
            return Response(
                {
                    'error': 'Internal server error',
                    'message': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ViewCustomerLoansView(APIView):
    """
    API endpoint to view all loans for a customer.
    GET /view-loans/<customer_id>
    """

    def get(self, request, customer_id):
        """
        Get all active loans for a customer.
        """
        try:
            customer = get_object_or_404(Customer, customer_id=customer_id)
            loans = Loan.objects.filter(customer=customer, is_active=True)
            serializer = LoanListItemSerializer(loans, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error viewing loans for customer {customer_id}: {str(e)}")
            return Response(
                {
                    'error': 'Internal server error',
                    'message': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
