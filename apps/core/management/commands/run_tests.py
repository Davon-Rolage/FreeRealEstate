import os
import sys

# Set environment variables BEFORE importing Django or setting up multiprocessing
os.environ['TESTING'] = 'True'
os.environ['DJANGO_SETTINGS_MODULE'] = 'FreeRealEstate.test_settings'
os.environ['DB_HOST'] = 'postgres'  # Ensure workers use TCP connection

import multiprocessing

# Force set multiprocessing start method BEFORE Django imports
# On Windows, 'spawn' is the only option
try:
    multiprocessing.set_start_method('spawn', force=True)
except RuntimeError:
    # Method already set, can't change it now
    pass

import django
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Run tests using the test settings configuration'

    def add_arguments(self, parser):
        parser.add_argument(
            'test_labels',
            nargs='*',
            type=str,
            help='Modules, apps or test cases to run tests for',
        )
        parser.add_argument(
            '--keepdb',
            action='store_true',
            help='Preserves the test database between test runs',
        )
        parser.add_argument(
            '--reverse',
            action='store_true',
            help='Reverses the order of test execution',
        )
        parser.add_argument(
            '--debug-mode',
            action='store_true',
            help='Run tests with Django debug mode enabled',
        )
        parser.add_argument(
            '--parallel',
            type=int,
            help='Run tests in parallel processes',
        )

    def handle(self, *args, **options):
        # Set test settings
        os.environ['DJANGO_SETTINGS_MODULE'] = 'FreeRealEstate.test_settings'
        os.environ['TESTING'] = 'True'
        
        # Get test labels (default to 'tests' if none provided)
        test_labels = options['test_labels'] or ['tests']
        
        # Prepare command arguments
        test_command_args = []
        
        if options['keepdb']:
            test_command_args.append('--keepdb')
        if options['reverse']:
            test_command_args.append('--reverse')
        if options['parallel']:
            test_command_args.extend(['--parallel', str(options['parallel'])])
        
        # Run tests using Django's built-in test command
        self.stdout.write(f"Running tests with labels: {', '.join(test_labels)}")
        
        try:
            call_command('test', *test_labels, *test_command_args, verbosity=1)
            self.stdout.write(self.style.SUCCESS("All tests passed successfully!"))
        except SystemExit as e:
            if e.code != 0:
                raise CommandError("Test failures detected")
        except Exception as e:
            raise CommandError(f"Error running tests: {str(e)}")
