# Credit Approval System

A Django-based backend system for automated credit approval and loan management with intelligent credit scoring.

## 🎯 Project Overview

This system evaluates loan applications using historical transaction data and calculates credit scores (0-100) based on:
- Payment history
- Number of past loans
- Current year loan activity
- Total loan volume
- Current debt-to-limit ratio

## 🚀 Features

- **Customer Registration** - Register new customers with automatic credit limit calculation
- **Credit Score Calculation** - Sophisticated algorithm considering 5 key factors
- **Loan Eligibility Checking** - Real-time eligibility assessment with interest rate correction
- **Loan Creation** - Automated loan approval and creation workflow
- **Loan Viewing** - View individual loans or all customer loans
- **Background Data Ingestion** - Celery-powered Excel data import
- **Compound Interest EMI** - Accurate EMI calculations using compound interest formula

## 📋 Technical Stack

- **Framework**: Django 4.2+ 
- **API**: Django REST Framework
- **Frontend Dashboard**: Streamlit
- **Database**: PostgreSQL 15
- **Task Queue**: Celery + Redis
- **Containerization**: Docker & Docker Compose
- **Language**: Python 3.11

## 🏗️ Architecture

```
credit_system/
├── credit_system/       # Main project configuration
├── customers/           # Customer management app
├── loans/              # Loan management app
│   └── services/       # Business logic (credit scoring, EMI calculation)
├── core/               # Background tasks and utilities
│   ├── tasks.py       # Celery tasks for data ingestion
│   └── management/    # Django management commands
├── customer_data.xlsx  # Initial customer data
├── loan_data.xlsx     # Initial loan data
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 📦 Installation & Setup

### Prerequisites

- Docker & Docker Compose installed
- The Excel data files (`customer_data.xlsx`, `loan_data.xlsx`) in the project root

### Quick Start

1. **Clone the repository**
```bash
git clone https://github.com/sidhyaashu/django-credit-system.git
cd django-credit-system
```

2. **Start the entire system**
```bash
docker-compose up --build
```

This single command will:
- Start PostgreSQL database
- Start Redis server
- Start Django web server (port 8000)
- Start Celery worker for background tasks
- Start Streamlit dashboard (port 8501)
- Create migrations for all custom apps automatically
- Run database migrations automatically
- Collect static files automatically

3. **Ingest initial data**

In a new terminal:
```bash
docker-compose exec web python manage.py ingest_data
```

4. **Access the application**
- 🌐 **Streamlit Dashboard**: http://localhost:8501
- 📡 **API**: http://localhost:8000
- 🔐 **Admin Panel**: http://localhost:8000/admin

## 📚 API Documentation

### Base URL
```
http://localhost:8000
```

### 1. Register Customer

**Endpoint**: `POST /register`

**Request Body**:
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_income": 50000,
  "phone_number": 9876543210
}
```

**Response** (201 Created):
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_income": 50000,
  "approved_limit": 1800000,
  "phone_number": 9876543210
}
```

**Note**: `approved_limit = 36 × monthly_income` (rounded to nearest lakh)

---

### 2. Check Loan Eligibility

**Endpoint**: `POST /check-eligibility`

**Request Body**:
```json
{
  "customer_id": 1,
  "loan_amount": 200000,
  "interest_rate": 10,
  "tenure": 12
}
```

**Response** (200 OK):
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10.0,
  "corrected_interest_rate": 12.0,
  "tenure": 12,
  "monthly_installment": 17769.46
}
```

**Approval Logic**:
- Credit score > 50 → Approve
- 30 < score ≤ 50 → Approve if interest_rate > 12%
- 10 < score ≤ 30 → Approve if interest_rate > 16%
- score ≤ 10 → Reject
- Total monthly EMIs > 50% of salary → Reject

---

### 3. Create Loan

**Endpoint**: `POST /create-loan`

**Request Body**:
```json
{
  "customer_id": 1,
  "loan_amount": 200000,
  "interest_rate": 12,
  "tenure": 12
}
```

