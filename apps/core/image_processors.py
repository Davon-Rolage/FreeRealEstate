from PIL import Image, ImageDraw, ImageFont
from django.conf import settings
import os


class AddWatermark:
    """
    Adds a watermark with logo and text to an image.
    """
    
    def __init__(self, text=None, position=(10, 10), opacity=0.7):
        if text is None:
            text = settings.BRAND_NAME
        self.text = text
        self.position = position
        self.opacity = opacity
        
    def process(self, img):
        # Ensure image is in RGBA mode
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
            
        # Create a transparent overlay for the watermark
        overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Try to load a custom font, fallback to default if not found
        try:
            font_path = os.path.join(settings.BASE_DIR, 'static', 'fonts', 'Arial.ttf')
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, size=max(20, img.size[0] // 20))
            else:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # Calculate text size and position
        bbox = draw.textbbox((0, 0), self.text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Position watermark at bottom right with padding
        padding = 20
        x = img.size[0] - text_width - padding
        y = img.size[1] - text_height - padding
        
        # Define alpha for transparency
        alpha = int(255 * self.opacity)
        
        # Draw shadow first (behind the text)
        shadow_color = (0, 0, 0, alpha // 2)  # Black shadow with half opacity
        draw.text((x + 2, y + 2), self.text, font=font, fill=shadow_color)
        
        # Draw main text on top
        text_color = (255, 255, 255, alpha)  # White text with transparency
        draw.text((x, y), self.text, font=font, fill=text_color)
        
        # Composite the overlay onto the original image
        result = Image.alpha_composite(img, overlay)
        
        # Convert back to RGB if needed (for JPEG compatibility)
        if result.mode == 'RGBA' and img.format != 'PNG':
            background = Image.new('RGB', result.size, (255, 255, 255))
            background.paste(result, mask=result.split()[-1])
            result = background
            
        return result
