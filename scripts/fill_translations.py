#!/usr/bin/env python
"""
Script to fill in missing translations and remove fuzzy flags.
Run this script from the project root directory.
Usage: python scripts/fill_translations.py
"""
import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import polib

# New translations for all languages
NEW_TRANSLATIONS = {
    'ru': {
        "Optional": "Необязательно",
        "Tell potential clients about yourself, your experience, and what makes you stand out...": "Расскажите потенциальным клиентам о себе, своем опыте и о том, что выделяет вас...",
        "Business Phone": "Рабочий телефон",
        "Your business contact number": "Ваш рабочий контактный номер",
        "Your profile will be reviewed by our team. Once verified, you'll be able to list properties and appear in agent searches.": "Ваш профиль будет проверен нашей командой. После верификации вы сможете размещать объекты и появляться в поиске агентов.",
        "Would you like to remove this property from your favorites?": "Вы хотите удалить эту недвижимость из избранного?",
        "Any personal notes for this property will also be removed.": "Все личные заметки для этой недвижимости также будут удалены.",
        "An error occurred": "Произошла ошибка",
        "Notes saved successfully": "Заметки успешно сохранены",
        "Pinned": "Закреплено",
        "If unchecked, the message will only be deleted for you.": "Если не отмечено, сообщение будет удалено только для вас.",
        "This message will only be deleted for you.": "Это сообщение будет удалено только для вас.",
        "You can only delete messages for everyone within 24 hours of sending.": "Вы можете удалить сообщения для всех только в течение 24 часов после отправки.",
        "This action cannot be undone. All messages in this conversation will be removed from your inbox.": "Это действие нельзя отменить. Все сообщения в этом разговоре будут удалены из вашего почтового ящика.",
        "Save messages to yourself": "Сохранить сообщения для себя",
        "Saved Messages": "Сохраненные сообщения",
        "Cannot delete Saved Messages conversation": "Невозможно удалить разговор «Сохраненные сообщения»",
        "Delete Conversation": "Удалить чат",
        "Delete conversation": "Удалить чат",
        "Access Denied": "Доступ запрещен",
        "You don't have permission to access this page.": "У вас нет разрешения на доступ к этой странице.",
        "The page you're looking for doesn't exist.": "Страница, которую вы ищете, не существует.",
        "Server Error": "Ошибка сервера",
        "Something went wrong on our end. Please try again later.": "Что-то пошло не так с нашей стороны. Пожалуйста, попробуйте позже.",
        "Summarize your experience in a few words": "Кратко опишите свой опыт",
        "Share your experience with this property. What did you like or dislike? Was the property as described? Would you recommend it to others?": "Поделитесь своим опытом с этой недвижимостью. Что вам понравилось или не понравилось? Соответствовала ли недвижимость описанию? Порекомендовали бы вы её другим?",
        "Be honest and fair in your assessment": "Будьте честны и справедливы в своей оценке",
        "Focus on the property and its features": "Сосредоточьтесь на недвижимости и её особенностях",
        "Avoid personal information about the agent or owner": "Избегайте личной информации об агенте или владельце",
        "Keep your review respectful and constructive": "Сохраняйте уважительный и конструктивный тон отзыва",
        "Only review properties you have personally visited or experienced": "Оставляйте отзывы только о недвижимости, которую вы лично посетили",
        "Title": "Заголовок",
        "Comment": "Комментарий",
    },
    'th': {
        "Optional": "ไม่บังคับ",
        "Tell potential clients about yourself, your experience, and what makes you stand out...": "บอกลูกค้าที่มีศักยภาพเกี่ยวกับตัวคุณ ประสบการณ์ของคุณ และสิ่งที่ทำให้คุณโดดเด่น...",
        "Business Phone": "โทรศัพท์ธุรกิจ",
        "Your business contact number": "หมายเลขติดต่อธุรกิจของคุณ",
        "Your profile will be reviewed by our team. Once verified, you'll be able to list properties and appear in agent searches.": "โปรไฟล์ของคุณจะได้รับการตรวจสอบโดยทีมงานของเรา เมื่อยืนยันแล้ว คุณจะสามารถลงประกาศอสังหาริมทรัพย์และปรากฏในการค้นหาตัวแทน",
        "Would you like to remove this property from your favorites?": "คุณต้องการลบอสังหาริมทรัพย์นี้ออกจากรายการโปรดหรือไม่?",
        "Any personal notes for this property will also be removed.": "บันทึกส่วนตัวทั้งหมดสำหรับอสังหาริมทรัพย์นี้จะถูกลบด้วย",
        "An error occurred": "เกิดข้อผิดพลาด",
        "Notes saved successfully": "บันทึกโน้ตสำเร็จแล้ว",
        "Pinned": "ปักหมุดแล้ว",
        "If unchecked, the message will only be deleted for you.": "หากไม่เลือก ข้อความจะถูกลบเฉพาะสำหรับคุณเท่านั้น",
        "This message will only be deleted for you.": "ข้อความนี้จะถูกลบเฉพาะสำหรับคุณเท่านั้น",
        "You can only delete messages for everyone within 24 hours of sending.": "คุณสามารถลบข้อความสำหรับทุกคนได้ภายใน 24 ชั่วโมงหลังจากส่ง",
        "This action cannot be undone. All messages in this conversation will be removed from your inbox.": "การดำเนินการนี้ไม่สามารถยกเลิกได้ ข้อความทั้งหมดในการสนทนานี้จะถูกลบออกจากกล่องจดหมายของคุณ",
        "Save messages to yourself": "บันทึกข้อความถึงตัวเอง",
        "Saved Messages": "ข้อความที่บันทึกไว้",
        "Cannot delete Saved Messages conversation": "ไม่สามารถลบการสนทนา \"ข้อความที่บันทึกไว้\" ได้",
        "Delete Conversation": "ลบการสนทนา",
        "Delete conversation": "ลบการสนทนา",
        "Access Denied": "การเข้าถึงถูกปฏิเสธ",
        "You don't have permission to access this page.": "คุณไม่มีสิทธิ์เข้าถึงหน้านี้",
        "The page you're looking for doesn't exist.": "ไม่พบหน้าที่คุณกำลังค้นหา",
        "Server Error": "ข้อผิดพลาดของเซิร์ฟเวอร์",
        "Something went wrong on our end. Please try again later.": "เกิดข้อผิดพลาดจากฝั่งเรา กรุณาลองใหม่อีกครั้งในภายหลัง",
        "Summarize your experience in a few words": "สรุปประสบการณ์ของคุณในไม่กี่คำ",
        "Share your experience with this property. What did you like or dislike? Was the property as described? Would you recommend it to others?": "แบ่งปันประสบการณ์ของคุณกับอสังหาริมทรัพย์นี้ คุณชอบหรือไม่ชอบอะไร? อสังหาริมทรัพย์ตรงตามที่อธิบายไว้หรือไม่? คุณจะแนะนำให้คนอื่นหรือไม่?",
        "Be honest and fair in your assessment": "ซื่อสัตย์และยุติธรรมในการประเมินของคุณ",
        "Focus on the property and its features": "มุ่งเน้นที่อสังหาริมทรัพย์และคุณสมบัติของมัน",
        "Avoid personal information about the agent or owner": "หลีกเลี่ยงข้อมูลส่วนตัวเกี่ยวกับตัวแทนหรือเจ้าของ",
        "Keep your review respectful and constructive": "รักษาความเคารพและสร้างสรรค์ในรีวิวของคุณ",
        "Only review properties you have personally visited or experienced": "รีวิวเฉพาะอสังหาริมทรัพย์ที่คุณเคยเยี่ยมชมหรือมีประสบการณ์ด้วยตนเอง",
        "Title": "หัวข้อ",
        "Comment": "ความคิดเห็น",
    },
    'zh_Hans': {
        "Optional": "可选",
        "Tell potential clients about yourself, your experience, and what makes you stand out...": "向潜在客户介绍您自己、您的经验以及您的独特之处...",
        "Business Phone": "商务电话",
        "Your business contact number": "您的商务联系电话",
        "Your profile will be reviewed by our team. Once verified, you'll be able to list properties and appear in agent searches.": "您的资料将由我们的团队审核。验证后，您将能够发布房产并出现在经纪人搜索中。",
        "Would you like to remove this property from your favorites?": "您想从收藏夹中移除此房产吗？",
        "Any personal notes for this property will also be removed.": "此房产的所有个人备注也将被删除。",
        "An error occurred": "发生错误",
        "Notes saved successfully": "备注保存成功",
        "Pinned": "已置顶",
        "If unchecked, the message will only be deleted for you.": "如果未选中，消息将仅为您删除。",
        "This message will only be deleted for you.": "此消息将仅为您删除。",
        "You can only delete messages for everyone within 24 hours of sending.": "您只能在发送后24小时内为所有人删除消息。",
        "This action cannot be undone. All messages in this conversation will be removed from your inbox.": "此操作无法撤消。此对话中的所有消息将从您的收件箱中删除。",
        "Save messages to yourself": "保存消息给自己",
        "Saved Messages": "已保存的消息",
        "Cannot delete Saved Messages conversation": "无法删除「已保存的消息」对话",
        "Delete Conversation": "删除对话",
        "Delete conversation": "删除对话",
        "Access Denied": "访问被拒绝",
        "You don't have permission to access this page.": "您没有权限访问此页面。",
        "The page you're looking for doesn't exist.": "您要查找的页面不存在。",
        "Server Error": "服务器错误",
        "Something went wrong on our end. Please try again later.": "我们这边出了点问题。请稍后再试。",
        "Summarize your experience in a few words": "用几句话总结您的体验",
        "Share your experience with this property. What did you like or dislike? Was the property as described? Would you recommend it to others?": "分享您对这处房产的体验。您喜欢或不喜欢什么？房产是否与描述相符？您会推荐给其他人吗？",
        "Be honest and fair in your assessment": "在评估中保持诚实和公正",
        "Focus on the property and its features": "专注于房产及其特点",
        "Avoid personal information about the agent or owner": "避免涉及经纪人或业主的个人信息",
        "Keep your review respectful and constructive": "保持评论的尊重和建设性",
        "Only review properties you have personally visited or experienced": "仅评论您亲自参观或体验过的房产",
        "Title": "标题",
        "Comment": "评论",
    }
}


