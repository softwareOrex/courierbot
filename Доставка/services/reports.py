import aiosqlite
from config import DB_NAME


async def daily_report():
    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            """
            SELECT substr(created_at, 1, 10) as day,
                   COUNT(*) as orders,
                   COALESCE(SUM(price), 0) as revenue
            FROM orders
            WHERE status IN ('completed', 'delivered', 'accepted', 'pickup', 'on_the_way', 'search_courier', 'paid')
            GROUP BY substr(created_at, 1, 10)
            ORDER BY day DESC
            LIMIT 14
            """
        )
        return await cur.fetchall()
