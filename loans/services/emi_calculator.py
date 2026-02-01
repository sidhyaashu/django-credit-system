"""
EMI Calculator using compound interest formula.
"""


def calculate_emi(principal, annual_interest_rate, tenure_months):
    """
    Calculate EMI using compound interest formula.
    
    Formula: EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)
    Where:
        P = Principal (loan amount)
        r = Monthly interest rate (annual rate / 12 / 100)
        n = Tenure in months
    
    Args:
        principal: Loan amount
        annual_interest_rate: Annual interest rate (e.g., 12 for 12%)
        tenure_months: Loan tenure in months
    
    Returns:
        Monthly EMI amount (rounded to 2 decimal places)
    """
    if tenure_months == 0:
        return 0
    
    # Convert annual interest rate to monthly rate
    monthly_rate = float(annual_interest_rate) / 12 / 100
    
    # Handle zero interest rate case
    if monthly_rate == 0:
        return round(float(principal) / tenure_months, 2)
    
    # Calculate EMI using compound interest formula
    # EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)
    principal = float(principal)
    power = (1 + monthly_rate) ** tenure_months
    emi = principal * monthly_rate * power / (power - 1)
    
    return round(emi, 2)
