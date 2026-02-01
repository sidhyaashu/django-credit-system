from django.test import TestCase
from decimal import Decimal
from customers.models import Customer
from loans.models import Loan
from loans.services.credit_score import calculate_credit_score
from loans.services.eligibility import check_loan_eligibility
from loans.services.emi_calculator import calculate_emi
from django.utils import timezone
from datetime import date, timedelta


class CreditSystemLogicTest(TestCase):
    def setUp(self):
        # Create a test customer
        self.customer = Customer.objects.create(
            customer_id=1,
            first_name="Test",
            last_name="User",
            age=30,
            phone_number=9876543210,
            monthly_salary=50000,
            approved_limit=1800000,
            current_debt=0
        )

    def test_approved_limit_calculation(self):
        """Test the 36x salary rounded to nearest lakh rule."""
        salary = 50000
        expected_limit = 1800000  # 36 * 50000
        self.assertEqual(Customer.calculate_approved_limit(salary), expected_limit)
        
        salary_2 = 25500
        # 36 * 25500 = 918,000 -> rounded to nearest lakh is 900,000
        self.assertEqual(Customer.calculate_approved_limit(salary_2), 900000)

    def test_emi_calculation(self):
        """Test compound interest EMI calculation."""
        # Principal=100000, Rate=12%, Tenure=12 months
        # Manual calculation: 100000 * 0.01 * (1.01^12) / (1.01^12 - 1) ≈ 8884.88
        emi = calculate_emi(100000, 12, 12)
        self.assertEqual(emi, 8884.88)

    def test_credit_score_zero_debt_limit(self):
        """Test that score is 0 if sum(current_loans) > approved_limit."""
        # Create active loans totaling more than 1.8M
        Loan.objects.create(
            loan_id=101,
            customer=self.customer,
            loan_amount=2000000,
            tenure=12,
            interest_rate=12,
            monthly_repayment=177694,
            emis_paid_on_time=0,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=365),
            is_active=True
        )
        
        score_data = calculate_credit_score(self.customer)
        self.assertEqual(score_data['credit_score'], 0)

    def test_eligibility_interest_correction(self):
        """Test that interest rate is corrected based on score slabs."""
        # Score > 50 scenario (mocking logic by giving some history)
        # For this test, we just set a baseline score behavior
        # Let's ensure score is > 50
        # Default with no history gives payment_history=20, loans=0, current=15, volume=5, debt=10 = 50
        # We need > 50. Let's add a past loan with good history.
        Loan.objects.create(
            loan_id=102,
            customer=self.customer,
            loan_amount=100000,
            tenure=12,
            interest_rate=10,
            monthly_repayment=8884,
            emis_paid_on_time=12,
            start_date=date(2023, 1, 1),
            end_date=date(2023, 12, 31),
            is_active=False
        )
        
        # Check eligibility with low interest rate (5%)
        # It should correct it to the slab rate if needed
        eligibility = check_loan_eligibility(self.customer, 100000, 5, 12)
        
        # If score is between 30 and 50, rate should be 12
        if 30 < eligibility['credit_score'] <= 50:
            self.assertEqual(eligibility['corrected_interest_rate'], 12)
        elif eligibility['credit_score'] > 50:
            self.assertEqual(eligibility['corrected_interest_rate'], 5)

    def test_rejection_on_monthly_emi_limit(self):
        """Test rejection if total EMIs > 50% of monthly salary."""
        # Salary is 50,000. 50% is 25,000.
        # Create an existing active loan with 20,000 EMI
        Loan.objects.create(
            loan_id=103,
            customer=self.customer,
            loan_amount=200000,
            tenure=12,
            interest_rate=12,
            monthly_repayment=20000,
            emis_paid_on_time=0,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=365),
            is_active=True
        )
        
        # Request a new loan that would result in EMI > 5000 (making total > 25000)
        eligibility = check_loan_eligibility(self.customer, 100000, 15, 12)
        self.assertFalse(eligibility['approved'])
        self.assertIn("exceeds 50% of monthly salary", eligibility['rejection_reason'])
