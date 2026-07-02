from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
import openpyxl
import io

import database as db
import keyboards as kb
from config import MAIN_ADMIN_ID, FAN_NOMLARI, BLOK_TEST_NARXI
from states import AdminStates

router = Router()


async def admin_only(user_id: int) -> bool:
    return await db.is_admin(user_id, MAIN_ADMIN_ID)


# ---------- ADMIN PANEL OCHISH ----------

@router.message(F.text == "👑 Admin panel")
async def admin_panel(message: Message):
    if not await admin_only(message.from_user.id):
        return
    pending = await db.count_pending_payments()
    users_count = await db.count_users()
    await message.answer(
        f"👑 Admin panel\n\n"
        f"👥 Foydalanuvchilar: {users_count}\n"
        f"📥 Kutilayotgan to'lovlar: {pending}",
        reply_markup=kb.admin_panel_kb()
    )


# ---------- TO'LOVLARNI TASDIQLASH ----------

@router.callback_query(F.data == "admin_pending_payments")
async def admin_pending_payments(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    pending = await db.count_pending_payments()
    await callback.answer()
    if pending == 0:
        await callback.message.answer("✅ Hozircha kutilayotgan to'lovlar yo'q.")
    else:
        await callback.message.answer(
            f"📥 {pending} ta to'lov tasdiqlanishini kutmoqda.\n"
            "Ular sizga alohida xabar sifatida kelgan (chek rasmi bilan). "
            "O'sha xabarlardagi ✅/❌ tugmalaridan foydalaning."
        )


@router.callback_query(F.data.startswith("approve_"))
async def approve_payment(callback: CallbackQuery, bot: Bot):
    if not await admin_only(callback.from_user.id):
        await callback.answer("❌ Sizda ruxsat yo'q.", show_alert=True)
        return

    payment_id = int(callback.data.replace("approve_", ""))
    payment = await db.get_payment(payment_id)
    if not payment:
        await callback.answer("❌ To'lov topilmadi.", show_alert=True)
        return

    if payment[3] != "pending":
        await callback.answer("⚠️ Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
        return

    user_id = payment[1]
    await db.update_payment_status(payment_id, "approved", callback.from_user.id)
    await db.give_blok_test_huquqi(user_id)

    await callback.message.edit_caption(
        caption=callback.message.caption + "\n\n✅ TASDIQLANDI"
    )
    await callback.answer("✅ Tasdiqlandi!")

    try:
        await bot.send_message(
            user_id,
            f"✅ To'lovingiz tasdiqlandi!\n\n"
            "Endi \"🎯 Blok test\" tugmasini bosib, testni boshlashingiz mumkin."
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("reject_"))
async def reject_payment(callback: CallbackQuery, bot: Bot):
    if not await admin_only(callback.from_user.id):
        await callback.answer("❌ Sizda ruxsat yo'q.", show_alert=True)
        return

    payment_id = int(callback.data.replace("reject_", ""))
    payment = await db.get_payment(payment_id)
    if not payment:
        await callback.answer("❌ To'lov topilmadi.", show_alert=True)
        return

    if payment[3] != "pending":
        await callback.answer("⚠️ Bu to'lov allaqachon ko'rib chiqilgan.", show_alert=True)
        return

    user_id = payment[1]
    await db.update_payment_status(payment_id, "rejected", callback.from_user.id)

    await callback.message.edit_caption(
        caption=callback.message.caption + "\n\n❌ RAD ETILDI"
    )
    await callback.answer("❌ Rad etildi.")

    try:
        await bot.send_message(
            user_id,
            "❌ Chekingiz rad etildi. Sabab: chek noto'g'ri yoki summa mos kelmadi.\n"
            "Qayta to'lov qilib, to'g'ri chek yuboring."
        )
    except Exception:
        pass


# ---------- STATISTIKA ----------

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    users_count = await db.count_users()
    pending = await db.count_pending_payments()
    await callback.answer()
    await callback.message.answer(
        f"📊 Umumiy statistika:\n\n"
        f"👥 Jami foydalanuvchilar: {users_count}\n"
        f"📥 Kutilayotgan to'lovlar: {pending}\n"
        f"💰 Blok test narxi: {BLOK_TEST_NARXI:,} so'm"
    )


@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    users_count = await db.count_users()
    await callback.answer()
    await callback.message.answer(f"👥 Jami foydalanuvchilar soni: {users_count}")


# ---------- XABAR YUBORISH (BROADCAST) ----------

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_only(callback.from_user.id):
        return
    await state.set_state(AdminStates.xabar_yuborish)
    await callback.answer()
    await callback.message.answer("📢 Barcha foydalanuvchilarga yuboriladigan xabar matnini kiriting:")


@router.message(AdminStates.xabar_yuborish)
async def admin_broadcast_send(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    user_ids = await db.get_all_user_ids()
    yuborildi = 0
    xato = 0
    status_msg = await message.answer(f"⏳ Yuborilmoqda... (0/{len(user_ids)})")

    for uid in user_ids:
        try:
            await bot.send_message(uid, message.text)
            yuborildi += 1
        except Exception:
            xato += 1

    await status_msg.edit_text(f"✅ Xabar yuborildi!\n\n✅ Muvaffaqiyatli: {yuborildi}\n❌ Xato: {xato}")


# ---------- SAVOL IMPORT (Excel) ----------

@router.callback_query(F.data == "admin_import")
async def admin_import_start(callback: CallbackQuery, state: FSMContext):
    if not await admin_only(callback.from_user.id):
        return
    await callback.answer()
    await callback.message.answer(
        "📁 Qaysi fan uchun savol import qilmoqchisiz?",
        reply_markup=kb.fan_tanlash_kb("import")
    )


@router.callback_query(F.data.startswith("import_"))
async def admin_import_fan_tanlandi(callback: CallbackQuery, state: FSMContext):
    if not await admin_only(callback.from_user.id):
        return
    fan = callback.data.replace("import_", "")
    await state.set_state(AdminStates.savol_import)
    await state.update_data(fan=fan)
    await callback.answer()
    await callback.message.answer(
        f"📁 {FAN_NOMLARI.get(fan, fan)} uchun Excel (.xlsx) faylni yuboring.\n\n"
        "Format (ustunlar tartibi):\n"
        "Savol | Variant A | Variant B | Variant C | Variant D | To'g'ri javob (A/B/C/D)\n\n"
        "⚠️ Birinchi qator sarlavha bo'lishi kerak (o'tkazib yuboriladi)."
    )


@router.message(F.document, AdminStates.savol_import)
async def admin_import_file(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    fan = data["fan"]

    if not message.document.file_name.endswith(".xlsx"):
        await message.answer("❌ Faqat .xlsx (Excel) fayl yuboring.")
        return

    file = await bot.get_file(message.document.file_id)
    file_bytes = await bot.download_file(file.file_path)

    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes.read()))
        ws = wb.active

        qoshildi = 0
        xato = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row[0]:
                continue
            try:
                savol, a, b, c, d, togri = row[0], row[1], row[2], row[3], row[4], row[5]
                if str(togri).upper().strip() not in ("A", "B", "C", "D"):
                    xato += 1
                    continue
                await db.add_question(fan, str(savol), str(a), str(b), str(c), str(d), str(togri))
                qoshildi += 1
            except Exception:
                xato += 1

        await state.clear()
        await message.answer(
            f"✅ Import yakunlandi!\n\n"
            f"Fan: {FAN_NOMLARI.get(fan, fan)}\n"
            f"✅ Qo'shildi: {qoshildi} ta savol\n"
            f"❌ Xato qatorlar: {xato} ta"
        )
    except Exception as e:
        await message.answer(f"❌ Faylni o'qishda xatolik: {str(e)}")


# ---------- SAVOLLARNI O'CHIRISH ----------

@router.callback_query(F.data == "admin_delete_questions")
async def admin_delete_questions_start(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    await callback.answer()
    await callback.message.answer(
        "➖ Qaysi fan savollarini butunlay o'chirmoqchisiz?",
        reply_markup=kb.fan_tanlash_kb("delete")
    )


@router.callback_query(F.data.startswith("delete_"))
async def admin_delete_questions_confirm(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    fan = callback.data.replace("delete_", "")
    soni = await db.count_questions_by_fan(fan)
    await db.delete_questions_by_fan(fan)
    await callback.answer()
    await callback.message.answer(f"✅ {FAN_NOMLARI.get(fan, fan)} fanidan {soni} ta savol o'chirildi.")


# ---------- YORDAMCHI ADMINLAR ----------

@router.callback_query(F.data == "admin_add_admin")
async def admin_add_admin_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != MAIN_ADMIN_ID:
        await callback.answer("❌ Faqat bosh admin yordamchi qo'sha oladi.", show_alert=True)
        return
    await state.set_state(AdminStates.admin_qoshish)
    await callback.answer()
    await callback.message.answer("➕ Yangi yordamchi adminning Telegram ID raqamini yuboring:")


@router.message(AdminStates.admin_qoshish)
async def admin_add_admin_finish(message: Message, state: FSMContext):
    await state.clear()
    try:
        new_admin_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri format. Faqat raqam (ID) yuboring.")
        return

    await db.add_admin(new_admin_id, "yordamchi")
    await message.answer(f"✅ {new_admin_id} ID'li foydalanuvchi yordamchi admin qilib tayinlandi.")


@router.callback_query(F.data == "admin_remove_admin")
async def admin_remove_admin_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != MAIN_ADMIN_ID:
        await callback.answer("❌ Faqat bosh admin o'chira oladi.", show_alert=True)
        return
    await state.set_state(AdminStates.admin_ochirish)
    await callback.answer()
    await callback.message.answer("➖ O'chiriladigan adminning Telegram ID raqamini yuboring:")


@router.message(AdminStates.admin_ochirish)
async def admin_remove_admin_finish(message: Message, state: FSMContext):
    await state.clear()
    try:
        admin_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri format. Faqat raqam (ID) yuboring.")
        return

    await db.remove_admin(admin_id)
    await message.answer(f"✅ {admin_id} ID'li admin o'chirildi.")


@router.callback_query(F.data == "admin_list")
async def admin_list(callback: CallbackQuery):
    if not await admin_only(callback.from_user.id):
        return
    admins = await db.get_all_admins()
    await callback.answer()
    matn = f"👑 Bosh admin: {MAIN_ADMIN_ID}\n\n"
    if admins:
        matn += "🛠 Yordamchi adminlar:\n"
        for admin_id, role in admins:
            matn += f"— {admin_id}\n"
    else:
        matn += "🛠 Yordamchi adminlar yo'q."
    await callback.message.answer(matn)
