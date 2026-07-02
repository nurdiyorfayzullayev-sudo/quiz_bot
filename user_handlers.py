from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import CommandStart

import database as db
import keyboards as kb
from config import (
    MAIN_ADMIN_ID, FAN_NOMLARI, SAVOL_SONI, BALL_KOEFF,
    KARTA_RAQAMI, KARTA_EGASI, BLOK_TEST_NARXI, MAJBURIY_KANALLAR
)
from states import FreeTestState, BlokTestState

router = Router()


# ---------- OBUNA TEKSHIRISH ----------

async def check_majburiy_obuna(bot: Bot, user_id: int) -> bool:
    if not MAJBURIY_KANALLAR:
        return True
    for channel in MAJBURIY_KANALLAR:
        try:
            member = await bot.get_chat_member(channel, user_id)
            if member.status in ("left", "kicked"):
                return False
        except Exception:
            return False
    return True


# ---------- START ----------

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await db.add_user(message.from_user.id, message.from_user.username or "", message.from_user.full_name)

    if not await check_majburiy_obuna(message.bot, message.from_user.id):
        await message.answer(
            "👋 Botdan foydalanish uchun avval quyidagi kanal(lar)ga obuna bo'ling:",
            reply_markup=kb.majburiy_obuna_kb()
        )
        return

    is_admin = await db.is_admin(message.from_user.id, MAIN_ADMIN_ID)
    await message.answer(
        f"👋 Assalomu alaykum, {message.from_user.full_name}!\n\n"
        "Bu bot orqali Kimyo va Biologiya fanlaridan bepul test topshirishingiz, "
        "yoki to'liq Blok test (5 fan) orqali DTM formatida ball olishingiz mumkin.\n\n"
        "Quyidagi menyudan tanlang 👇",
        reply_markup=kb.main_menu_kb(is_admin)
    )


@router.callback_query(F.data == "check_obuna")
async def check_obuna_callback(callback: CallbackQuery):
    if await check_majburiy_obuna(callback.bot, callback.from_user.id):
        is_admin = await db.is_admin(callback.from_user.id, MAIN_ADMIN_ID)
        await callback.message.delete()
        await callback.message.answer("✅ Obuna tasdiqlandi! Botdan foydalanishingiz mumkin.",
                                       reply_markup=kb.main_menu_kb(is_admin))
    else:
        await callback.answer("❌ Siz hali barcha kanallarga obuna bo'lmagansiz!", show_alert=True)


@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    is_admin = await db.is_admin(callback.from_user.id, MAIN_ADMIN_ID)
    await callback.message.delete()
    await callback.message.answer("🏠 Bosh menyu", reply_markup=kb.main_menu_kb(is_admin))


# ---------- BEPUL TEST (Kimyo / Biologiya) ----------

@router.message(F.text == "📝 Test topshirish")
async def test_topshirish(message: Message):
    await message.answer("Qaysi fandan test topshirmoqchisiz?", reply_markup=kb.free_test_choice_kb())


@router.callback_query(F.data.startswith("free_test_"))
async def start_free_test(callback: CallbackQuery, state: FSMContext):
    fan = callback.data.replace("free_test_", "")
    savol_soni = 20  # bepul testda 20 tadan savol

    savollar = await db.get_random_questions(fan, savol_soni)
    if not savollar:
        await callback.answer("❌ Bu fandan hozircha savollar mavjud emas.", show_alert=True)
        return

    await state.set_state(FreeTestState.testda)
    await state.update_data(fan=fan, savollar=savollar, joriy_index=0, togri_soni=0)
    await callback.message.delete()
    await send_savol(callback.message, state)


async def send_savol(message: Message, state: FSMContext):
    data = await state.get_data()
    savollar = data["savollar"]
    idx = data["joriy_index"]

    if idx >= len(savollar):
        # Test tugadi
        togri = data["togri_soni"]
        jami = len(savollar)
        fan = data["fan"]
        await db.save_free_test_result(message.chat.id, fan, togri, jami)
        foiz = round(togri / jami * 100, 1)
        await state.clear()
        await message.answer(
            f"✅ Test yakunlandi!\n\n"
            f"Fan: {FAN_NOMLARI.get(fan, fan)}\n"
            f"To'g'ri javoblar: {togri}/{jami}\n"
            f"Natija: {foiz}%",
            reply_markup=kb.natija_kb()
        )
        return

    savol = savollar[idx]
    # savol tuple: id, fan, savol, variant_a, variant_b, variant_c, variant_d, togri_javob
    matn = f"❓ Savol {idx + 1}/{len(savollar)}\n\n{savol[2]}"
    await message.answer(matn, reply_markup=kb.javob_variantlari_kb(savol[3], savol[4], savol[5], savol[6]))


