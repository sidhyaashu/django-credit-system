from django.contrib import admin
from .models import Loan


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ['loan_id', 'customer', 'loan_amount', 'interest_rate', 'tenure', 'monthly_repayment', 'is_active', 'start_date', 'end_date']
    list_filter = ['is_active', 'start_date', 'interest_rate']
    search_fields = ['loan_id', 'customer__first_name', 'customer__last_name']
    readonly_fields = ['loan_id', 'created_at', 'updated_at']
    date_hierarchy = 'start_date'
