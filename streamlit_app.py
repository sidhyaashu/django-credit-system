"""
Streamlit Dashboard for Credit Approval System
"""
import streamlit as st
import requests
import pandas as pd
import json
from datetime import datetime

# Configure page
st.set_page_config(
    page_title="Credit Approval System",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Base URL
API_BASE_URL = "http://web:8000"

# Styling
st.markdown("""
    <style>
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
    }
    .success {
        color: green;
        font-weight: bold;
    }
    .error {
        color: red;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Title and Description
st.title("💳 Credit Approval System Dashboard")
st.markdown("---")

# Sidebar Navigation
page = st.sidebar.radio(
    "Select Operation",
    [
        "📊 Dashboard",
        "➕ Register Customer",
        "✅ Check Eligibility",
        "💰 Create Loan",
        "👁️ View Loan",
        "📋 View Customer Loans"
    ]
)

# Helper function to make API calls
def api_call(endpoint, method="GET", data=None):
    """Make API call to Django backend"""
    try:
        url = f"{API_BASE_URL}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=5)
        
        return response.status_code, response.json() if response.text else {}
    except requests.exceptions.ConnectionError:
        return None, {"error": "Cannot connect to API. Ensure Django server is running."}
    except Exception as e:
        return None, {"error": str(e)}

# PAGE 1: DASHBOARD
if page == "📊 Dashboard":
    st.header("Dashboard Overview")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(label="API Status", value="🟢 Active", delta="Connected")
    
    with col2:
        st.metric(label="Base URL", value=API_BASE_URL)
    
    with col3:
        st.metric(label="System", value="Credit System v1.0")
    
    st.markdown("---")
    st.subheader("Available API Endpoints")
    
    endpoints_info = {
        "🔐 Register Customer": {
            "Path": "POST /register",
            "Description": "Register a new customer with auto-calculated approved limit",
            "Use Case": "Add new customers to the system"
        },
        "✅ Check Eligibility": {
            "Path": "POST /check-eligibility",
            "Description": "Check loan eligibility based on credit score",
            "Use Case": "Determine if customer qualifies for a loan"
        },
        "💰 Create Loan": {
            "Path": "POST /create-loan",
            "Description": "Process and create a new loan",
            "Use Case": "Approve and create loans for eligible customers"
        },
        "👁️ View Loan": {
            "Path": "GET /view-loan/{loan_id}",
            "Description": "View details of a specific loan",
            "Use Case": "Check loan information"
        },
        "📋 View Customer Loans": {
            "Path": "GET /view-loans/{customer_id}",
            "Description": "View all loans for a customer",
            "Use Case": "List all customer's loans"
        }
    }
    
    for endpoint_name, details in endpoints_info.items():
        with st.expander(endpoint_name):
            col1, col2, col3 = st.columns(3)
            col1.write(f"**Path:** `{details['Path']}`")
            col2.write(f"**Description:** {details['Description']}")
            col3.write(f"**Use:** {details['Use Case']}")
    
    st.markdown("---")
    st.subheader("Credit Score Components")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.info("""
        **Credit Score Factors (out of 100):**
        - Payment History: 40 points
        - Number of Loans: 20 points
        - Current Year Activity: 15 points
        - Loan Volume: 15 points
        - Current Debt Check: 10 points
        """)
    
    with col2:
        st.info("""
        **Approval Criteria:**
        - Score > 50: Approve any loan
        - 30-50: Approve if rate > 12%
        - 10-30: Approve if rate > 16%
        - Score ≤ 10: Reject
        - EMI > 50% salary: Reject
        """)

# PAGE 2: REGISTER CUSTOMER
elif page == "➕ Register Customer":
    st.header("Register New Customer")
    
    with st.form("register_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            first_name = st.text_input("First Name", placeholder="John")
            age = st.number_input("Age", min_value=18, max_value=100, value=30)
            phone_number = st.text_input("Phone Number", placeholder="9876543210")
        
        with col2:
            last_name = st.text_input("Last Name", placeholder="Doe")
            monthly_income = st.number_input("Monthly Income (₹)", min_value=10000, value=50000)
        
        submitted = st.form_submit_button("Register Customer", use_container_width=True)
    
    if submitted:
        if not first_name or not last_name or not phone_number:
            st.error("❌ Please fill all required fields")
        else:
            with st.spinner("Processing registration..."):
                status_code, response = api_call(
                    "/register",
                    method="POST",
                    data={
                        "first_name": first_name,
                        "last_name": last_name,
                        "age": age,
                        "monthly_income": monthly_income,
                        "phone_number": int(phone_number)
                    }
                )
            
            if status_code == 201:
                st.success("✅ Customer registered successfully!")
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Customer ID", response.get("customer_id"))
                col2.metric("Name", f"{response.get('first_name')} {response.get('last_name')}")
                col3.metric("Approved Limit", f"₹{response.get('approved_limit'):,.0f}")
                col4.metric("Age", response.get("age"))
            elif status_code == 400 and "duplicate" in str(response).lower():
                st.warning(f"⚠️ Customer with Phone Number {phone_number} already exists. Please use a different phone number.")
            else:
                st.error(f"❌ Error: {response.get('error', response.get('message', 'Unknown error'))}")

# PAGE 3: CHECK ELIGIBILITY
elif page == "✅ Check Eligibility":
    st.header("Check Loan Eligibility")
    
    with st.form("eligibility_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            customer_id = st.number_input("Customer ID", min_value=1, value=1)
            loan_amount = st.number_input("Loan Amount (₹)", min_value=10000, value=100000)
        
        with col2:
            interest_rate = st.number_input("Requested Interest Rate (%)", min_value=1.0, max_value=30.0, value=10.0, step=0.5)
            tenure = st.number_input("Tenure (months)", min_value=3, max_value=60, value=12)
        
        submitted = st.form_submit_button("Check Eligibility", use_container_width=True)
    
    if submitted:
        with st.spinner("Checking eligibility..."):
            status_code, response = api_call(
                "/check-eligibility",
                method="POST",
                data={
                    "customer_id": customer_id,
                    "loan_amount": loan_amount,
                    "interest_rate": interest_rate,
                    "tenure": tenure
                }
            )
        
        if status_code == 200:
            col1, col2 = st.columns(2)
            
            with col1:
                approval_status = "✅ APPROVED" if response.get("approval") else "❌ REJECTED"
                st.markdown(f"### {approval_status}")
                
                col_a, col_b = st.columns(2)
                col_a.metric("Customer ID", response.get("customer_id"))
                col_b.metric("Tenure", f"{response.get('tenure')} months")
                
                col_c, col_d = st.columns(2)
                col_c.metric("Requested Rate", f"{response.get('interest_rate')}%")
                col_d.metric("Corrected Rate", f"{response.get('corrected_interest_rate')}%")
            
            with col2:
                st.metric("Monthly Installment", f"₹{response.get('monthly_installment', 0):,.2f}")
                st.info(f"**Loan Amount:** ₹{loan_amount:,}")
                st.info(f"**Total Repayment:** ₹{response.get('monthly_installment', 0) * tenure:,.2f}")
        else:
            st.error(f"❌ Error: {response.get('error', response.get('message', 'Unknown error'))}")

# PAGE 4: CREATE LOAN
elif page == "💰 Create Loan":
    st.header("Create New Loan")
    
    with st.form("create_loan_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            customer_id = st.number_input("Customer ID", min_value=1, value=1, key="create_customer_id")
            loan_amount = st.number_input("Loan Amount (₹)", min_value=10000, value=200000, key="create_loan_amount")
        
        with col2:
            interest_rate = st.number_input("Interest Rate (%)", min_value=1.0, max_value=30.0, value=12.0, step=0.5, key="create_rate")
            tenure = st.number_input("Tenure (months)", min_value=3, max_value=60, value=12, key="create_tenure")
        
        submitted = st.form_submit_button("Create Loan", use_container_width=True)
    
    if submitted:
        with st.spinner("Creating loan..."):
            status_code, response = api_call(
                "/create-loan",
                method="POST",
                data={
                    "customer_id": customer_id,
                    "loan_amount": loan_amount,
                    "interest_rate": interest_rate,
                    "tenure": tenure
                }
            )
        
        if status_code == 201 or status_code == 200:
            if response.get("loan_approved"):
                st.success("✅ Loan approved and created successfully!")
                col1, col2, col3 = st.columns(3)
                col1.metric("Loan ID", response.get("loan_id"))
                col2.metric("Monthly EMI", f"₹{response.get('monthly_installment', 0):,.2f}")
                col3.metric("Total Amount", f"₹{response.get('monthly_installment', 0) * tenure:,.2f}")
            else:
                st.warning(f"⚠️ Loan Rejected\n\n{response.get('message', 'Unknown reason')}")
                st.metric("Monthly EMI", f"₹{response.get('monthly_installment', 0):,.2f}")
        else:
            st.error(f"❌ Error: {response.get('error', response.get('message', 'Unknown error'))}")

# PAGE 5: VIEW LOAN
elif page == "👁️ View Loan":
    st.header("View Loan Details")
    
    loan_id = st.number_input("Enter Loan ID", min_value=1, value=1)
    
    if st.button("View Loan", use_container_width=True):
        with st.spinner("Fetching loan details..."):
            status_code, response = api_call(f"/view-loan/{loan_id}")
        
        if status_code == 200:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Loan Details")
                st.metric("Loan ID", response.get("loan_id"))
                # Convert string values to float for formatting
                loan_amount = float(response.get('loan_amount', 0)) if response.get('loan_amount') else 0
                st.metric("Loan Amount", f"₹{loan_amount:,.2f}")
                monthly_installment = float(response.get('monthly_installment', 0)) if response.get('monthly_installment') else 0
                interest_rate = float(response.get('interest_rate', 0)) if response.get('interest_rate') else 0
                st.metric("Interest Rate", f"{interest_rate:.2f}%")
                st.metric("Monthly EMI", f"₹{monthly_installment:,.2f}")
                st.metric("Tenure", f"{response.get('tenure')} months")
            
            with col2:
                st.subheader("Customer Details")
                customer = response.get("customer", {})
                st.metric("Customer ID", customer.get("id"))
                st.metric("Name", f"{customer.get('first_name')} {customer.get('last_name')}")
                st.metric("Phone", customer.get("phone_number"))
                st.metric("Age", customer.get("age"))
        else:
            st.error(f"❌ Loan ID {loan_id} not found. Please check the loan ID and try again.")

# PAGE 6: VIEW CUSTOMER LOANS
elif page == "📋 View Customer Loans":
    st.header("View Customer Loans")
    
    customer_id = st.number_input("Enter Customer ID", min_value=1, value=1, key="view_customer_id")
    
    if st.button("View All Loans", use_container_width=True):
        with st.spinner("Fetching customer loans..."):
            status_code, response = api_call(f"/view-loans/{customer_id}")
        
        if status_code == 200:
            if isinstance(response, list) and len(response) > 0:
                st.success(f"Found {len(response)} loan(s)")
                
                # Create DataFrame for better visualization
                loans_data = []
                for loan in response:
                    # Convert string values to float for formatting
                    loan_amount = float(loan.get('loan_amount', 0)) if loan.get('loan_amount') else 0
                    monthly_installment = float(loan.get('monthly_installment', 0)) if loan.get('monthly_installment') else 0
                    interest_rate = float(loan.get('interest_rate', 0)) if loan.get('interest_rate') else 0
                    
                    loans_data.append({
                        "Loan ID": loan.get("loan_id"),
                        "Loan Amount": f"₹{loan_amount:,.2f}",
                        "Interest Rate": f"{interest_rate:.2f}%",
                        "Monthly EMI": f"₹{monthly_installment:,.2f}",
                        "Repayments Left": loan.get("repayments_left", 0)
                    })
                
                df = pd.DataFrame(loans_data)
                st.dataframe(df, use_container_width=True)
                
                # Summary metrics
                col1, col2, col3 = st.columns(3)
                total_loans = len(response)
                total_outstanding = sum([float(loan.get("loan_amount", 0)) if loan.get("loan_amount") else 0 for loan in response])
                total_emi = sum([float(loan.get("monthly_installment", 0)) if loan.get("monthly_installment") else 0 for loan in response])
                
                col1.metric("Total Loans", total_loans)
                col2.metric("Total Outstanding", f"₹{total_outstanding:,.2f}")
                col3.metric("Total Monthly EMI", f"₹{total_emi:,.2f}")
            else:
                st.info(f"No loans found for customer ID {customer_id}")
        else:
            st.error(f"❌ Error: {response.get('error', response.get('message', f'Customer ID {customer_id} not found'))}")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <p>💳 <strong>Credit Approval System Dashboard</strong> | Powered by Streamlit & Django</p>
    <p style='font-size: 12px; color: gray;'>
        API Endpoint: <code>{}</code>
    </p>
</div>
""".format(API_BASE_URL), unsafe_allow_html=True)
