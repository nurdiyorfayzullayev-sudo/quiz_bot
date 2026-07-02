import os

# Bot token (Railway'da Environment Variables orqali kiritiladi)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "SHU_YERGA_TOKEN_YOZILMAYDI")

# Bosh admin - sizning Telegram ID'ingiz (raqam, @username emas)
MAIN_ADMIN_ID = int(os.environ.get("MAIN_ADMIN_ID", "0"))

# To'lov rekvizitlari
KARTA_RAQAMI = os.environ.get("KARTA_RAQAMI", "8600 0000 0000 0000")
KARTA_EGASI = os.environ.get("KARTA_EGASI", "F. NURDIYOR")
BLOK_TEST_NARXI = 5000  # so'm

# Majburiy obuna kanallari (kanal username, masalan @mening_kanalim)
# Bo'sh qoldirsangiz majburiy obuna o'chiq bo'ladi
MAJBURIY_KANALLAR = []  # misol: ["@kanal1", "@kanal2"]

# Blok test ball koeffitsientlari
BALL_KOEFF = {
    "birinchi_fan": 3.1,      # tanlangan asosiy fan (Kimyo yoki Biologiya)
    "ikkinchi_fan": 2.1,      # ikkinchisi (avtomatik)
    "majburiy_fan": 1.1,      # Matematika, Ona tili, Tarix
}

# Har fandan nechta savol
SAVOL_SONI = {
    "kimyo": 30,
    "biologiya": 30,
    "matematika": 10,
    "ona_tili": 10,
    "tarix": 10,
}

FAN_NOMLARI = {
    "kimyo": "🧪 Kimyo",
    "biologiya": "🧬 Biologiya",
    "matematika": "➗ Matematika",
    "ona_tili": "📖 Ona tili",
    "tarix": "📜 Tarix",
}
