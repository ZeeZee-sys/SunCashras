import asyncio
import json
import logging
import os
import random

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================== НАСТРОЙКИ ==================
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Юзернеймы кураторов БЕЗ @. Добавляйте сколько нужно.
CURATORS = [
    # "curator_one",
    # "curator_two",
    # "curator_three",
]

BANNER = "distributor.jpg"   # необязательный баннер для /start

DATA_DIR = os.getenv("DATA_DIR", ".")
os.makedirs(DATA_DIR, exist_ok=True)
ASSIGN_FILE = os.path.join(DATA_DIR, "assignments.json")  # user_id -> куратор
# ===============================================

TEXT_START = (
    "👋 <b>Добро пожаловать в SunCash!</b>\n\n"
    "Здесь собраны партнёрские предложения банков и сервисов. За то, что клиент "
    "оформляет продукт или приходит по приглашению, партнёр выплачивает вознаграждение.\n\n"
    "<blockquote>Размер выплаты зависит от конкретного предложения и условий партнёра. "
    "Гарантированного дохода нет.</blockquote>\n\n"
    "Выбери, что нужно 👇"
)

TEXT_EARN = (
    "💸 <b>Отлично, давай начнём!</b>\n\n"
    "Мы закрепили за тобой куратора. Он подберёт подходящее предложение, "
    "объяснит условия и расскажет, как получить вознаграждение.\n\n"
    "Куратор: <b>@{curator}</b>\n\n"
    "<i>Важно: никому не передавай свои карты, пароли и коды из СМС. "
    "Куратор их не запрашивает.</i>"
)

TEXT_HELP = (
    "💁 <b>Нужна помощь?</b>\n\n"
    "Твой куратор ответит на вопросы по заданиям, условиям и выплатам.\n\n"
    "Куратор: <b>@{curator}</b>\n\n"
    "<i>Никому не передавай карты, пароли и коды из СМС.</i>"
)

TEXT_NO_CURATORS = (
    "⏳ Сейчас все кураторы заняты. Попробуй чуть позже, мы обязательно ответим."
)

logging.basicConfig(level=logging.INFO)
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


# ---------- хранилище ----------
def load_assignments() -> dict:
    if os.path.exists(ASSIGN_FILE):
        with open(ASSIGN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_assignments(data: dict) -> None:
    with open(ASSIGN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


def get_curator(user_id: int) -> str | None:
    """Случайный куратор. Один раз выбранный остаётся закреплённым за человеком."""
    if not CURATORS:
        return None
    data = load_assignments()
    key = str(user_id)
    if data.get(key) not in CURATORS:
        data[key] = random.choice(CURATORS)
        save_assignments(data)
    return data[key]


# ---------- клавиатуры ----------
def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💸 Заработать", callback_data="earn")],
            [InlineKeyboardButton(text="🆘 Помощник", callback_data="help")],
        ]
    )


def curator_keyboard(curator: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Написать куратору", url=f"https://t.me/{curator}")]
        ]
    )


# ---------- хендлеры ----------
@dp.message(CommandStart())
async def on_start(message: Message):
    if os.path.exists(BANNER):
        await message.answer_photo(
            FSInputFile(BANNER), caption=TEXT_START, reply_markup=main_keyboard()
        )
    else:
        await message.answer(TEXT_START, reply_markup=main_keyboard())


async def give_curator(callback: CallbackQuery, text_template: str):
    await callback.answer()
    curator = get_curator(callback.from_user.id)
    if not curator:
        await callback.message.answer(TEXT_NO_CURATORS)
        return
    await callback.message.answer(
        text_template.format(curator=curator), reply_markup=curator_keyboard(curator)
    )


@dp.callback_query(F.data == "earn")
async def on_earn(callback: CallbackQuery):
    await give_curator(callback, TEXT_EARN)


@dp.callback_query(F.data == "help")
async def on_help(callback: CallbackQuery):
    await give_curator(callback, TEXT_HELP)


async def main():
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
