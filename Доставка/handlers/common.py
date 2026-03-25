from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from db import add_user, get_user
from keyboards import main_menu
from config import SUPPORT_USERNAME, ADMIN_IDS

router = Router()


@router.message(CommandStart())
async def start_cmd(message: Message):
    await add_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    user = await get_user(message.from_user.id)
    is_admin = message.from_user.id in ADMIN_IDS
    is_courier = bool(user and user[4] == "courier")

    await message.answer(
        "🚀 Курьерский бот Алматы\n\n"
        "Создание заказов, Kaspi, геолокация, отзывы и отчёты.",
        reply_markup=main_menu(is_admin=is_admin, is_courier=is_courier),
    )


@router.callback_query(lambda c: c.data == "kaspi_info")
async def kaspi_info(call: CallbackQuery):
    await call.message.edit_text(
        "💳 Оплата Kaspi\n\n"
        "1. Создаёте заказ\n"
        "2. Получаете сумму\n"
        "3. Переводите оплату\n"
        "4. Отправляете команду /paid ID\n"
        "5. Админ подтверждает и заказ отправляется курьерам"
    )
    await call.answer()


@router.callback_query(lambda c: c.data == "support")
async def support_info(call: CallbackQuery):
    await call.message.edit_text(
        f"📞 Поддержка\n\n"
        f"Пишите сюда: @{SUPPORT_USERNAME}"
    )
    await call.answer()


@router.callback_query(lambda c: c.data == "back_menu")
async def back_menu(call: CallbackQuery):
    user = await get_user(call.from_user.id)
    is_admin = call.from_user.id in ADMIN_IDS
    is_courier = bool(user and user[4] == "courier")

    await call.message.edit_text(
        "🏠 Главное меню",
        reply_markup=main_menu(is_admin=is_admin, is_courier=is_courier),
    )
    await call.answer()
