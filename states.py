from aiogram.fsm.state import State, StatesGroup


class FreeTestState(StatesGroup):
    testda = State()          # test jarayonida
    fan = State()
    savollar = State()
    joriy_index = State()
    togri_soni = State()


class BlokTestState(StatesGroup):
    tolov_kutilmoqda = State()   # chek yuborishni kutmoqda
    yonalish_tanlash = State()   # Kimyo/Biologiya birinchi fan tanlash
    testda = State()             # 90 ta savol jarayonida


class AdminStates(StatesGroup):
    admin_qoshish = State()      # yordamchi admin ID kutilmoqda
    admin_ochirish = State()
    savol_import = State()       # Excel fayl kutilmoqda
    xabar_yuborish = State()     # broadcast matni kutilmoqda
    rad_etish_sababi = State()   # to'lovni rad etish sababi
