from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "PASTE_YOUR_BOT_TOKEN")
DB_NAME = os.getenv("DB_NAME", "courier_bot.db")
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "your_support_username")

ADMIN_IDS = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "123456789").split(",")
    if x.strip().isdigit()
}

KASPI_CARD = os.getenv("KASPI_CARD", "+7 777 777 77 77")
KASPI_RECEIVER = os.getenv("KASPI_RECEIVER", "Courier Service KZ")

TARIFFS = {
    "standard": {"title": "Обычная", "base_price": 1200, "multiplier": 1.0},
    "urgent": {"title": "Срочная", "base_price": 1700, "multiplier": 1.25},
    "night": {"title": "Ночная", "base_price": 2200, "multiplier": 1.4},
}

PRICE_PER_KM = 180
MIN_PRICE = 1500

ORDER_STATUS = {
    "draft": "Черновик",
    "waiting_payment": "Ожидает оплату",
    "paid": "Оплачен клиентом",
    "search_courier": "Поиск курьера",
    "accepted": "Курьер назначен",
    "pickup": "Курьер на месте",
    "on_the_way": "В пути",
    "delivered": "Доставлено",
    "completed": "Завершено",
    "cancelled": "Отменено",
}
