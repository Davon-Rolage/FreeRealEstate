import os
import sys
from django.conf import settings
from django.test.utils import get_runner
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
        
        # Import Django after setting the environment
        import django
        django.setup()
        
        # Get the test runner
        TestRunner = get_runner(settings=settings)
        
        # Prepare test runner kwargs
        test_runner_kwargs = {}
        if options['keepdb']:
            test_runner_kwargs['keepdb'] = True
        if options['reverse']:
            test_runner_kwargs['reverse'] = True
        if options['parallel']:
            test_runner_kwargs['parallel'] = options['parallel']
        
        # Create test runner instance
        test_runner = TestRunner(**test_runner_kwargs)
        
        # Get test labels (default to 'tests' if none provided)
        test_labels = options['test_labels'] or ['tests']
        
        # Run tests
        self.stdout.write(f"Running tests with labels: {', '.join(test_labels)}")
        failures = test_runner.run_tests(test_labels)
        
        if failures:
            try:
                self.stdout.write(self.style.ERROR(f"Tests failed: {failures} failures"))
            except ValueError:
                # Handle buffer detachment on Windows
                print(f"Tests failed: {failures} failures", file=sys.stderr)
            raise CommandError("Test failures detected")
        else:
            try:
                self.stdout.write(self.style.SUCCESS("All tests passed successfully!"))
            except ValueError:
                # Handle buffer detachment on Windows
                print("All tests passed successfully!")
