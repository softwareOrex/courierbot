from config import TARIFFS, PRICE_PER_KM, MIN_PRICE


def calc_delivery_price(distance_km: float, tariff_key: str) -> int:
    tariff = TARIFFS.get(tariff_key, TARIFFS["standard"])
    raw_price = tariff["base_price"] + distance_km * PRICE_PER_KM * tariff["multiplier"]
    return max(int(raw_price), MIN_PRICE)
