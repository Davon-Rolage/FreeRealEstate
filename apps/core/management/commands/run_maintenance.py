from django.core.management.base import BaseCommand
from apps.notifications.tasks import (
    optimize_property_images,
    update_property_index,
    track_view_counts,
    cleanup_old_data,
    create_backup,
    generate_sitemap,
)


class Command(BaseCommand):
    help = 'Run maintenance tasks (image optimization, indexing, cleanup, backup, sitemap)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task',
            type=str,
            choices=[
                'images',
                'index',
                'views',
                'cleanup',
                'backup',
                'sitemap',
                'all'
            ],
            default='all',
            help='Specific task to run (default: all)'
        )

    def handle(self, *args, **options):
        task = options['task']
        
        if task == 'all':
            self.stdout.write('Running all maintenance tasks...')
            optimize_property_images.delay()
            update_property_index.delay()
            track_view_counts.delay()
            cleanup_old_data.delay()
            create_backup.delay()
            generate_sitemap.delay()
            self.stdout.write(self.style.SUCCESS('All maintenance tasks scheduled'))
            
        elif task == 'images':
            self.stdout.write('Scheduling image optimization...')
            optimize_property_images.delay()
            self.stdout.write(self.style.SUCCESS('Image optimization scheduled'))
            
        elif task == 'index':
            self.stdout.write('Scheduling property index update...')
            update_property_index.delay()
            self.stdout.write(self.style.SUCCESS('Property index update scheduled'))
            
        elif task == 'views':
            self.stdout.write('Scheduling view count tracking...')
            track_view_counts.delay()
            self.stdout.write(self.style.SUCCESS('View count tracking scheduled'))
            
        elif task == 'cleanup':
            self.stdout.write('Scheduling cleanup task...')
            cleanup_old_data.delay()
            self.stdout.write(self.style.SUCCESS('Cleanup task scheduled'))
            
        elif task == 'backup':
            self.stdout.write('Scheduling backup task...')
            create_backup.delay()
            self.stdout.write(self.style.SUCCESS('Backup task scheduled'))
            
        elif task == 'sitemap':
            self.stdout.write('Scheduling sitemap generation...')
            generate_sitemap.delay()
            self.stdout.write(self.style.SUCCESS('Sitemap generation scheduled'))
