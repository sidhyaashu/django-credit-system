"""
Django management command to ingest data from Excel files.
"""
from django.core.management.base import BaseCommand
from core.tasks import ingest_all_data
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--async',
            action='store_true',
            help='Run ingestion asynchronously using Celery',
        )

    def handle(self, *args, **options):
        use_async = options['async']
        
        self.stdout.write(self.style.SUCCESS('Starting data ingestion...'))
        
        if use_async:
            # Run as Celery task
            self.stdout.write('Running ingestion as background task...')
            task = ingest_all_data.delay()
            self.stdout.write(
                self.style.SUCCESS(f'Task started with ID: {task.id}')
            )
            self.stdout.write('Use Celery logs to monitor progress')
        else:
            # Run synchronously
            self.stdout.write('Running ingestion synchronously...')
            result = ingest_all_data()
            
            # Display results
            self.stdout.write(self.style.SUCCESS('\n=== Customer Data Ingestion ==='))
            if result['customers'].get('success'):
                self.stdout.write(f"  Created: {result['customers']['created']}")
                self.stdout.write(f"  Updated: {result['customers']['updated']}")
                self.stdout.write(f"  Errors: {result['customers']['errors']}")
            else:
                self.stdout.write(
                    self.style.ERROR(f"  Error: {result['customers'].get('error')}")
                )
            
            self.stdout.write(self.style.SUCCESS('\n=== Loan Data Ingestion ==='))
            if result['loans'].get('success'):
                self.stdout.write(f"  Created: {result['loans']['created']}")
                self.stdout.write(f"  Updated: {result['loans']['updated']}")
                self.stdout.write(f"  Errors: {result['loans']['errors']}")
            else:
                self.stdout.write(
                    self.style.ERROR(f"  Error: {result['loans'].get('error')}")
                )
            
            self.stdout.write(self.style.SUCCESS('\nData ingestion completed!'))
