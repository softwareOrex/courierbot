import uuid
from aiogram import Router, F
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile

from config import UPLOAD_DIR, TARIFFS, KASPI_CARD, KASPI_RECEIVER
from db import (
    create_order,
    get_client_orders,
    get_order,
    mark_paid,
    cancel_order,
    complete_order,
    add_review,
    save_user_phone,
)
from keyboards import tariff_kb, confirm_order_kb, client_order_kb
from services.geo import haversine_km
from services.pricing import calc_delivery_price

router = Router()


class OrderState(StatesGroup):
    pickup_location = State()
    delivery_location = State()
    item = State()
    phone = State()
    comment = State()
    tariff = State()
    photo = State()
    preview = State()
    review_rating = State()
    review_comment = State()


@router.callback_query(F.data == "create_order")
async def create_order_start(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(OrderState.pickup_location)
    await call.message.edit_text("📍 Отправь геолокацию точки забора.")
    await call.answer()


@router.message(OrderState.pickup_location, F.location)
async def pickup_location(message: Message, state: FSMContext):
    await state.update_data(
        pickup_lat=message.location.latitude,
        pickup_lon=message.location.longitude,
        pickup_address=f"lat={message.location.latitude}, lon={message.location.longitude}",
    )
    await state.set_state(OrderState.delivery_location)
    await message.answer("🏁 Теперь отправь геолокацию точки доставки.")


@router.message(OrderState.delivery_location, F.location)
async def delivery_location(message: Message, state: FSMContext):
    data = await state.get_data()
    distance = haversine_km(
        data["pickup_lat"], data["pickup_lon"],
        message.location.latitude, message.location.longitude,
    )
    await state.update_data(
        delivery_lat=message.location.latitude,
        delivery_lon=message.location.longitude,
        delivery_address=f"lat={message.location.latitude}, lon={message.location.longitude}",
        distance_km=distance,
    )
    await state.set_state(OrderState.item)
    await message.answer(f"🗺 Расстояние: {distance} км\n\nЧто нужно доставить?")


@router.message(OrderState.item)
async def item_step(message: Message, state: FSMContext):
    await state.update_data(item_description=message.text.strip())
    await state.set_state(OrderState.phone)
    await message.answer("📞 Отправь номер телефона.")


@router.message(OrderState.phone)
async def phone_step(message: Message, state: FSMContext):
    phone = message.text.strip()
    await state.update_data(phone_number=phone)
    await save_user_phone(message.from_user.id, phone)
    await state.set_state(OrderState.comment)
    await message.answer("💬 Комментарий к заказу. Если нет — напиши 'нет'.")


@router.message(OrderState.comment)
async def comment_step(message: Message, state: FSMContext):
    await state.update_data(comment=message.text.strip())
    await state.set_state(OrderState.tariff)
    await message.answer("🚕 Выбери тариф:", reply_markup=tariff_kb())


@router.callback_query(OrderState.tariff, F.data.startswith("tariff:"))
async def tariff_step(call: CallbackQuery, state: FSMContext):
    tariff_key = call.data.split(":", 1)[1]
    data = await state.get_data()
    price = calc_delivery_price(data["distance_km"], tariff_key)

    await state.update_data(tariff_key=tariff_key, price=price)
    await state.set_state(OrderState.photo)

    await call.message.edit_text(
        f"💵 Предварительная цена: {price} тг\n"
        f"Тариф: {TARIFFS[tariff_key]['title']}\n\n"
        f"📷 Отправь фото товара или напиши 'нет'."
    )
    await call.answer()


@router.message(OrderState.photo, F.photo)
async def photo_step(message: Message, state: FSMContext):
    filename = f"{uuid.uuid4().hex}.jpg"
    path = UPLOAD_DIR / filename
    await message.bot.download(message.photo[-1], destination=path)
    await state.update_data(photo_path=str(path))
    await show_preview(message, state)


@router.message(OrderState.photo)
async def photo_skip(message: Message, state: FSMContext):
    if message.text and message.text.lower().strip() == "нет":
        await state.update_data(photo_path="")
        await show_preview(message, state)
        return

    await message.answer("Отправь фото или напиши 'нет'.")


async def show_preview(message: Message, state: FSMContext):
    data = await state.get_data()
    text = (
        f"📋 Подтверждение заказа\n\n"
        f"🗺 Расстояние: {data['distance_km']} км\n"
        f"📝 {data['item_description']}\n"
        f"🚕 {TARIFFS[data['tariff_key']]['title']}\n"
        f"💵 {data['price']} тг\n\n"
        f"После подтверждения переведи на Kaspi:\n"
        f"{KASPI_CARD}\n"
        f"{KASPI_RECEIVER}"
    )

    await state.set_state(OrderState.preview)

    if data.get("photo_path"):
        await message.answer_photo(
            FSInputFile(data["photo_path"]),
            caption=text,
            reply_markup=confirm_order_kb()
        )
    else:
        await message.answer(text, reply_markup=confirm_order_kb())


@router.callback_query(OrderState.preview, F.data == "confirm_order")
async def confirm_order_handler(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()

    order_id = await create_order({
        "client_id": call.from_user.id,
        "pickup_address": data["pickup_address"],
        "delivery_address": data["delivery_address"],
        "pickup_lat": data["pickup_lat"],
        "pickup_lon": data["pickup_lon"],
        "delivery_lat": data["delivery_lat"],
        "delivery_lon": data["delivery_lon"],
        "distance_km": data["distance_km"],
        "item_description": data["item_description"],
        "phone_number": data["phone_number"],
        "comment": data["comment"],
        "tariff_key": data["tariff_key"],
        "price": data["price"],
        "photo_path": data.get("photo_path", ""),
        "status": "waiting_payment",
        "payment_status": "waiting_payment",
    })

    await state.clear()

    await call.message.answer(
        f"✅ Заказ #{order_id} создан\n\n"
        f"💳 Переведи {data['price']} тг на Kaspi\n"
        f"{KASPI_CARD}\n"
        f"{KASPI_RECEIVER}\n\n"
        f"Потом отправь команду: /paid {order_id}",
        reply_markup=client_order_kb(order_id, can_cancel=True),
    )
    await call.answer()


@router.callback_query(F.data == "cancel_create")
async def cancel_create(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("❌ Создание заказа отменено.")
    await call.answer()


@router.message(F.text.regexp(r"^/paid\s+\d+$"))
async def paid_handler(message: Message):
    order_id = int(message.text.split()[1])
    order = await get_order(order_id)

    if not order or order[1] != message.from_user.id:
        await message.answer("Заказ не найден.")
        return

    await mark_paid(order_id)
    await message.answer("✅ Отметили заказ как оплаченный. Жди подтверждение админа.")


@router.callback_query(F.data == "my_orders")
async def my_orders(call: CallbackQuery):
    orders = await get_client_orders(call.from_user.id)
    if not orders:
        await call.message.edit_text("Заказов пока нет.")
        await call.answer()
        return

    text = "🧾 Последние заказы\n\n" + "\n".join(
        f"#{o[0]} | {o[1]} | {o[2]} тг | {o[3]}" for o in orders
    )
    await call.message.edit_text(text)
    await call.answer()


@router.callback_query(F.data.startswith("client_cancel:"))
async def client_cancel(call: CallbackQuery):
    order_id = int(call.data.split(":")[1])
    await cancel_order(order_id)
    await call.message.edit_text(f"❌ Заказ #{order_id} отменён.")
    await call.answer()


@router.callback_query(F.data.startswith("client_confirm:"))
async def client_confirm(call: CallbackQuery, state: FSMContext):
    order_id = int(call.data.split(":")[1])
    await complete_order(order_id)
    await state.update_data(review_order_id=order_id)
    await state.set_state(OrderState.review_rating)
    await call.message.edit_text("✅ Получение подтверждено.\n\nПоставь оценку курьеру от 1 до 5.")
    await call.answer()


@router.message(OrderState.review_rating)
async def review_rating(message: Message, state: FSMContext):
    if not message.text.isdigit() or not 1 <= int(message.text) <= 5:
        await message.answer("Нужно число от 1 до 5.")
        return

    await state.update_data(review_rating=int(message.text))
    await state.set_state(OrderState.review_comment)
    await message.answer("Напиши короткий отзыв или 'нет'.")


@router.message(OrderState.review_comment)
async def review_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    order = await get_order(data["review_order_id"])

    if not order or not order[2]:
        await message.answer("Не удалось сохранить отзыв.")
        await state.clear()
        return

    await add_review(
        order_id=order[0],
        courier_id=order[2],
        client_id=message.from_user.id,
        rating=data["review_rating"],
        comment="" if message.text.lower() == "нет" else message.text,
    )
    await state.clear()
    await message.answer("⭐ Спасибо за отзыв.")
