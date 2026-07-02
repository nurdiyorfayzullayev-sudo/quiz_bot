import aiosqlite
import datetime

DB_PATH = "quizbot.db"


async def init_db():
    """Bazani va jadvallarni yaratish (bot birinchi marta ishga tushganda chaqiriladi)"""
    async with aiosqlite.connect(DB_PATH) as db:
        # Foydalanuvchilar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                joined_at TEXT,
                blok_test_huquqi INTEGER DEFAULT 0,
                is_blocked INTEGER DEFAULT 0
            )
        """)

        # Savollar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fan TEXT NOT NULL,
                savol TEXT NOT NULL,
                variant_a TEXT NOT NULL,
                variant_b TEXT NOT NULL,
                variant_c TEXT NOT NULL,
                variant_d TEXT NOT NULL,
                togri_javob TEXT NOT NULL
            )
        """)

        # Bepul test natijalari (Kimyo/Biologiya alohida)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS free_test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                fan TEXT,
                togri INTEGER,
                jami INTEGER,
                sana TEXT
            )
        """)

        # Blok test natijalari
        await db.execute("""
            CREATE TABLE IF NOT EXISTS blok_test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                yonalish TEXT,
                kimyo_togri INTEGER,
                biologiya_togri INTEGER,
                matematika_togri INTEGER,
                ona_tili_togri INTEGER,
                tarix_togri INTEGER,
                umumiy_ball REAL,
                sana TEXT
            )
        """)

        # To'lovlar jadvali (chek tasdiqlash uchun)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                photo_file_id TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                reviewed_by INTEGER,
                reviewed_at TEXT
            )
        """)

        # Adminlar jadvali
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                role TEXT DEFAULT 'yordamchi',
                added_at TEXT
            )
        """)

        await db.commit()


# ---------- FOYDALANUVCHI FUNKSIYALARI ----------

async def add_user(user_id: int, username: str, full_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name, joined_at) VALUES (?, ?, ?, ?)",
            (user_id, username, full_name, datetime.datetime.now().isoformat())
        )
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return await cursor.fetchone()


async def get_all_user_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT user_id FROM users WHERE is_blocked = 0")
        rows = await cursor.fetchall()
        return [r[0] for r in rows]


async def count_users():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]


# ---------- SAVOLLAR ----------

async def add_question(fan, savol, a, b, c, d, togri):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO questions (fan, savol, variant_a, variant_b, variant_c, variant_d, togri_javob) VALUES (?,?,?,?,?,?,?)",
            (fan, savol, a, b, c, d, togri.upper())
        )
        await db.commit()


async def get_random_questions(fan: str, limit: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT * FROM questions WHERE fan = ? ORDER BY RANDOM() LIMIT ?",
            (fan, limit)
        )
        return await cursor.fetchall()


async def count_questions_by_fan(fan: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM questions WHERE fan = ?", (fan,))
        row = await cursor.fetchone()
        return row[0]


async def delete_questions_by_fan(fan: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM questions WHERE fan = ?", (fan,))
        await db.commit()


# ---------- BEPUL TEST NATIJALARI ----------

async def save_free_test_result(user_id, fan, togri, jami):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO free_test_results (user_id, fan, togri, jami, sana) VALUES (?,?,?,?,?)",
            (user_id, fan, togri, jami, datetime.datetime.now().isoformat())
        )
        await db.commit()


async def get_user_stats(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT fan, COUNT(*), AVG(togri*100.0/jami), MAX(togri*100.0/jami) FROM free_test_results WHERE user_id = ? GROUP BY fan",
            (user_id,)
        )
        return await cursor.fetchall()


# ---------- BLOK TEST ----------

async def give_blok_test_huquqi(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET blok_test_huquqi = blok_test_huquqi + 1 WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()


async def use_blok_test_huquqi(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET blok_test_huquqi = blok_test_huquqi - 1 WHERE user_id = ? AND blok_test_huquqi > 0",
            (user_id,)
        )
        await db.commit()


async def has_blok_test_huquqi(user_id: int) -> bool:
    user = await get_user(user_id)
    if not user:
        return False
    return user[4] > 0  # blok_test_huquqi ustuni


async def save_blok_test_result(user_id, yonalish, kimyo, biologiya, matem, ona_tili, tarix, ball):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO blok_test_results 
               (user_id, yonalish, kimyo_togri, biologiya_togri, matematika_togri, ona_tili_togri, tarix_togri, umumiy_ball, sana) 
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (user_id, yonalish, kimyo, biologiya, matem, ona_tili, tarix, ball, datetime.datetime.now().isoformat())
        )
        await db.commit()


async def get_blok_test_leaderboard(limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """SELECT u.username, u.full_name, b.umumiy_ball, b.sana 
               FROM blok_test_results b 
               JOIN users u ON u.user_id = b.user_id 
               ORDER BY b.umumiy_ball DESC LIMIT ?""",
            (limit,)
        )
        return await cursor.fetchall()


# ---------- TO'LOVLAR ----------

async def create_payment(user_id: int, photo_file_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO payments (user_id, photo_file_id, status, created_at) VALUES (?,?,?,?)",
            (user_id, photo_file_id, "pending", datetime.datetime.now().isoformat())
        )
        await db.commit()
        return cursor.lastrowid


async def get_payment(payment_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT * FROM payments WHERE id = ?", (payment_id,))
        return await cursor.fetchone()


async def update_payment_status(payment_id: int, status: str, reviewed_by: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE payments SET status = ?, reviewed_by = ?, reviewed_at = ? WHERE id = ?",
            (status, reviewed_by, datetime.datetime.now().isoformat(), payment_id)
        )
        await db.commit()


async def count_pending_payments():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM payments WHERE status = 'pending'")
        row = await cursor.fetchone()
        return row[0]


# ---------- ADMINLAR ----------

async def add_admin(user_id: int, role: str = "yordamchi"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO admins (user_id, role, added_at) VALUES (?, ?, ?)",
            (user_id, role, datetime.datetime.now().isoformat())
        )
        await db.commit()


async def remove_admin(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        await db.commit()


async def get_all_admins():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT user_id, role FROM admins")
        return await cursor.fetchall()


async def is_admin(user_id: int, main_admin_id: int) -> bool:
    if user_id == main_admin_id:
        return True
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return row is not None
