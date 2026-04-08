import asyncio
import logging
import os
from decimal import Decimal, InvalidOperation

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, Router, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ----------------------------
# config.py
# ----------------------------
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
YUAN_RATE = Decimal(os.getenv("YUAN_RATE", "12.5"))

ANDROID_APP_URL = "https://m.anxinapk.com/rj/12201303.html"
IOS_APP_URL = "https://apps.apple.com/ru/app/%D0%B4%D1%8D%D0%B2%D1%83-poizon-%D0%BE%D1%84%D0%B8%D1%86%D0%B8%D0%B0%D0%BB%D1%8C%D0%BD%D0%BE%D0%B5/id6742818619"

REVIEWS_URL = "https://t.me/KulStorePFeedBack"
QUESTION_URL = "https://t.me/kulstoree"
ORDER_URL = "https://t.me/kulstoree"

# ----------------------------
# data.py
# ----------------------------
CATEGORIES = {
    "sneakers": "👟Кроссовки",
    "tshirts": "👕Футболки",
    "clothes": "👔Остальная одежда",
    "downjackets": "🧥Пуховики",
    "glasses_watches": "👓Очки и часы",
    "bags": "👜Сумки",
    "perfume": "💍Духи",
}

DELIVERY_LABELS = {
    "standard": "🚚 Стандартная доставка (~25 дней)",
    "express": "✈️ Экспресс доставка (~3 дня)",
}

DELIVERY_COSTS = {
    "standard": {
        "sneakers": 1900,
        "tshirts": 900,
        "clothes": 1500,
        "downjackets": 1900,
        "glasses_watches": 1900,
        "bags": 1400,
        "perfume": 1400,
    },
    "express": {
        "sneakers": 5750,
        "tshirts": 2800,
        "clothes": 3700,
        "downjackets": 4200,
        "glasses_watches": 7600,
        "bags": 3500,
        "perfume": 2800,
    },
}

# ----------------------------
# states.py
# ----------------------------
class CalcStates(StatesGroup):
    category = State()
    delivery = State()
    price = State()

# ----------------------------
# keyboards.py
# ----------------------------
def main_menu_kb():
    builder = InlineKeyboardBuilder()

    builder.button(text="🧮 Калькулятор стоимости", callback_data="calc:start")
    builder.button(text="📝 Оформить заказ", url=ORDER_URL)
    builder.button(text="⭐ Отзывы о нашей работе", url=REVIEWS_URL)
    builder.button(text="💬 Задать вопрос", url=QUESTION_URL)
    builder.button(text="📱 Скачать Poizon на Android", url=ANDROID_APP_URL)
    builder.button(text="📱 Скачать Poizon на iOS", url=IOS_APP_URL)

    builder.adjust(1, 1, 1, 1, 1, 1)
    return builder.as_markup()


def categories_kb():
    builder = InlineKeyboardBuilder()
    for key, title in CATEGORIES.items():
        builder.button(text=title, callback_data=f"cat:{key}")
    builder.button(text="⬅️ В меню", callback_data="menu:home")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def delivery_kb():
    builder = InlineKeyboardBuilder()
    for key, title in DELIVERY_LABELS.items():
        builder.button(text=title, callback_data=f"delivery:{key}")
    builder.button(text="⬅️ Назад", callback_data="calc:back")
    builder.adjust(1, 1, 1)
    return builder.as_markup()

# ----------------------------
# handlers.py
# ----------------------------
router = Router()


def calc_total(price_yuan: Decimal, category_key: str, delivery_key: str):
    delivery_cost = Decimal(str(DELIVERY_COSTS[delivery_key][category_key]))
    base_cost = (price_yuan + Decimal("60")) * YUAN_RATE
    total = base_cost + delivery_cost
    return (
        base_cost.quantize(Decimal("0.01")),
        delivery_cost.quantize(Decimal("0.01")),
        total.quantize(Decimal("0.01")),
    )


