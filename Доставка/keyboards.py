from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu(is_admin=False, is_courier=False) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📦 Создать заказ", callback_data="create_order")
    kb.button(text="🧾 Мои заказы", callback_data="my_orders")
    kb.button(text="💳 Kaspi", callback_data="kaspi_info")
    kb.button(text="📞 Поддержка", callback_data="support")
    if is_courier:
        kb.button(text="🚴 Курьер", callback_data="courier_panel")
    if is_admin:
        kb.button(text="⚙️ Админка", callback_data="admin_panel")
    kb.adjust(1)
    return kb.as_markup()


def tariff_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🚗 Обычная", callback_data="tariff:standard")
    kb.button(text="⚡ Срочная", callback_data="tariff:urgent")
    kb.button(text="🌙 Ночная", callback_data="tariff:night")
    kb.adjust(1)
    return kb.as_markup()


def back_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Назад", callback_data="back_menu")
    return kb.as_markup()


def confirm_order_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить", callback_data="confirm_order")
    kb.button(text="❌ Отмена", callback_data="cancel_create")
    kb.adjust(1)
    return kb.as_markup()


def client_order_kb(order_id: int, can_confirm=False, can_cancel=False, can_review=False) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if can_cancel:
        kb.button(text="❌ Отменить заказ", callback_data=f"client_cancel:{order_id}")
    if can_confirm:
        kb.button(text="✅ Подтвердить получение", callback_data=f"client_confirm:{order_id}")
    if can_review:
        kb.button(text="⭐ Оставить отзыв", callback_data=f"review_start:{order_id}")
    kb.adjust(1)
    return kb.as_markup()


def courier_panel_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🆕 Свободные заказы", callback_data="courier_free_orders")
    kb.button(text="📦 Мои доставки", callback_data="courier_my_orders")
    kb.adjust(1)
    return kb.as_markup()


def courier_take_kb(order_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Взять заказ", callback_data=f"take_order:{order_id}")
    return kb.as_markup()


def courier_status_kb(order_id: int, status: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    if status == "accepted":
        kb.button(text="📍 На месте", callback_data=f"status:{order_id}:pickup")
        kb.button(text="🚚 В пути", callback_data=f"status:{order_id}:on_the_way")
    elif status == "pickup":
        kb.button(text="🚚 В пути", callback_data=f"status:{order_id}:on_the_way")
    elif status == "on_the_way":
        kb.button(text="📬 Доставлено", callback_data=f"status:{order_id}:delivered")
    kb.adjust(1)
    return kb.as_markup()


def admin_panel_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📊 Отчёты", callback_data="admin_reports")
    kb.button(text="💳 Оплаченные", callback_data="admin_paid")
    kb.button(text="🚴 Сделать курьером", callback_data="admin_make_courier_help")
    kb.adjust(1)
    return kb.as_markup()
