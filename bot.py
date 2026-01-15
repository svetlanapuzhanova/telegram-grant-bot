import asyncio
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.filters.state import State, StatesGroup

# ---------- НАСТРОЙКИ ----------
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 355183541

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ---------- FSM для консультации ----------
class Consultation(StatesGroup):
    waiting_for_name = State()
    waiting_for_comment = State()

# ---------- Файл FAQ ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FAQ_PATH = os.path.join(BASE_DIR, "faq.txt")

def load_faq():
    faq_list = []
    try:
        with open(FAQ_PATH, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split("|")
                if len(parts) == 2:  # заголовок и текст
                    title, text = parts
                    faq_list.append(f"*{title}*\n{text}")
    except FileNotFoundError:
        faq_list.append("❌ Файл FAQ не найден.")
    return faq_list

# ---------- КНОПКИ ----------
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏆 Актуальные конкурсы")],
        [KeyboardButton(text="📅 Мероприятия")],
        [KeyboardButton(text="❓ Частые вопросы")],
        [KeyboardButton(text="📝 Записаться на консультацию")]
    ],
    resize_keyboard=True
)

faq_submenu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📚 Методические материалы")],
        [KeyboardButton(text="⬅️ Назад в главное меню")]
    ],
    resize_keyboard=True
)

back_button = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="⬅️ Назад")]],
    resize_keyboard=True
)

# ---------- СТАРТ ----------
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "👋 Привет!\n\nЯ — навигатор по молодежным инициативам.\nВыбери нужный раздел ниже.",
        reply_markup=main_menu
    )

# ---------- Главное меню ----------
@dp.message(lambda m: m.text == "🏆 Актуальные конкурсы")
async def contests(message: types.Message):
    await message.answer(
        "🏆 *Актуальные конкурсы*\n\n"
        "Здесь будет информация о действующих конкурсах:\n"
        "• названия\n"
        "• сроки\n"
        "• требования\n\n"
        "⬇️ Для подачи заявки используй официальный сервис.",
        parse_mode="Markdown",
        reply_markup=back_button
    )

@dp.message(lambda m: m.text == "📅 Мероприятия")
async def events(message: types.Message):
    await message.answer(
        "📅 *Мероприятия*\n\n"
        "В этом разделе ты найдёшь актуальные мероприятия, встречи и обучающие события.",
        parse_mode="Markdown",
        reply_markup=back_button
    )

# ---------- FAQ ----------
@dp.message(lambda m: m.text == "❓ Частые вопросы")
async def faq(message: types.Message):
    faq_list = load_faq()
    for item in faq_list:
        await message.answer(item, parse_mode="Markdown")
    # Показываем подменю после FAQ
    await message.answer("Выберите действие ниже:", reply_markup=faq_submenu)

@dp.message(lambda m: m.text == "📚 Методические материалы")
async def materials(message: types.Message):
    await message.answer(
        "📚 *Методические материалы*\n\n"
        "Здесь будут размещены полезные документы, инструкции и шаблоны для участников.",
        parse_mode="Markdown",
        reply_markup=faq_submenu
    )

@dp.message(lambda m: m.text == "⬅️ Назад в главное меню")
async def back_to_main(message: types.Message):
    await message.answer("🏠 Главное меню", reply_markup=main_menu)

# ---------- Запись на консультацию ----------
@dp.message(lambda m: m.text == "📝 Записаться на консультацию")
async def consultation_start(message: types.Message, state: FSMContext):
    await message.answer(
        "📝 Отлично! Давай начнем запись на консультацию.\nКак тебя зовут?",
        reply_markup=back_button
    )
    await state.set_state(Consultation.waiting_for_name)

@dp.message(Consultation.waiting_for_name)
async def consultation_name(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await message.answer("🏠 Главное меню", reply_markup=main_menu)
        await state.clear()
        return
    await state.update_data(name=message.text)
    await message.answer(
        "Отлично! А теперь напиши вопрос или комментарий для администратора:",
        reply_markup=back_button
    )
    await state.set_state(Consultation.waiting_for_comment)

@dp.message(Consultation.waiting_for_comment)
async def consultation_comment(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await message.answer("🏠 Главное меню", reply_markup=main_menu)
        await state.clear()
        return
    data = await state.get_data()
    name = data.get("name")
    comment = message.text
    username = message.from_user.username or "не указан"

    # Отправка админу
    await bot.send_message(
        ADMIN_ID,
        f"Новая запись на консультацию:\n\nИмя: {name}\nНик: @{username}\nКомментарий: {comment}"
    )

    await message.answer("✅ Спасибо! Твоя запись отправлена администратору.", reply_markup=main_menu)
    await state.clear()

# ---------- Запуск ----------
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
