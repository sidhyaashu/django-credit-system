"""
Celery tasks for background data ingestion.
"""
from celery import shared_task
from django.db import transaction
from django.utils import timezone
import openpyxl
import logging
from decimal import Decimal
from datetime import datetime

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def ingest_customer_data(self, file_path='customer_data.xlsx'):
    """
    Ingest customer data from Excel file.
    
    Args:
        file_path: Path to customer_data.xlsx file
    
    Returns:
        dict with success status and statistics
    """
    try:
        logger.info(f"Starting customer data ingestion from {file_path}")
        
        # Load workbook
        workbook = openpyxl.load_workbook(file_path)
        sheet = workbook.active
        
        # Import models here to avoid circular imports
        from customers.models import Customer
        
        # Get header row to map columns dynamically
        headers = [cell.value.lower().strip() if cell.value else '' for cell in sheet[1]]
        logger.info(f"Excel headers: {headers}")
        
        # Map headers to column indices
        column_map = {}
        for idx, header in enumerate(headers):
            if 'customer id' in header or 'id' in header:
                column_map['customer_id'] = idx
            elif 'first name' in header or 'firstname' in header:
                column_map['first_name'] = idx
            elif 'last name' in header or 'lastname' in header:
                column_map['last_name'] = idx
            elif 'age' in header:
                column_map['age'] = idx
            elif 'phone' in header:
                column_map['phone_number'] = idx
            elif 'salary' in header or 'income' in header:
                column_map['monthly_salary'] = idx
            elif 'approved limit' in header or 'limit' in header:
                column_map['approved_limit'] = idx
            elif 'current debt' in header or 'debt' in header:
                column_map['current_debt'] = idx
        
        logger.info(f"Column mapping: {column_map}")
        
        created_count = 0
        updated_count = 0
        error_count = 0
        
        # Skip header row, iterate from row 2
        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:  # Skip empty rows
                    continue
                
                # Extract values using mapped column indices
                customer_id = int(row[column_map.get('customer_id', 0)])
                first_name = str(row[column_map.get('first_name', 1)])
                last_name = str(row[column_map.get('last_name', 2)])
                age = int(row[column_map.get('age', 3)]) if column_map.get('age') is not None else None
                phone_number = int(float(row[column_map.get('phone_number', 4)]))
                monthly_salary = Decimal(str(row[column_map.get('monthly_salary', 5)]))
                approved_limit = Decimal(str(row[column_map.get('approved_limit', 6)]))
                current_debt = Decimal(str(row[column_map.get('current_debt', 7)])) if column_map.get('current_debt') is not None and row[column_map.get('current_debt')] else Decimal('0')
                
                with transaction.atomic():
                    customer, created = Customer.objects.update_or_create(
                        customer_id=customer_id,
                        defaults={
                            'first_name': first_name,
                            'last_name': last_name,
                            'age': age,
                            'phone_number': phone_number,
                            'monthly_salary': monthly_salary,
                            'approved_limit': approved_limit,
                            'current_debt': current_debt,
                        }
                    )
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
                
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing row {row_num}: {str(e)}")
                continue
        
        result = {
            'success': True,
            'created': created_count,
            'updated': updated_count,
            'errors': error_count,
            'total_processed': created_count + updated_count
        }
        
        logger.info(f"Customer data ingestion completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Fatal error in customer data ingestion: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task(bind=True)
def ingest_loan_data(self, file_path='loan_data.xlsx'):
    """
    Ingest loan data from Excel file.
    
    Args:
        file_path: Path to loan_data.xlsx file
    
    Returns:
        dict with success status and statistics
    """
    try:
        logger.info(f"Starting loan data ingestion from {file_path}")
        
        # Load workbook
        workbook = openpyxl.load_workbook(file_path)
        sheet = workbook.active
        
        # Import models here to avoid circular imports
        from customers.models import Customer
        from loans.models import Loan
        
        created_count = 0
        updated_count = 0
        error_count = 0
        
        # Skip header row, iterate from row 2
        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row[0]:  # Skip empty rows
                    continue
                
                customer_id = int(row[0])
                loan_id = int(row[1])
                loan_amount = Decimal(str(row[2]))
                tenure = int(row[3])
                interest_rate = Decimal(str(row[4]))
                monthly_repayment = Decimal(str(row[5]))
                emis_paid_on_time = int(row[6])
                
                # Parse dates
                start_date = row[7]
                end_date = row[8]
                
                # Convert Excel dates if needed
                if isinstance(start_date, datetime):
                    start_date = start_date.date()
                elif isinstance(start_date, str):
                    start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                
                if isinstance(end_date, datetime):
                    end_date = end_date.date()
                elif isinstance(end_date, str):
                    end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                # Check if customer exists
                try:
                    customer = Customer.objects.get(customer_id=customer_id)
                except Customer.DoesNotExist:
                    logger.warning(f"Customer {customer_id} not found for loan {loan_id}, skipping")
                    error_count += 1
                    continue
                
                # Determine if loan is active (end_date is in the future)
                is_active = end_date >= timezone.now().date()
                
                with transaction.atomic():
                    loan, created = Loan.objects.update_or_create(
                        loan_id=loan_id,
                        defaults={
                            'customer': customer,
                            'loan_amount': loan_amount,
                            'tenure': tenure,
                            'interest_rate': interest_rate,
                            'monthly_repayment': monthly_repayment,
                            'emis_paid_on_time': emis_paid_on_time,
                            'start_date': start_date,
                            'end_date': end_date,
                            'is_active': is_active,
                        }
                    )
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
                
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing loan row {row_num}: {str(e)}")
                continue
        
        # Update current_debt for all customers based on active loans
        try:
            from django.db.models import Sum
            customers = Customer.objects.all()
            for customer in customers:
                total_active_loans = Loan.objects.filter(
                    customer=customer,
                    is_active=True
                ).aggregate(total=Sum('loan_amount'))['total'] or Decimal('0')
                
                customer.current_debt = total_active_loans
                customer.save()
        except Exception as e:
            logger.error(f"Error updating customer debts: {str(e)}")
        
        result = {
            'success': True,
            'created': created_count,
            'updated': updated_count,
            'errors': error_count,
            'total_processed': created_count + updated_count
        }
        
        logger.info(f"Loan data ingestion completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Fatal error in loan data ingestion: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task
def ingest_all_data():
    """
    Ingest both customer and loan data in sequence.
    """
    logger.info("Starting full data ingestion")
    
    # First ingest customers
    customer_result = ingest_customer_data('customer_data.xlsx')
    
    # Then ingest loans
    loan_result = ingest_loan_data('loan_data.xlsx')
    
    return {
        'customers': customer_result,
        'loans': loan_result
    }