@router.callback_query(F.data.startswith("javob_"), FreeTestState.testda)
async def process_free_test_answer(callback: CallbackQuery, state: FSMContext):
    tanlangan = callback.data.replace("javob_", "")
    data = await state.get_data()
    savollar = data["savollar"]
    idx = data["joriy_index"]
    savol = savollar[idx]
    togri_javob = savol[7]

    if tanlangan == togri_javob:
        await callback.answer("✅ To'g'ri!")
        await state.update_data(togri_soni=data["togri_soni"] + 1)
    else:
        await callback.answer(f"❌ Noto'g'ri! To'g'ri javob: {togri_javob}", show_alert=True)

    await state.update_data(joriy_index=idx + 1)
    await callback.message.delete()
    await send_savol(callback.message, state)


# ---------- STATISTIKA ----------

@router.message(F.text == "📊 Mening statistikam")
async def mening_statistikam(message: Message):
    stats = await db.get_user_stats(message.from_user.id)
    if not stats:
        await message.answer("📊 Sizda hali test natijalari yo'q. Avval test topshiring!")
        return

    matn = "📊 Sizning statistikangiz:\n\n"
    for fan, soni, ortacha, eng_yaxshi in stats:
        matn += (
            f"{FAN_NOMLARI.get(fan, fan)}\n"
            f"  Urinishlar: {soni}\n"
            f"  O'rtacha: {round(ortacha, 1)}%\n"
            f"  Eng yaxshi: {round(eng_yaxshi, 1)}%\n\n"
        )
    await message.answer(matn)


# ---------- REYTING ----------

@router.message(F.text == "🏆 Reyting")
async def reyting(message: Message):
    leaderboard = await db.get_blok_test_leaderboard(10)
    if not leaderboard:
        await message.answer("🏆 Hozircha reytingda hech kim yo'q. Birinchi bo'ling!")
        return

    medals = ["🥇", "🥈", "🥉"]
    matn = "🏆 Blok test bo'yicha TOP-10:\n\n"
    for i, (username, full_name, ball, sana) in enumerate(leaderboard):
        belgi = medals[i] if i < 3 else f"{i + 1}."
        nom = f"@{username}" if username else full_name
        matn += f"{belgi} {nom} — {round(ball, 1)} ball\n"
    await message.answer(matn)


# ---------- YORDAM ----------

@router.message(F.text == "ℹ️ Yordam")
async def yordam(message: Message):
    await message.answer(
        "ℹ️ Bot qo'llanmasi:\n\n"
        "📝 Test topshirish — Kimyo yoki Biologiyadan bepul, 20 tadan savol\n"
        "🎯 Blok test — 5 fandan (Kimyo, Biologiya, Matematika, Ona tili, Tarix) "
        f"90 ta savol, {BLOK_TEST_NARXI:,} so'm\n"
        "📊 Statistikam — natijalaringiz tarixi\n"
        "🏆 Reyting — eng yuqori ball to'plaganlar\n\n"
        "Savol bo'lsa, admin bilan bog'laning."
    )


# ---------- BLOK TEST ----------

@router.message(F.text == "🎯 Blok test")
async def blok_test_menu(message: Message):
    has_huquq = await db.has_blok_test_huquqi(message.from_user.id)
    if has_huquq:
        await message.answer(
            "✅ Sizda blok test huquqi bor!\n\nQaysi fan sizning asosiy yo'nalishingiz?",
            reply_markup=kb.yonalish_tanlash_kb()
        )
    else:
        await message.answer(
            f"🎯 Blok test haqida:\n\n"
            f"🧪 Kimyo — {SAVOL_SONI['kimyo']} savol\n"
            f"🧬 Biologiya — {SAVOL_SONI['biologiya']} savol\n"
            f"➗ Matematika — {SAVOL_SONI['matematika']} savol\n"
            f"📖 Ona tili — {SAVOL_SONI['ona_tili']} savol\n"
            f"📜 Tarix — {SAVOL_SONI['tarix']} savol\n\n"
            f"💰 Narxi: {BLOK_TEST_NARXI:,} so'm (1 marta ishlash)\n\n"
            "Test yakunida DTM formatida ball hisoblanadi.",
            reply_markup=kb.blok_test_start_kb()
        )