def fill_translations():
    """Fill in missing translations and remove fuzzy flags."""
    print("=" * 60)
    print("Filling Missing Translations and Removing Fuzzy Flags")
    print("=" * 60)
    
    total_updated = 0
    total_fuzzy_removed = 0
    
    for lang, translations in NEW_TRANSLATIONS.items():
        po_path = os.path.join(project_root, 'locale', lang, 'LC_MESSAGES', 'django.po')
        
        if not os.path.exists(po_path):
            print(f"Warning: {po_path} not found, skipping...")
            continue
        
        print(f"\nProcessing {lang}...")
        po = polib.pofile(po_path)
        updated = 0
        fuzzy_removed = 0
        
        # Fill in translations
        for entry in po:
            if entry.msgid in translations:
                if not entry.msgstr or entry.msgstr == "":
                    entry.msgstr = translations[entry.msgid]
                    updated += 1
                # Remove fuzzy flag if present
                if 'fuzzy' in entry.flags:
                    entry.flags.remove('fuzzy')
                    fuzzy_removed += 1
        
        # Also remove fuzzy flags from entries that have translations
        for entry in po.fuzzy_entries():
            if entry.msgstr and entry.msgstr != "":
                entry.flags.remove('fuzzy')
                fuzzy_removed += 1
        
        po.save()
        print(f"  Updated {updated} entries")
        print(f"  Removed {fuzzy_removed} fuzzy flags")
        
        total_updated += updated
        total_fuzzy_removed += fuzzy_removed
        
        # Compile the .mo file
        mo_path = po_path.replace('.po', '.mo')
        po.save_as_mofile(mo_path)
        print(f"  Compiled {mo_path}")
    
    print("\n" + "=" * 60)
    print(f"Total entries updated: {total_updated}")
    print(f"Total fuzzy flags removed: {total_fuzzy_removed}")
    print("=" * 60)
    print("\nDone! Restart your Django server to see the changes.")


if __name__ == '__main__':
    fill_translations()
