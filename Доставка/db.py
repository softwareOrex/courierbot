import aiosqlite
from datetime import datetime
from config import DB_NAME


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                username TEXT,
                phone TEXT,
                role TEXT DEFAULT 'client',
                created_at TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                courier_id INTEGER,
                pickup_address TEXT,
                delivery_address TEXT,
                pickup_lat REAL,
                pickup_lon REAL,
                delivery_lat REAL,
                delivery_lon REAL,
                distance_km REAL DEFAULT 0,
                item_description TEXT,
                phone_number TEXT,
                comment TEXT,
                tariff_key TEXT,
                price INTEGER DEFAULT 0,
                photo_path TEXT,
                payment_method TEXT DEFAULT 'kaspi_manual',
                payment_status TEXT DEFAULT 'waiting_payment',
                status TEXT DEFAULT 'draft',
                client_confirmed INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                courier_id INTEGER NOT NULL,
                client_id INTEGER NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT,
                created_at TEXT
            )
            """
        )
        await db.commit()


async def add_user(user_id: int, full_name: str, username: str | None):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, full_name, username, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name=excluded.full_name,
                username=excluded.username
            """,
            (user_id, full_name, username or "", datetime.now().isoformat())
        )
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT user_id, full_name, username, phone, role FROM users WHERE user_id = ?",
            (user_id,),
        )
        return await cur.fetchone()


async def save_user_phone(user_id: int, phone: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET phone = ? WHERE user_id = ?", (phone, user_id))
        await db.commit()


async def set_user_role(user_id: int, role: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE users SET role = ? WHERE user_id = ?", (role, user_id))
        await db.commit()


async def get_couriers():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT user_id FROM users WHERE role = 'courier'")
        return [r[0] for r in await cur.fetchall()]


async def create_order(payload: dict) -> int:
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            """
            INSERT INTO orders (
                client_id, pickup_address, delivery_address,
                pickup_lat, pickup_lon, delivery_lat, delivery_lon,
                distance_km, item_description, phone_number, comment,
                tariff_key, price, photo_path, payment_method,
                payment_status, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["client_id"],
                payload["pickup_address"],
                payload["delivery_address"],
                payload["pickup_lat"],
                payload["pickup_lon"],
                payload["delivery_lat"],
                payload["delivery_lon"],
                payload["distance_km"],
                payload["item_description"],
                payload["phone_number"],
                payload["comment"],
                payload["tariff_key"],
                payload["price"],
                payload.get("photo_path", ""),
                payload.get("payment_method", "kaspi_manual"),
                payload.get("payment_status", "waiting_payment"),
                payload.get("status", "waiting_payment"),
                now,
                now,
            )
        )
        await db.commit()
        return cur.lastrowid


async def get_order(order_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        return await cur.fetchone()


async def get_client_orders(client_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT id, item_description, price, status, created_at FROM orders WHERE client_id = ? ORDER BY id DESC LIMIT 15",
            (client_id,),
        )
        return await cur.fetchall()


async def get_free_orders():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT id, item_description, price, distance_km, pickup_address, delivery_address FROM orders WHERE status = 'search_courier' ORDER BY id DESC"
        )
        return await cur.fetchall()


async def get_courier_orders(courier_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT id, item_description, price, status, distance_km FROM orders WHERE courier_id = ? ORDER BY id DESC LIMIT 20",
            (courier_id,),
        )
        return await cur.fetchall()


async def update_order_status(order_id: int, status: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (status, datetime.now().isoformat(), order_id),
        )
        await db.commit()


async def mark_paid(order_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE orders SET payment_status = 'paid', status = 'paid', updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), order_id),
        )
        await db.commit()


async def confirm_payment_and_publish(order_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE orders SET payment_status = 'confirmed', status = 'search_courier', updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), order_id),
        )
        await db.commit()


async def assign_courier(order_id: int, courier_id: int) -> bool:
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "UPDATE orders SET courier_id = ?, status = 'accepted', updated_at = ? WHERE id = ? AND status = 'search_courier'",
            (courier_id, datetime.now().isoformat(), order_id),
        )
        await db.commit()
        return cur.rowcount > 0


async def complete_order(order_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE orders SET client_confirmed = 1, status = 'completed', updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), order_id),
        )
        await db.commit()


async def cancel_order(order_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE orders SET status = 'cancelled', updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), order_id),
        )
        await db.commit()


async def add_review(order_id: int, courier_id: int, client_id: int, rating: int, comment: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO reviews (order_id, courier_id, client_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (order_id, courier_id, client_id, rating, comment, datetime.now().isoformat()),
        )
        await db.commit()


async def get_courier_rating(courier_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT AVG(rating), COUNT(*) FROM reviews WHERE courier_id = ?",
            (courier_id,),
        )
        return await cur.fetchone()


async def get_order_stats():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT COUNT(*) FROM orders")
        total_orders = (await cur.fetchone())[0]

        cur = await db.execute("SELECT COALESCE(SUM(price), 0) FROM orders WHERE status = 'completed'")
        completed_revenue = (await cur.fetchone())[0]

        cur = await db.execute("SELECT COUNT(*) FROM users")
        total_users = (await cur.fetchone())[0]

        cur = await db.execute("SELECT COUNT(*) FROM users WHERE role = 'courier'")
        total_couriers = (await cur.fetchone())[0]

        return {
            "total_orders": total_orders,
            "completed_revenue": completed_revenue,
            "total_users": total_users,
            "total_couriers": total_couriers,
        }