@router.callback_query(F.data == "blok_info")
async def blok_info(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(
        "📋 Blok test — DTM (Davlat Test Markazi) formatida:\n\n"
        "Asosiy fan (siz tanlaysiz) — har savol 3.1 ball\n"
        "Ikkinchi fan (Kimyo/Biologiya) — har savol 2.1 ball\n"
        "Majburiy fanlar (Matematika, Ona tili, Tarix) — har savol 1.1 ball\n\n"
        "Maksimal ball: 189.0"
    )


@router.callback_query(F.data == "blok_tolov")
async def blok_tolov(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BlokTestState.tolov_kutilmoqda)
    await callback.message.delete()
    await callback.message.answer(
        f"💳 To'lov qilish uchun quyidagi kartaga {BLOK_TEST_NARXI:,} so'm o'tkazing:\n\n"
        f"💳 Karta: `{KARTA_RAQAMI}`\n"
        f"👤 Egasi: {KARTA_EGASI}\n\n"
        f"To'lovni amalga oshirgach, chek skrinshotini shu yerga rasm sifatida yuboring.",
        parse_mode="Markdown"
    )


@router.message(F.photo, BlokTestState.tolov_kutilmoqda)
async def chek_qabul_qilish(message: Message, state: FSMContext, bot: Bot):
    photo_file_id = message.photo[-1].file_id
    payment_id = await db.create_payment(message.from_user.id, photo_file_id)
    await state.clear()

    await message.answer(
        "✅ Chekingiz qabul qilindi va tekshiruvga yuborildi.\n"
        "Admin tasdiqlagach sizga xabar beriladi. ⏳"
    )

    # Barcha adminlarga yuborish
    admins = await db.get_all_admins()
    admin_ids = {a[0] for a in admins}
    admin_ids.add(MAIN_ADMIN_ID)

    for admin_id in admin_ids:
        try:
            await bot.send_photo(
                admin_id,
                photo_file_id,
                caption=(
                    f"💰 Yangi to'lov!\n\n"
                    f"👤 Foydalanuvchi: {message.from_user.full_name} "
                    f"(@{message.from_user.username or '—'})\n"
                    f"🆔 ID: {message.from_user.id}\n"
                    f"💵 Summa: {BLOK_TEST_NARXI:,} so'm"
                ),
                reply_markup=kb.payment_review_kb(payment_id)
            )
        except Exception:
            pass


@router.callback_query(F.data.startswith("yonalish_"))
async def yonalish_tanlash(callback: CallbackQuery, state: FSMContext):
    if not await db.has_blok_test_huquqi(callback.from_user.id):
        await callback.answer("❌ Sizda blok test huquqi yo'q. Avval to'lov qiling.", show_alert=True)
        return

    yonalish = callback.data.replace("yonalish_", "")  # "kimyo" yoki "biologiya"

    # Har fandan savollarni tortib olamiz
    barcha_savollar = []
    fan_indexlari = {}  # fan -> (boshlanish_idx, tugash_idx)

    for fan, soni in SAVOL_SONI.items():
        savollar = await db.get_random_questions(fan, soni)
        if len(savollar) < soni:
            await callback.answer(
                f"❌ {FAN_NOMLARI.get(fan, fan)} fanidan yetarli savol yo'q "
                f"({len(savollar)}/{soni}). Adminga murojaat qiling.",
                show_alert=True
            )
            return
        boshlanish = len(barcha_savollar)
        barcha_savollar.extend(savollar)
        fan_indexlari[fan] = (boshlanish, len(barcha_savollar))

    await db.use_blok_test_huquqi(callback.from_user.id)

    await state.set_state(BlokTestState.testda)
    await state.update_data(
        yonalish=yonalish,
        savollar=barcha_savollar,
        fan_indexlari=fan_indexlari,
        joriy_index=0,
        natijalar={"kimyo": 0, "biologiya": 0, "matematika": 0, "ona_tili": 0, "tarix": 0}
    )
    await callback.message.delete()
    await send_blok_savol(callback.message, state)


async def send_blok_savol(message: Message, state: FSMContext):
    data = await state.get_data()
    savollar = data["savollar"]
    idx = data["joriy_index"]

    if idx >= len(savollar):
        await finish_blok_test(message, state)
        return

    savol = savollar[idx]
    matn = f"❓ Savol {idx + 1}/{len(savollar)}\n\n{savol[2]}"
    await message.answer(matn, reply_markup=kb.javob_variantlari_kb(savol[3], savol[4], savol[5], savol[6]))


@router.callback_query(F.data.startswith("javob_"), BlokTestState.testda)
async def process_blok_test_answer(callback: CallbackQuery, state: FSMContext):
    tanlangan = callback.data.replace("javob_", "")
    data = await state.get_data()
    savollar = data["savollar"]
    idx = data["joriy_index"]
    savol = savollar[idx]
    togri_javob = savol[7]
    fan_indexlari = data["fan_indexlari"]
    natijalar = data["natijalar"]

    # Qaysi fanga tegishli ekanini aniqlash
    joriy_fan = None
    for fan, (boshlanish, tugash) in fan_indexlari.items():
        if boshlanish <= idx < tugash:
            joriy_fan = fan
            break

    if tanlangan == togri_javob:
        await callback.answer("✅ To'g'ri!")
        natijalar[joriy_fan] += 1
    else:
        await callback.answer("❌ Noto'g'ri!")

    await state.update_data(joriy_index=idx + 1, natijalar=natijalar)
    await callback.message.delete()
    await send_blok_savol(callback.message, state)


async def finish_blok_test(message: Message, state: FSMContext):
    data = await state.get_data()
    yonalish = data["yonalish"]
    natijalar = data["natijalar"]

    ikkinchi_fan = "biologiya" if yonalish == "kimyo" else "kimyo"

    ball = 0
    ball += natijalar[yonalish] * BALL_KOEFF["birinchi_fan"]
    ball += natijalar[ikkinchi_fan] * BALL_KOEFF["ikkinchi_fan"]
    ball += natijalar["matematika"] * BALL_KOEFF["majburiy_fan"]
    ball += natijalar["ona_tili"] * BALL_KOEFF["majburiy_fan"]
    ball += natijalar["tarix"] * BALL_KOEFF["majburiy_fan"]

    max_ball = (
        SAVOL_SONI[yonalish] * BALL_KOEFF["birinchi_fan"]
        + SAVOL_SONI[ikkinchi_fan] * BALL_KOEFF["ikkinchi_fan"]
        + SAVOL_SONI["matematika"] * BALL_KOEFF["majburiy_fan"]
        + SAVOL_SONI["ona_tili"] * BALL_KOEFF["majburiy_fan"]
        + SAVOL_SONI["tarix"] * BALL_KOEFF["majburiy_fan"]
    )

    await db.save_blok_test_result(
        message.chat.id, yonalish,
        natijalar["kimyo"], natijalar["biologiya"],
        natijalar["matematika"], natijalar["ona_tili"], natijalar["tarix"],
        ball
    )

    await state.clear()

    matn = (
        f"✅ Blok test yakunlandi!\n\n"
        f"📌 Yo'nalish: {FAN_NOMLARI[yonalish]} (birinchi fan)\n\n"
        f"🧪 Kimyo: {natijalar['kimyo']}/{SAVOL_SONI['kimyo']} to'g'ri\n"
        f"🧬 Biologiya: {natijalar['biologiya']}/{SAVOL_SONI['biologiya']} to'g'ri\n"
        f"➗ Matematika: {natijalar['matematika']}/{SAVOL_SONI['matematika']} to'g'ri\n"
        f"📖 Ona tili: {natijalar['ona_tili']}/{SAVOL_SONI['ona_tili']} to'g'ri\n"
        f"📜 Tarix: {natijalar['tarix']}/{SAVOL_SONI['tarix']} to'g'ri\n\n"
        f"🏆 UMUMIY BALL: {round(ball, 1)} / {round(max_ball, 1)}"
    )
    await message.answer(matn, reply_markup=kb.natija_kb(qayta_tolov=True))
