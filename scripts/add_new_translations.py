#!/usr/bin/env python
"""Add translations for newly added strings."""
import os
import sys
import polib

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

TRANSLATIONS_TH = {
    "Sort by:": "เรียงตาม:",
    "Highest Rated": "คะแนนสูงสุด",
    "Residential": "ที่อยู่อาศัย",
    "Commercial": "เชิงพาณิชย์",
    "Investment": "การลงทุน",
    "Foreclosure": "ยึดทรัพย์",
    "Top Rated Only": "คะแนนสูงสุดเท่านั้น",
    "Join our platform and connect with thousands of potential buyers and sellers.": "เข้าร่วมแพลตฟอร์มของเราและเชื่อมต่อกับผู้ซื้อและผู้ขายที่มีศักยภาพนับพัน",
    "Processing...": "กำลังดำเนินการ...",
    "Property link copied to clipboard!": "คัดลอกลิงก์อสังหาริมทรัพย์ไปยังคลิปบอร์ดแล้ว!",
    "Save": "บันทึก",
    "Error updating favorites": "เกิดข้อผิดพลาดในการอัปเดตรายการโปรด",
    "You can compare up to 3 properties at a time": "คุณสามารถเปรียบเทียบได้สูงสุด 3 อสังหาริมทรัพย์ในครั้งเดียว",
    "Comparison cleared": "ล้างการเปรียบเทียบแล้ว",
    "Real Estate Agents": "นายหน้าอสังหาริมทรัพย์",
    "Real Estate Platform": "แพลตฟอร์มอสังหาริมทรัพย์",
    "Name: A to Z": "ชื่อ: ก-ฮ",
    "Most Experienced": "มีประสบการณ์มากที่สุด",
    "Most Listings": "มีประกาศมากที่สุด",
    "Search by name, agency, or location...": "ค้นหาด้วยชื่อ, หน่วยงาน, หรือตำแหน่งที่ตั้ง...",
    "All Specialties": "ความเชี่ยวชาญทั้งหมด",
    "Luxury Properties": "อสังหาริมทรัพย์หรูหรา",
    "Any Experience": "ประสบการณ์ใดก็ได้",
    "1+ Years": "1+ ปี",
    "5+ Years": "5+ ปี",
    "10+ Years": "10+ ปี",
    "15+ Years": "15+ ปี",
    "Service Area": "พื้นที่ให้บริการ",
    "reviews": "รีวิว",
    "No Reviews Yet": "ยังไม่มีรีวิว",
    "Years Exp": "ปีประสบการณ์",
    "Are you a real estate agent?": "คุณเป็นนายหน้าอสังหาริมทรัพย์หรือไม่?",
    "Become an Agent": "เป็นนายหน้า",
    "Advanced Search": "ค้นหาขั้นสูง",
    "Year Built": "ปีที่สร้าง",
    "Added to favorites": "เพิ่มในรายการโปรดแล้ว",
    "Removed from favorites": "ลบจากรายการโปรดแล้ว",
    "Check out this property": "ดูอสังหาริมทรัพย์นี้",
    "Removed from comparison": "ลบจากการเปรียบเทียบแล้ว",
    "Added to comparison": "เพิ่มในการเปรียบเทียบแล้ว",
    "years exp.": "ปีประสบการณ์",
    "Clear Search": "ล้างการค้นหา",
    "Browse All Properties": "เรียกดูอสังหาริมทรัพย์ทั้งหมด",
    "Sale Price Range": "ช่วงราคาขาย",
    "Quick Search": "ค้นหาด่วน",
}

