from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from config import ADMIN_IDS
from db import confirm_payment_and_publish, set_user_role, get_order_stats
from services.reports import daily_report
from keyboards import admin_panel_kb

router = Router()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.callback_query(F.data == "admin_panel")
async def admin_panel(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return

    await call.message.edit_text(
        "⚙️ Админка\n\n"
        "Здесь управление сервисом.",
        reply_markup=admin_panel_kb()
    )
    await call.answer()


@router.callback_query(F.data == "admin_reports")
async def admin_reports(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return

    stats = await get_order_stats()
    rows = await daily_report()

    text = (
        "📊 Общая статистика\n\n"
        f"👥 Пользователи: {stats['total_users']}\n"
        f"🚴 Курьеры: {stats['total_couriers']}\n"
        f"📦 Всего заказов: {stats['total_orders']}\n"
        f"💰 Завершённая выручка: {stats['completed_revenue']} тг\n\n"
        "📅 По дням:\n"
    )

    if rows:
        for day, orders, revenue in rows:
            text += f"{day}: {orders} заказ(ов), {revenue} тг\n"
    else:
        text += "Пока нет данных."

    await call.message.edit_text(text)
    await call.answer()


@router.callback_query(F.data == "admin_paid")
async def admin_paid_info(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return

    await call.message.edit_text(
        "💳 Для подтверждения оплаты используй команду:\n\n"
        "/confirm ORDER_ID"
    )
    await call.answer()


@router.callback_query(F.data == "admin_make_courier_help")
async def admin_make_courier_help(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        await call.answer("Нет доступа", show_alert=True)
        return

    await call.message.edit_text(
        "🚴 Чтобы назначить курьера, используй:\n\n"
        "/make_courier USER_ID"
    )
    await call.answer()


@router.message(F.text.regexp(r"^/make_courier\s+\d+$"))
async def make_courier(message: Message):
    if not is_admin(message.from_user.id):
        return

    user_id = int(message.text.split()[1])
    await set_user_role(user_id, "courier")
    await message.answer(f"✅ {user_id} назначен курьером")


@router.message(F.text.regexp(r"^/confirm\s+\d+$"))
async def confirm_payment(message: Message):
    if not is_admin(message.from_user.id):
        return

    order_id = int(message.text.split()[1])
    await confirm_payment_and_publish(order_id)
    await message.answer(f"✅ Заказ #{order_id} подтвержден и опубликован для курьеров.")


@router.message(F.text == "/report")
async def report_cmd(message: Message):
    if not is_admin(message.from_user.id):
        return

    rows = await daily_report()
    if not rows:
        await message.answer("Пока нет данных.")
        return

    text = "📊 Отчёт по дням\n\n"
    for day, orders, revenue in rows:
        text += f"{day}: {orders} заказ(ов), {revenue} тг\n"

    await message.answer(text)
