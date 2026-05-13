"""
Tests for file upload validators including image validation and virus scanning.
"""
import io
from unittest.mock import Mock, patch, MagicMock

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.core.files.images import ImageFile
from django.core.files.uploadedfile import InMemoryUploadedFile
from PIL import Image

from utils.validators import (
    validate_image_upload,
    validate_document_upload,
    validate_image_size,
    validate_image_format,
    scan_file_for_viruses,
    get_clamav_client,
    MAX_IMAGE_SIZE,
)


def make_image_file(ext='jpeg', size=(100, 100), color='red'):
    """Create a valid in-memory image file."""
    image = Image.new('RGB', size, color)
    buf = io.BytesIO()
    image.save(buf, format=ext.upper() if ext != 'jpg' else 'JPEG')
    buf.seek(0)
    return buf


def make_uploaded_image(name='test.jpg', ext='jpeg', size=(100, 100)):
    """Create an InMemoryUploadedFile image."""
    buf = make_image_file(ext=ext, size=size)
    return InMemoryUploadedFile(
        buf,
        field_name='image',
        name=name,
        content_type='image/jpeg' if ext in ('jpg', 'jpeg') else f'image/{ext}',
        size=buf.getbuffer().nbytes,
        charset='utf-8',
    )


class ImageUploadValidatorTests(TestCase):
    """Test image upload validation at view/form level."""

    def test_valid_jpeg_passes(self):
        img = make_uploaded_image('test.jpg', 'jpeg')
        # Should not raise
        validate_image_upload(img)

    def test_valid_png_passes(self):
        img = make_uploaded_image('test.png', 'png')
        validate_image_upload(img)

    def test_valid_webp_passes(self):
        img = make_uploaded_image('test.webp', 'webp')
        validate_image_upload(img)

    def test_gif_rejected(self):
        img = make_uploaded_image('test.gif', 'gif')
        img.content_type = 'image/gif'
        with self.assertRaises(ValidationError):
            validate_image_upload(img)

    def test_unsupported_extension_rejected(self):
        img = make_uploaded_image('test.bmp', 'bmp')
        img.content_type = 'image/bmp'
        with self.assertRaises(ValidationError):
            validate_image_upload(img)

    def test_oversized_image_rejected(self):
        # Create a large image that exceeds 6MB
        buf = io.BytesIO(b'\x00' * (MAX_IMAGE_SIZE + 1))
        img = InMemoryUploadedFile(
            buf,
            field_name='image',
            name='test.jpg',
            content_type='image/jpeg',
            size=MAX_IMAGE_SIZE + 1,
            charset='utf-8',
        )
        with self.assertRaises(ValidationError) as ctx:
            validate_image_upload(img)
        self.assertIn('6', str(ctx.exception))

    def test_none_value_passes(self):
        # No file provided
        validate_image_upload(None)


class ModelLevelValidatorTests(TestCase):
    """Test model-level image validators."""

    def test_validate_image_size_ok(self):
        mock_file = Mock()
        mock_file.size = 1024  # 1KB
        validate_image_size(mock_file)

    def test_validate_image_size_too_large(self):
        mock_file = Mock()
        mock_file.size = MAX_IMAGE_SIZE + 1
        with self.assertRaises(ValidationError):
            validate_image_size(mock_file)

    def test_validate_image_format_ok(self):
        mock_file = Mock()
        mock_file.image.format = 'JPEG'
        validate_image_format(mock_file)

    def test_validate_image_format_bad(self):
        mock_file = Mock()
        mock_file.image.format = 'GIF'
        with self.assertRaises(ValidationError):
            validate_image_format(mock_file)


class VirusScanTests(TestCase):
    """Test ClamAV virus scanning integration."""

    @patch('utils.validators.get_clamav_client')
    def test_scan_skips_when_clamav_unavailable(self, mock_get_client):
        mock_get_client.return_value = None
        mock_file = Mock()
        # Should not raise
        scan_file_for_viruses(mock_file)

    @patch('utils.validators.get_clamav_client')
    def test_scan_clean_file(self, mock_get_client):
        mock_client = Mock()
        mock_client.scan_stream.return_value = None
        mock_get_client.return_value = mock_client

        mock_file = Mock()
        mock_file.read.return_value = b'clean content'
        # Should not raise
        scan_file_for_viruses(mock_file)

    @patch('utils.validators.get_clamav_client')
    def test_scan_infected_file(self, mock_get_client):
        mock_client = Mock()
        mock_client.scan_stream.return_value = {
            'stream': ('FOUND', 'Eicar-Test-Signature')
        }
        mock_get_client.return_value = mock_client

        mock_file = Mock()
        mock_file.read.return_value = b'infected content'
        with self.assertRaises(ValidationError) as ctx:
            scan_file_for_viruses(mock_file)
        self.assertIn('Eicar-Test-Signature', str(ctx.exception))

    @patch('utils.validators.get_clamav_client')
    def test_scan_failure_raises_error(self, mock_get_client):
        mock_client = Mock()
        mock_client.scan_stream.side_effect = IOError('Connection refused')
        mock_get_client.return_value = mock_client

        mock_file = Mock()
        mock_file.read.return_value = b'content'
        with self.assertRaises(ValidationError) as ctx:
            scan_file_for_viruses(mock_file)
        self.assertIn('unavailable', str(ctx.exception).lower())


class DocumentUploadValidatorTests(TestCase):
    """Test document upload validation."""

    def test_oversized_document_rejected(self):
        buf = io.BytesIO(b'\x00' * (10 * 1024 * 1024 + 1))
        doc = InMemoryUploadedFile(
            buf,
            field_name='doc',
            name='test.pdf',
            content_type='application/pdf',
            size=10 * 1024 * 1024 + 1,
            charset='utf-8',
        )
        with self.assertRaises(ValidationError):
            validate_document_upload(doc)

    def test_valid_document_passes(self):
        buf = io.BytesIO(b'PDF content')
        doc = InMemoryUploadedFile(
            buf,
            field_name='doc',
            name='test.pdf',
            content_type='application/pdf',
            size=1024,
            charset='utf-8',
        )
        # Should not raise
        validate_document_upload(doc)