TRANSLATIONS_RU = {
    "Sort by:": "Сортировка:",
    "Highest Rated": "Наивысший рейтинг",
    "Residential": "Жилая",
    "Commercial": "Коммерческая",
    "Investment": "Инвестиции",
    "Foreclosure": "Взыскание",
    "Top Rated Only": "Только с высоким рейтингом",
    "Join our platform and connect with thousands of potential buyers and sellers.": "Присоединяйтесь к нашей платформе и свяжитесь с тысячами потенциальных покупателей и продавцов.",
    "Processing...": "Обработка...",
    "Property link copied to clipboard!": "Ссылка на недвижимость скопирована!",
    "Save": "Сохранить",
    "Error updating favorites": "Ошибка обновления избранного",
    "You can compare up to 3 properties at a time": "Вы можете сравнить до 3 объектов одновременно",
    "Comparison cleared": "Сравнение очищено",
    "Real Estate Agents": "Агенты недвижимости",
    "Real Estate Platform": "Платформа недвижимости",
    "Name: A to Z": "Имя: А-Я",
    "Most Experienced": "Самые опытные",
    "Most Listings": "Больше всего объявлений",
    "Search by name, agency, or location...": "Поиск по имени, агентству или местоположению...",
    "All Specialties": "Все специализации",
    "Luxury Properties": "Элитная недвижимость",
    "Any Experience": "Любой опыт",
    "1+ Years": "1+ лет",
    "5+ Years": "5+ лет",
    "10+ Years": "10+ лет",
    "15+ Years": "15+ лет",
    "Service Area": "Зона обслуживания",
    "reviews": "отзывов",
    "No Reviews Yet": "Пока нет отзывов",
    "Years Exp": "Лет опыта",
    "Are you a real estate agent?": "Вы агент по недвижимости?",
    "Become an Agent": "Стать агентом",
    "Advanced Search": "Расширенный поиск",
    "Year Built": "Год постройки",
    "Added to favorites": "Добавлено в избранное",
    "Removed from favorites": "Удалено из избранного",
    "Check out this property": "Посмотрите эту недвижимость",
    "Removed from comparison": "Удалено из сравнения",
    "Added to comparison": "Добавлено в сравнение",
    "years exp.": "лет опыта",
    "Clear Search": "Очистить поиск",
    "Browse All Properties": "Просмотреть всю недвижимость",
    "Sale Price Range": "Диапазон цен продажи",
    "Quick Search": "Быстрый поиск",
}

TRANSLATIONS_ZH = {
    "Sort by:": "排序：",
    "Highest Rated": "评分最高",
    "Residential": "住宅",
    "Commercial": "商业",
    "Investment": "投资",
    "Foreclosure": "止赎",
    "Top Rated Only": "仅高评分",
    "Join our platform and connect with thousands of potential buyers and sellers.": "加入我们的平台，与数千名潜在买家和卖家建立联系。",
    "Processing...": "处理中...",
    "Property link copied to clipboard!": "房产链接已复制到剪贴板！",
    "Save": "保存",
    "Error updating favorites": "更新收藏时出错",
    "You can compare up to 3 properties at a time": "您一次最多可以比较3个房产",
    "Comparison cleared": "比较已清除",
    "Real Estate Agents": "房产经纪人",
    "Real Estate Platform": "房产平台",
    "Name: A to Z": "名称：A到Z",
    "Most Experienced": "经验最丰富",
    "Most Listings": "房源最多",
    "Search by name, agency, or location...": "按名称、机构或位置搜索...",
    "All Specialties": "所有专业",
    "Luxury Properties": "豪华房产",
    "Any Experience": "任何经验",
    "1+ Years": "1年以上",
    "5+ Years": "5年以上",
    "10+ Years": "10年以上",
    "15+ Years": "15年以上",
    "Service Area": "服务区域",
    "reviews": "评论",
    "No Reviews Yet": "暂无评论",
    "Years Exp": "年经验",
    "Are you a real estate agent?": "您是房产经纪人吗？",
    "Become an Agent": "成为经纪人",
    "Advanced Search": "高级搜索",
    "Year Built": "建造年份",
    "Added to favorites": "已添加到收藏",
    "Removed from favorites": "已从收藏中移除",
    "Check out this property": "查看此房产",
    "Removed from comparison": "已从比较中移除",
    "Added to comparison": "已添加到比较",
    "years exp.": "年经验",
    "Clear Search": "清除搜索",
    "Browse All Properties": "浏览所有房产",
    "Sale Price Range": "售价范围",
    "Quick Search": "快速搜索",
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
        'th': TRANSLATIONS_TH,
        'ru': TRANSLATIONS_RU,
        'zh_Hans': TRANSLATIONS_ZH,
    }
    
    print("=" * 60)
    print("Adding New Translations")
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
