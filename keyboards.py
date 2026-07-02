from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from config import FAN_NOMLARI, BLOK_TEST_NARXI, MAJBURIY_KANALLAR


# ---------- ASOSIY MENYU ----------

def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="📝 Test topshirish")],
        [KeyboardButton(text="🎯 Blok test")],
        [KeyboardButton(text="📊 Mening statistikam"), KeyboardButton(text="🏆 Reyting")],
        [KeyboardButton(text="ℹ️ Yordam")],
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="👑 Admin panel")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def free_test_choice_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧪 Kimyo", callback_data="free_test_kimyo")],
        [InlineKeyboardButton(text="🧬 Biologiya", callback_data="free_test_biologiya")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")],
    ])


def blok_test_start_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💳 To'lov qilish ({BLOK_TEST_NARXI:,} so'm)", callback_data="blok_tolov")],
        [InlineKeyboardButton(text="📋 Blok test haqida", callback_data="blok_info")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")],
    ])


def tolov_yuborildi_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Chek yubordim", callback_data="chek_yuborish")],
    ])


def yonalish_tanlash_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧪 Kimyo (birinchi fan)", callback_data="yonalish_kimyo")],
        [InlineKeyboardButton(text="🧬 Biologiya (birinchi fan)", callback_data="yonalish_biologiya")],
    ])


def javob_variantlari_kb(a, b, c, d) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"A) {a}", callback_data="javob_A")],
        [InlineKeyboardButton(text=f"B) {b}", callback_data="javob_B")],
        [InlineKeyboardButton(text=f"C) {c}", callback_data="javob_C")],
        [InlineKeyboardButton(text=f"D) {d}", callback_data="javob_D")],
    ])


def natija_kb(qayta_tolov: bool = False) -> InlineKeyboardMarkup:
    buttons = []
    if qayta_tolov:
        buttons.append([InlineKeyboardButton(text="🔄 Qayta topshirish (yangi to'lov)", callback_data="blok_tolov")])
    buttons.append([InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def majburiy_obuna_kb() -> InlineKeyboardMarkup:
    buttons = [[InlineKeyboardButton(text=f"📢 {ch}", url=f"https://t.me/{ch.lstrip('@')}")] for ch in MAJBURIY_KANALLAR]
    buttons.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_obuna")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ---------- ADMIN PANEL ----------

def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Kutilayotgan to'lovlar", callback_data="admin_pending_payments")],
        [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin_users")],
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📢 Xabar yuborish", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📁 Savol import qilish", callback_data="admin_import")],
        [InlineKeyboardButton(text="➖ Fan savollarini o'chirish", callback_data="admin_delete_questions")],
        [InlineKeyboardButton(text="➕ Yordamchi admin qo'shish", callback_data="admin_add_admin")],
        [InlineKeyboardButton(text="➖ Yordamchi admin o'chirish", callback_data="admin_remove_admin")],
        [InlineKeyboardButton(text="📋 Adminlar ro'yxati", callback_data="admin_list")],
    ])


def payment_review_kb(payment_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_{payment_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_{payment_id}"),
        ]
    ])


def fan_tanlash_kb(prefix: str) -> InlineKeyboardMarkup:
    """Import/o'chirish uchun fan tanlash"""
    buttons = [[InlineKeyboardButton(text=nom, callback_data=f"{prefix}_{fan}")] for fan, nom in FAN_NOMLARI.items()]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