**Response** (201 Created) - Approved:
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 17769.46
}
```

**Response** (200 OK) - Rejected:
```json
{
  "loan_id": null,
  "customer_id": 1,
  "loan_approved": false,
  "message": "Credit score too low (8/100)",
  "monthly_installment": 17769.46
}
```

---

### 4. View Loan Details

**Endpoint**: `GET /view-loan/{loan_id}`

**Example**: `GET /view-loan/1`

**Response** (200 OK):
```json
{
  "loan_id": 1,
  "customer": {
    "id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": 9876543210,
    "age": 30
  },
  "loan_amount": 200000.00,
  "interest_rate": 12.00,
  "monthly_installment": 17769.46,
  "tenure": 12
}
```

---

### 5. View Customer Loans

**Endpoint**: `GET /view-loans/{customer_id}`

**Example**: `GET /view-loans/1`

**Response** (200 OK):
```json
[
  {
    "loan_id": 1,
    "loan_amount": 200000.00,
    "interest_rate": 12.00,
    "monthly_installment": 17769.46,
    "repayments_left": 8
  },
  {
    "loan_id": 2,
    "loan_amount": 500000.00,
    "interest_rate": 14.00,
    "monthly_installment": 45454.55,
    "repayments_left": 10
  }
]
```

## 🔧 Development

### Running Management Commands

**Ingest data**:
```bash
docker-compose exec web python manage.py ingest_data
```

**Create superuser**:
```bash
docker-compose exec web python manage.py createsuperuser
```

**Access Django shell**:
```bash
docker-compose exec web python manage.py shell
```

### Viewing Logs

**All services**:
```bash
docker-compose logs -f
```

**Specific service**:
```bash
docker-compose logs -f web       # Django
docker-compose logs -f celery    # Celery worker
docker-compose logs -f db        # PostgreSQL
```

### Running Tests

```bash
docker-compose exec web python manage.py test
```

## 📊 Streamlit Dashboard

A user-friendly web interface to interact with all API endpoints without writing code.

### Access Dashboard
```
http://localhost:8501
```

### Dashboard Features

#### 📊 **Dashboard Overview**
- System status and health check
- API endpoints reference guide
- Credit score components explanation
- Approval criteria summary

#### ➕ **Register Customer**
- Form-based customer registration
- Auto-calculates approved limit (36 × monthly salary)
- Displays registered customer details with ID

#### ✅ **Check Eligibility**
- Real-time loan eligibility checking
- Displays credit score and approval status
- Shows corrected interest rate based on credit rating
- Calculates monthly EMI and total repayment

#### 💰 **Create Loan**
- Process new loan applications
- Shows approval/rejection status
- Displays monthly EMI and total repayment amount
- Displays rejection reason if applicable

#### 👁️ **View Loan**
- View complete loan details by Loan ID
- Shows customer information and loan specifications
- Displays interest rate and EMI calculation

#### 📋 **View Customer Loans**
- List all loans for a specific customer
- Shows summary metrics (total loans, outstanding amount, total EMI)
- Tabular view of all customer loans with remaining repayments

### Dashboard Technology
- **Frontend**: Streamlit (Python-based UI framework)
- **Backend**: Django REST API
- **Data Visualization**: Pandas DataFrames, Streamlit Metrics

### Example Usage

1. **Register a customer**
   - Navigate to "➕ Register Customer"
   - Fill in customer details
   - View assigned credit limit

2. **Check eligibility**
   - Navigate to "✅ Check Eligibility"
   - Enter loan parameters
   - Review approval status and corrected rates

3. **Create a loan**
   - Navigate to "💰 Create Loan"
   - Submit loan application
   - View loan ID if approved

4. **View loan details**
   - Navigate to "👁️ View Loan"
   - Enter loan ID
   - See complete loan and customer information

## 🧮 Business Logic Details

### Credit Score Calculation (0-100)

The credit score is calculated using 5 weighted factors:

1. **Payment History (40 points max)**
   - Percentage of EMIs paid on time
   - Higher on-time payment rate = higher score

2. **Number of Loans (20 points max)**
   - 0 loans = 0 points
   - 1-2 loans = 5 points
   - 3-5 loans = 12 points
   - 6-10 loans = 18 points
   - 10+ loans = 20 points

3. **Current Year Activity (15 points max)**
   - 0 loans this year = 15 points (good)
   - 1-2 loans = 12 points
   - 3-4 loans = 8 points
   - 5+ loans = 3 points (risky)

4. **Loan Volume (15 points max)**
   - Based on total borrowed vs approved limit
   - Optimal range: 0.5x to 3x approved limit

5. **Current Debt Check (10 points + auto-fail)**
   - If current loans > approved limit → score = 0
   - Otherwise → +10 points

### EMI Calculation

Uses compound interest formula:

```
EMI = P × r × (1 + r)^n / ((1 + r)^n - 1)

