#!/usr/bin/env python
"""Final script to fill remaining empty translations."""
import os
import sys
import polib

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

TRANSLATIONS_RU = {
    "URL-friendly version. Will be auto-generated from title if left blank. Unique suffix will be added if needed.": "URL-версия. Будет автоматически сгенерирована из заголовка, если оставить пустым. При необходимости будет добавлен уникальный суффикс.",
    "You're receiving this email because you requested a password reset for your account at": "Вы получили это письмо, потому что запросили сброс пароля для вашего аккаунта на",
    "Please click the link below to reset your password:": "Пожалуйста, нажмите на ссылку ниже, чтобы сбросить пароль:",
    "If you didn't request this password reset, you can safely ignore this email.": "Если вы не запрашивали сброс пароля, можете проигнорировать это письмо.",
    "List your property in just a few simple steps": "Разместите вашу недвижимость за несколько простых шагов",
    "Basic Info": "Основная информация",
    "Photos": "Фотографии",
    "e.g., Modern 3-Bedroom House in Downtown": "например, Современный 3-комнатный дом в центре",
    "Make your title descriptive and appealing": "Сделайте заголовок описательным и привлекательным",
    "e.g., modern-3-bedroom-house-downtown": "например, современный-3-комнатный-дом-центр",
    "Describe your property in detail. Include unique features, recent renovations, neighborhood highlights, etc.": "Опишите вашу недвижимость подробно. Включите уникальные особенности, недавний ремонт, особенности района и т.д.",
    "or Rental Price required": "или требуется цена аренды",
    "123 Main Street": "123 Главная улица",
    "Phuket Town": "Пхукет Таун",
    "Province": "Область",
    "Phuket": "Пхукет",
    "80000": "80000",
    "Thailand": "Таиланд",
    "Upload up to 20 images. First image will be the primary photo. Supported formats: JPG, PNG, WEBP. Max size: 5MB per image.": "Загрузите до 20 изображений. Первое изображение будет основным фото. Поддерживаемые форматы: JPG, PNG, WEBP. Макс. размер: 5MB на изображение.",
    "Please review all information before submitting. You can edit your listing after submission.": "Пожалуйста, проверьте всю информацию перед отправкой. Вы можете редактировать объявление после отправки.",
    "Features & Amenities": "Особенности и удобства",
    "Hand-picked properties that might interest you": "Отобранная недвижимость, которая может вас заинтересовать",
    "No featured properties available": "Нет рекомендуемой недвижимости",
    "Check back later for new listings!": "Загляните позже для новых объявлений!",
    "You can edit your message before sending. After sending, you will be redirected to our internal messaging app to continue the conversation.": "Вы можете редактировать сообщение перед отправкой. После отправки вы будете перенаправлены в наше приложение для продолжения разговора.",
    "Search parameters must be a valid JSON object.": "Параметры поиска должны быть допустимым JSON-объектом.",
    "Invalid search parameter: {key}": "Недопустимый параметр поиска: {key}",
    "Service areas must be a list.": "Области обслуживания должны быть списком.",
    "Cannot have more than 50 service areas.": "Не может быть более 50 областей обслуживания.",
    "Social links must be a dictionary.": "Социальные ссылки должны быть словарем.",
    "Unsupported platform: {platform}": "Неподдерживаемая платформа: {platform}",
    "Coordinates must be a dictionary with latitude and longitude.": "Координаты должны быть словарем с широтой и долготой.",
    "Coordinates must include both latitude and longitude.": "Координаты должны включать и широту, и долготу.",
    "Image must be in JPEG, PNG, or WEBP format.": "Изображение должно быть в формате JPEG, PNG или WEBP.",
    "Cannot list more than 10 languages.": "Нельзя указать более 10 языков.",
}

