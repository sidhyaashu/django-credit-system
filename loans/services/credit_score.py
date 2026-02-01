"""
Credit score calculation based on customer's loan history.
Score range: 0-100
"""
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import date


def calculate_credit_score(customer):
    """
    Calculate credit score (0-100) based on 5 factors:
    1. Past loans paid on time (40 points)
    2. Number of past loans (20 points)
    3. Loan activity in current year (15 points)
    4. Total loan volume approved (15 points)
    5. Current loans vs approved limit (10 points + automatic 0 if exceeded)
    
    Args:
        customer: Customer instance
    
    Returns:
        dict with credit_score (int) and breakdown (dict)
    """
    from loans.models import Loan
    
    # Get all customer loans
    all_loans = Loan.objects.filter(customer=customer)
    past_loans = all_loans.filter(is_active=False)
    active_loans = all_loans.filter(is_active=True)
    
    # Initialize score components
    score_breakdown = {
        'payment_history': 0,
        'number_of_loans': 0,
        'current_year_activity': 0,
        'loan_volume': 0,
        'current_debt_check': 0,
    }
    
    # Factor 5: Check if sum of current EMIs exceeds approved limit (immediate 0)
    total_current_loans = active_loans.aggregate(
        total=Sum('loan_amount')
    )['total'] or 0
    
    if total_current_loans > customer.approved_limit:
        return {
            'credit_score': 0,
            'breakdown': score_breakdown,
            'reason': 'Total current loans exceed approved limit'
        }
    
    # Factor 1: Past loans paid on time (40 points max)
    # Calculate percentage of EMIs paid on time
    total_past_emis = 0
    total_on_time_emis = 0
    
    for loan in past_loans:
        total_past_emis += loan.tenure
        total_on_time_emis += loan.emis_paid_on_time
    
    if total_past_emis > 0:
        on_time_percentage = (total_on_time_emis / total_past_emis) * 100
        score_breakdown['payment_history'] = min(40, int(on_time_percentage * 0.4))
    else:
        # No history - give neutral score
        score_breakdown['payment_history'] = 20
    
    # Factor 2: Number of past loans (20 points max)
    # More loans = more experience (but diminishing returns)
    num_loans = all_loans.count()
    if num_loans == 0:
        score_breakdown['number_of_loans'] = 0
    elif num_loans <= 2:
        score_breakdown['number_of_loans'] = 5
    elif num_loans <= 5:
        score_breakdown['number_of_loans'] = 12
    elif num_loans <= 10:
        score_breakdown['number_of_loans'] = 18
    else:
        score_breakdown['number_of_loans'] = 20
    
    # Factor 3: Loan activity in current year (15 points max)
    current_year = timezone.now().year
    current_year_loans = all_loans.filter(
        Q(start_date__year=current_year) | Q(end_date__year=current_year)
    ).count()
    
    if current_year_loans == 0:
        score_breakdown['current_year_activity'] = 15  # No recent activity is actually good
    elif current_year_loans <= 2:
        score_breakdown['current_year_activity'] = 12
    elif current_year_loans <= 4:
        score_breakdown['current_year_activity'] = 8
    else:
        score_breakdown['current_year_activity'] = 3  # Too many loans = risky
    
    # Factor 4: Total approved loan volume (15 points max)
    # Normalized by approved limit
    total_volume = all_loans.aggregate(total=Sum('loan_amount'))['total'] or 0
    
    if customer.approved_limit > 0:
        volume_ratio = float(total_volume) / float(customer.approved_limit)
        if volume_ratio < 0.5:
            score_breakdown['loan_volume'] = 5
        elif volume_ratio < 1.5:
            score_breakdown['loan_volume'] = 12
        elif volume_ratio < 3:
            score_breakdown['loan_volume'] = 15
        else:
            score_breakdown['loan_volume'] = 10  # Too much borrowing
    else:
        score_breakdown['loan_volume'] = 5
    
    # Factor 5: Current debt check (10 points if within limit)
    score_breakdown['current_debt_check'] = 10
    
    # Calculate total score
    credit_score = sum(score_breakdown.values())
    credit_score = min(100, max(0, credit_score))  # Ensure 0-100 range
    
    return {
        'credit_score': credit_score,
        'breakdown': score_breakdown,
        'total_current_loans': float(total_current_loans),
        'approved_limit': float(customer.approved_limit)
    }
