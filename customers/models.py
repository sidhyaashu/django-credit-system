from django.db import models


class Customer(models.Model):
    """
    Customer model storing customer information and credit details.
    """
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    age = models.IntegerField(null=True, blank=True)
    phone_number = models.BigIntegerField()
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2)
    approved_limit = models.DecimalField(max_digits=12, decimal_places=2)
    current_debt = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customers'
        ordering = ['-customer_id']

    def __str__(self):
        return f"{self.first_name} {self.last_name} (ID: {self.customer_id})"

    @staticmethod
    def calculate_approved_limit(monthly_salary):
        """
        Calculate approved limit as 36 * monthly_salary, rounded to nearest lakh.
        1 lakh = 100,000
        """
        limit = 36 * float(monthly_salary)
        # Round to nearest lakh (100,000)
        rounded_limit = round(limit / 100000) * 100000
        return rounded_limit
