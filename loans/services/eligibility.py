"""
Loan eligibility checking service.
"""
from decimal import Decimal
from django.db.models import Sum
from .credit_score import calculate_credit_score
from .emi_calculator import calculate_emi


def check_loan_eligibility(customer, loan_amount, interest_rate, tenure):
    """
    Check if customer is eligible for a loan based on credit score and rules.
    
    Approval Rules:
    - Credit score > 50 → Approve loan
    - 30 < score ≤ 50 → Approve if interest_rate > 12%
    - 10 < score ≤ 30 → Approve if interest_rate > 16%
    - score ≤ 10 → Reject loan
    - If sum(monthly EMIs) > 50% of monthly salary → Reject loan
    
    Args:
        customer: Customer instance
        loan_amount: Requested loan amount
        interest_rate: Requested interest rate
        tenure: Loan tenure in months
    
    Returns:
        dict with approval status, corrected interest rate, and EMI
    """
    # Calculate credit score
    score_data = calculate_credit_score(customer)
    credit_score = score_data['credit_score']
    
    # Determine required minimum interest rate based on credit score
    if credit_score > 50:
        min_required_rate = 0  # No restriction
        score_approved = True
    elif credit_score > 30:
        min_required_rate = 12
        score_approved = True
    elif credit_score > 10:
        min_required_rate = 16
        score_approved = True
    else:
        min_required_rate = 100  # Effectively reject
        score_approved = False
    
    # Apply Interest Rate Correction
    # If interest rate < min_required_rate, we correct it to the lowest allowed slab rate
    if score_approved and interest_rate < min_required_rate:
        corrected_interest_rate = min_required_rate
    else:
        corrected_interest_rate = interest_rate
    
    # Calculate EMI with corrected rate
    monthly_installment = calculate_emi(loan_amount, corrected_interest_rate, tenure)
    
    # Final approval check: Score must allow it, and rate must match slab (post-correction)
    # The requirement say "Approve if rate > 12%", but the correction hint says 
    # "corrected_rate = lowest allowed slab rate", implying if we correct it to 12, it is approved.
    approved = score_approved
    
    # Check if total EMIs (existing + new) exceed 50% of monthly salary
    from loans.models import Loan
    active_loans = Loan.objects.filter(customer=customer, is_active=True)
    total_existing_emi = active_loans.aggregate(
        total=Sum('monthly_repayment')
    )['total'] or Decimal('0')
    
    total_monthly_emi = float(total_existing_emi) + monthly_installment
    max_allowed_emi = float(customer.monthly_salary) * 0.5
    
    if total_monthly_emi > max_allowed_emi:
        approved = False
        rejection_reason = f"Total monthly EMI (₹{total_monthly_emi:.2f}) exceeds 50% of monthly salary (₹{max_allowed_emi:.2f})"
    else:
        rejection_reason = None
    
    # Additional check: if not approved due to credit score
    if not approved and credit_score <= 10:
        rejection_reason = f"Credit score too low ({credit_score}/100)"
    elif not approved and interest_rate <= min_required_rate:
        rejection_reason = f"Interest rate must be higher than {min_required_rate}% for credit score {credit_score}"
    
    return {
        'approved': approved,
        'credit_score': credit_score,
        'interest_rate': float(interest_rate),
        'corrected_interest_rate': float(corrected_interest_rate),
        'tenure': tenure,
        'monthly_installment': monthly_installment,
        'rejection_reason': rejection_reason,
        'score_breakdown': score_data.get('breakdown', {}),
        'total_monthly_emi': total_monthly_emi,
        'max_allowed_emi': max_allowed_emi
    }