Where:
  P = Principal (loan amount)
  r = Monthly interest rate (annual_rate / 12 / 100)
  n = Tenure in months
```

## 🌐 Environment Variables

Create a `.env` file (already provided):

```env
# Django
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=credit_system_db
DB_USER=credit_user
DB_PASSWORD=credit_password_123
DB_HOST=db
DB_PORT=5432

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

## 🛠️ Troubleshooting

### Database Connection Issues

```bash
# Check if database is running
docker-compose ps

# Restart database
docker-compose restart db

# View database logs
docker-compose logs db
```

### Celery Worker Not Processing Tasks

```bash
# Check Celery worker status
docker-compose logs celery

# Restart Celery worker
docker-compose restart celery
```

### Port Already in Use

```bash
# Change ports in docker-compose.yml
# For example, change "8000:8000" to "8001:8000"
```

## 📊 Data Models

### Customer Model
- `customer_id` (Primary Key)
- `first_name`, `last_name`
- `age`, `phone_number`
- `monthly_salary`
- `approved_limit` (auto-calculated)
- `current_debt` (auto-updated)

### Loan Model
- `loan_id` (Primary Key)
- `customer` (Foreign Key)
- `loan_amount`, `tenure`, `interest_rate`
- `monthly_repayment` (EMI)
- `emis_paid_on_time`
- `start_date`, `end_date`
- `is_active` (boolean)

## 🚦 Testing the System

### Example Test Workflow

1. **Register a customer**
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Alice",
    "last_name": "Smith",
    "age": 28,
    "monthly_income": 60000,
    "phone_number": 9123456789
  }'
```

2. **Check eligibility**
```bash
curl -X POST http://localhost:8000/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 300000,
    "interest_rate": 11,
    "tenure": 24
  }'
```

3. **Create loan**
```bash
curl -X POST http://localhost:8000/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 300000,
    "interest_rate": 12,
    "tenure": 24
  }'
```

4. **View loan**
```bash
curl http://localhost:8000/view-loan/1
```

## 📝 Assignment Requirements Checklist

- ✅ Django 4+ with DRF
- ✅ PostgreSQL database
- ✅ Background workers (Celery)
- ✅ Dockerized application
- ✅ `/register` endpoint with approved limit calculation
- ✅ `/check-eligibility` with credit scoring
- ✅ `/create-loan` with approval workflow
- ✅ `/view-loan/{loan_id}` endpoint
- ✅ `/view-loans/{customer_id}` endpoint
- ✅ Compound interest EMI calculation
- ✅ Proper error handling and status codes
- ✅ Excel data ingestion via background tasks
- ✅ Single docker-compose command deployment

## 📄 License

This project is created for the Backend Internship Assignment.

## 👨‍💻 Author

Asutosh Sidhya

---

**Note**: This is a demonstration project for an internship assignment. For production use, additional security measures, comprehensive testing, and performance optimizations would be required.