async def send_start_message(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "<b>👋 Добро пожаловать в бот группы KULSTORE!</b>\n\n"
        "Наша группа поможет Вам выкупить и доставить товары с Китайских площадок таких как:\n"
        "<b>POIZON (DEWU)</b>\n"
        "<b>95</b>\n\n"
        "Все расчеты производятся в боте, заказы и оплата <b>ТОЛЬКО В ЛИЧНЫХ СООБЩЕНИЯХ</b> по кнопке\n"
        "<b>📝 Оформить заказ</b>",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext):
    await send_start_message(message, state)


@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Действие отменено. Возвращаю в меню.", reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu:home")
async def menu_home(callback: CallbackQuery, state: FSMContext):
    await send_start_message(callback.message, state)
    await callback.answer()


@router.callback_query(F.data == "calc:start")
async def calc_start(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(CalcStates.category)
    await callback.message.edit_text(
        "Отлично! Для начала выбери категорию товара 👇",
        reply_markup=categories_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "calc:back")
async def calc_back(callback: CallbackQuery, state: FSMContext):
    await state.set_state(CalcStates.category)
    await callback.message.edit_text(
        "Выбери категорию товара 👇",
        reply_markup=categories_kb(),
    )
    await callback.answer()


@router.callback_query(StateFilter(CalcStates.category), F.data.startswith("cat:"))
async def choose_category(callback: CallbackQuery, state: FSMContext):
    category_key = callback.data.split(":", 1)[1]
    category_title = CATEGORIES.get(category_key)

    if not category_title:
        await callback.answer("Категория не найдена", show_alert=True)
        return

    await state.update_data(category_key=category_key, category_title=category_title)
    await state.set_state(CalcStates.delivery)

    await callback.message.edit_text(
        "Теперь выбери тип доставки 👇",
        reply_markup=delivery_kb(),
    )
    await callback.answer()


@router.callback_query(StateFilter(CalcStates.delivery), F.data.startswith("delivery:"))
async def choose_delivery(callback: CallbackQuery, state: FSMContext):
    delivery_key = callback.data.split(":", 1)[1]
    delivery_title = DELIVERY_LABELS.get(delivery_key)

    if not delivery_title:
        await callback.answer("Тип доставки не найден", show_alert=True)
        return

    await state.update_data(delivery_key=delivery_key, delivery_title=delivery_title)
    await state.set_state(CalcStates.price)

    await callback.message.edit_text(
        f"Доставка: <b>{delivery_title}</b>\n\n"
        "Теперь отправь цену товара в юанях.\n"
        "Пример: <code>1250</code> или <code>1250.50</code>",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(StateFilter(CalcStates.price))
async def process_price(message: Message, state: FSMContext):
    text = (message.text or "").replace(" ", "").replace(",", ".")
    try:
        price_yuan = Decimal(text)
        if price_yuan <= 0:
            raise InvalidOperation
    except InvalidOperation:
        await message.answer("Введите корректную цену в юанях, например <code>1250</code>.", parse_mode="HTML")
        return

    data = await state.get_data()
    category_title = data["category_title"]
    delivery_title = data["delivery_title"]
    category_key = data["category_key"]
    delivery_key = data["delivery_key"]

    base_cost, delivery_cost, total = calc_total(price_yuan, category_key, delivery_key)

    await state.clear()

    await message.answer(
        f"<b>💰 Итоговая стоимость товара: {total}₽</b>\n\n"
        f"Категория товара: <b>{category_title}</b>\n"
        f"Способ доставки: <b>{delivery_title}</b>\n"
        f"Цена товара: <b>{price_yuan}</b> ¥\n"
        f"Курс юаня: <b>{YUAN_RATE}</b> ₽\n"
        f"Стоимость доставки: <b>{delivery_cost}</b> ₽",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


@router.message(Command("calc"))
async def calc_command(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(CalcStates.category)
    await message.answer("Выбери категорию товара 👇", reply_markup=categories_kb())

# ----------------------------
# main.py
# ----------------------------
async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан в .env")

    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())