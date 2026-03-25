from aiogram import Router, F
from aiogram.types import CallbackQuery

from db import get_free_orders, get_courier_orders, assign_courier, update_order_status, get_order, get_courier_rating
from keyboards import courier_panel_kb, courier_take_kb, courier_status_kb

router = Router()


@router.callback_query(F.data == "courier_panel")
async def courier_panel(call: CallbackQuery):
    await call.message.edit_text("🚴 Панель курьера", reply_markup=courier_panel_kb())
    await call.answer()


@router.callback_query(F.data == "courier_free_orders")
async def free_orders(call: CallbackQuery):
    orders = await get_free_orders()
    if not orders:
        await call.message.edit_text("Свободных заказов пока нет.")
        await call.answer()
        return

    first = orders[0]
    await call.message.edit_text(
        f"🆕 Заказ #{first[0]}\n"
        f"{first[1]}\n"
        f"{first[2]} тг\n"
        f"{first[3]} км\n"
        f"{first[4]} -> {first[5]}",
        reply_markup=courier_take_kb(first[0])
    )
    await call.answer()


@router.callback_query(F.data.startswith("take_order:"))
async def take_order(call: CallbackQuery):
    order_id = int(call.data.split(":")[1])
    ok = await assign_courier(order_id, call.from_user.id)

    if not ok:
        await call.answer("Заказ уже взял другой курьер", show_alert=True)
        return

    await call.message.edit_text(f"✅ Заказ #{order_id} закреплён за вами.")
    await call.answer()


@router.callback_query(F.data == "courier_my_orders")
async def my_deliveries(call: CallbackQuery):
    orders = await get_courier_orders(call.from_user.id)
    if not orders:
        await call.message.edit_text("У вас нет доставок.")
        await call.answer()
        return

    first = orders[0]
    avg, count = await get_courier_rating(call.from_user.id)
    rating_text = f"⭐ Рейтинг: {round(avg, 2) if avg else 0} ({count} отзывов)"

    await call.message.edit_text(
        f"📦 Заказ #{first[0]}\n"
        f"{first[1]}\n"
        f"{first[2]} тг\n"
        f"Статус: {first[3]}\n"
        f"{first[4]} км\n\n"
        f"{rating_text}",
        reply_markup=courier_status_kb(first[0], first[3])
    )
    await call.answer()


@router.callback_query(F.data.startswith("status:"))
async def courier_status(call: CallbackQuery):
    _, order_id, new_status = call.data.split(":")
    await update_order_status(int(order_id), new_status)
    order = await get_order(int(order_id))

    await call.message.edit_text(
        f"📦 Заказ #{order[0]}\nСтатус обновлён: {new_status}",
        reply_markup=courier_status_kb(order[0], new_status)
    )
    await call.answer()
