from django.db import models
from customers.models import Customer
from django.utils import timezone


class Loan(models.Model):
    """
    Loan model storing loan information.
    """
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2)
    tenure = models.IntegerField(help_text="Loan tenure in months")
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    monthly_repayment = models.DecimalField(max_digits=12, decimal_places=2, help_text="EMI amount")
    emis_paid_on_time = models.IntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True, help_text="Whether loan is currently active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'loans'
        ordering = ['-loan_id']
        indexes = [
            models.Index(fields=['customer', 'is_active']),
            models.Index(fields=['start_date', 'end_date']),
        ]

    def __str__(self):
        return f"Loan {self.loan_id} - Customer {self.customer.customer_id} - ₹{self.loan_amount}"

    @property
    def repayments_left(self):
        """
        Calculate number of EMIs remaining based on current date.
        """
        from dateutil.relativedelta import relativedelta
        
        if not self.is_active or timezone.now().date() >= self.end_date:
            return 0
        
        # Calculate months between now and end_date
        today = timezone.now().date()
        diff = relativedelta(self.end_date, today)
        
        # Total months left = years*12 + months
        months_left = diff.years * 12 + diff.months
        
        # If there are remaining days in the month, count it as a partial month if needed
        # But usually in EMIs, it's just the integer count of remaining periods
        return max(0, months_left)
