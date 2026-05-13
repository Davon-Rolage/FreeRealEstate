from django.core.management.base import BaseCommand
from django.db import transaction
from apps.listings.models import ListingImage
import os
from django.conf import settings
from tqdm import tqdm


class Command(BaseCommand):
    help = 'Generate cached images for all existing ListingImage instances'

    def add_arguments(self, parser):
        parser.add_argument(
            '--regenerate',
            action='store_true',
            help='Regenerate all cached images even if they exist',
        )
        parser.add_argument(
            '--list-id',
            type=int,
            help='Generate images only for a specific listing ID',
        )

    def handle(self, *args, **options):
        regenerate = options['regenerate']
        list_id = options['list_id']
        
        # Filter images
        queryset = ListingImage.objects.all()
        if list_id:
            queryset = queryset.filter(listing_id=list_id)
        
        total_images = queryset.count()
        
        if total_images == 0:
            self.stdout.write(self.style.WARNING('No images found to process.'))
            return
        
        self.stdout.write(f'Processing {total_images} images...')
        
        # Ensure CACHE directory exists
        cache_dir = os.path.join(settings.MEDIA_ROOT, 'CACHE', 'images')
        os.makedirs(cache_dir, exist_ok=True)
        self.stdout.write(f'Cache directory: {cache_dir}')
        
        # Get all ImageSpecField attributes for ListingImage
        spec_fields = [
            'thumbnail',
            'medium', 
            'large',
            'thumbnail_webp',
            'medium_webp',
            'large_webp'
        ]
        
        # Progress bar
        progress = tqdm(total=total_images * len(spec_fields), desc='Generating cached images')
        
        success_count = 0
        error_count = 0
        
        with transaction.atomic():
            for i, listing_image in enumerate(queryset.iterator(), 1):
                self.stdout.write(f'\nProcessing image {i}/{total_images}: {listing_image.caption or listing_image.listing.title}')
                
                # Check if original file exists
                if not listing_image.image_file or not os.path.exists(listing_image.image_file.path):
                    self.stdout.write(self.style.WARNING(f'  ⚠ Original file not found: {listing_image.image_file.path if listing_image.image_file else "None"}'))
                    progress.update(len(spec_fields))
                    continue
                
                for spec_name in spec_fields:
                    try:
                        # Get the ImageSpecField from the model instance
                        spec = getattr(listing_image, spec_name)
                        
                        # Debug: Print paths using spec.name (string property)
                        cache_path = os.path.join(settings.MEDIA_ROOT, spec.name)
                        
                        # Generate the cached file
                        if not regenerate and os.path.exists(cache_path):
                            progress.update(1)
                            continue
                        
                        # Check source file exists
                        if not os.path.exists(listing_image.image_file.path):
                            self.stdout.write(self.style.ERROR(f'  ✗ Source file does not exist!'))
                            error_count += 1
                            progress.update(1)
                            continue
                        
                        # Ensure the directory for this specific cache file exists
                        cache_file_dir = os.path.dirname(cache_path)
                        os.makedirs(cache_file_dir, exist_ok=True)
                        
                        # Generate the file using spec.generate() not spec.file.generate()
                        spec.generate()
                        
                        # Verify the file was created
                        if os.path.exists(cache_path):
                            success_count += 1
                            self.stdout.write(f'  ✓ Generated {spec_name}')
                        else:
                            error_count += 1
                            self.stdout.write(self.style.ERROR(f'  ✗ Failed to generate {spec_name}'))
                        
                    except Exception as e:
                        error_count += 1
                        self.stdout.write(self.style.ERROR(f'  ✗ Error generating {spec_name}: {str(e)}'))
                    
                    progress.update(1)
        
        progress.close()
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS(f'Generation complete!'))
        self.stdout.write(f'Total images processed: {total_images}')
        self.stdout.write(f'Successful generations: {success_count}')
        self.stdout.write(f'Failed generations: {error_count}')
        
        # Show cache directory size
        cache_dir = os.path.join(settings.MEDIA_ROOT, 'CACHE', 'images')
        if os.path.exists(cache_dir):
            total_size = self.get_directory_size(cache_dir)
            self.stdout.write(f'Cache directory size: {self.format_size(total_size)}')
        
        if error_count > 0:
            self.stdout.write(self.style.WARNING('\nSome images failed to generate. Check the error messages above.'))
    
    def get_directory_size(self, directory):
        """Get total size of directory in bytes"""
        total = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.exists(fp):
                    total += os.path.getsize(fp)
        return total
    
    def format_size(self, size):
        """Format size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} TB"