TRANSLATIONS_ZH = {
    "URL-friendly version. Will be auto-generated from title if left blank. Unique suffix will be added if needed.": "URL友好版本。如果留空将从标题自动生成。如需要将添加唯一后缀。",
    "You're receiving this email because you requested a password reset for your account at": "您收到此电子邮件是因为您请求重置您在以下网站的帐户密码",
    "Please click the link below to reset your password:": "请点击下面的链接重置您的密码：",
    "If you didn't request this password reset, you can safely ignore this email.": "如果您没有请求重置密码，可以安全地忽略此电子邮件。",
    "Parking": "停车位",
    "parking": "停车",
    "e.g., Modern 3-Bedroom House in Downtown": "例如：市中心现代3卧室房屋",
    "Make your title descriptive and appealing": "使您的标题具有描述性和吸引力",
    "e.g., modern-3-bedroom-house-downtown": "例如：现代-3卧室-房屋-市中心",
    "Describe your property in detail. Include unique features, recent renovations, neighborhood highlights, etc.": "详细描述您的房产。包括独特特色、近期装修、社区亮点等。",
    "or Rental Price required": "或需要租金价格",
    "123 Main Street": "主街123号",
    "Phuket Town": "普吉镇",
    "Province": "省份",
    "Phuket": "普吉",
    "80000": "80000",
    "Thailand": "泰国",
    "Upload up to 20 images. First image will be the primary photo. Supported formats: JPG, PNG, WEBP. Max size: 5MB per image.": "最多上传20张图片。第一张图片将作为主图。支持格式：JPG、PNG、WEBP。每张图片最大：5MB。",
    "Please review all information before submitting. You can edit your listing after submission.": "提交前请检查所有信息。提交后您可以编辑您的房源。",
    "Discover the perfect property from our extensive collection of homes, apartments, and commercial spaces.": "从我们丰富的住宅、公寓和商业空间收藏中发现完美的房产。",
    "Hand-picked properties that might interest you": "精心挑选的可能让您感兴趣的房产",
    "No featured properties available": "没有精选房产",
    "Check back later for new listings!": "稍后再来查看新房源！",
    "We provide the best real estate services": "我们提供最好的房地产服务",
    "All properties are verified by our team to ensure authenticity and accuracy.": "所有房产均由我们的团队验证，以确保真实性和准确性。",
    "Professional photography and virtual tours for better property visualization.": "专业摄影和虚拟导览，更好地展示房产。",
    "Round-the-clock customer support to help you with your real estate needs.": "全天候客户支持，帮助您满足房地产需求。",
    "You can edit your message before sending. After sending, you will be redirected to our internal messaging app to continue the conversation.": "您可以在发送前编辑消息。发送后，您将被重定向到我们的内部消息应用程序继续对话。",
    "Try adjusting your search criteria or browse all properties.": "尝试调整您的搜索条件或浏览所有房产。",
    "Search parameters must be a valid JSON object.": "搜索参数必须是有效的JSON对象。",
    "Invalid search parameter: {key}": "无效的搜索参数：{key}",
    "Service areas must be a list.": "服务区域必须是列表。",
    "Cannot have more than 50 service areas.": "服务区域不能超过50个。",
    "Social links must be a dictionary.": "社交链接必须是字典。",
    "Unsupported platform: {platform}": "不支持的平台：{platform}",
    "Coordinates must be a dictionary with latitude and longitude.": "坐标必须是包含纬度和经度的字典。",
    "Coordinates must include both latitude and longitude.": "坐标必须同时包含纬度和经度。",
    "Image must be in JPEG, PNG, or WEBP format.": "图片必须是JPEG、PNG或WEBP格式。",
    "Cannot list more than 10 languages.": "不能列出超过10种语言。",
}

def update_po_file(po_path, translations):
    try:
        po = polib.pofile(po_path)
        updated_count = 0
        
        for entry in po:
            if entry.msgid in translations:
                if not entry.msgstr or 'fuzzy' in entry.flags:
                    entry.msgstr = translations[entry.msgid]
                    if 'fuzzy' in entry.flags:
                        entry.flags.remove('fuzzy')
                    updated_count += 1
        
        po.save()
        print(f"Updated {updated_count} entries in {po_path}")
        return updated_count
    except Exception as e:
        print(f"Error updating {po_path}: {e}")
        return 0

def compile_po_file(po_path):
    try:
        po = polib.pofile(po_path)
        mo_path = po_path.replace('.po', '.mo')
        po.save_as_mofile(mo_path)
        print(f"Compiled {mo_path}")
        return True
    except Exception as e:
        print(f"Error compiling {po_path}: {e}")
        return False

def main():
    locale_dir = os.path.join(project_root, 'locale')
    
    languages = {
        'ru': TRANSLATIONS_RU,
        'zh_Hans': TRANSLATIONS_ZH,
    }
    
    print("=" * 60)
    print("Final Translation Updates")
    print("=" * 60)
    
    total_updated = 0
    
    for lang_code, translations in languages.items():
        po_path = os.path.join(locale_dir, lang_code, 'LC_MESSAGES', 'django.po')
        
        if os.path.exists(po_path):
            print(f"\nProcessing {lang_code}...")
            updated = update_po_file(po_path, translations)
            total_updated += updated
            compile_po_file(po_path)
        else:
            print(f"Warning: {po_path} not found")
    
    print("\n" + "=" * 60)
    print(f"Total entries updated: {total_updated}")
    print("=" * 60)

if __name__ == "__main__":
    main()
