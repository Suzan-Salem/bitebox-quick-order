from datetime import datetime, timedelta, timezone
from decimal import Decimal
import unittest

from app.config import load_settings
from app.logic import (
    InsufficientStockError,
    InvalidPickupTimeError,
    InvalidQuantityError,
    ItemSoldOutError,
    calculate_order_total,
    validate_pickup_time,
    validate_stock_and_availability,
)


class TestBiteBoxBusinessLogic(unittest.TestCase):
    def test_calculate_order_total_success(self):
        total = calculate_order_total(
            [
                (Decimal("12.90"), 2),
                (Decimal("9.50"), 1),
            ]
        )
        self.assertEqual(total, Decimal("35.30"))

    def test_calculate_order_total_rejects_empty_or_zero_qty(self):
        with self.assertRaises(InvalidQuantityError):
            calculate_order_total([])
        with self.assertRaises(InvalidQuantityError):
            calculate_order_total([(Decimal("12.90"), 0)])

    def test_sold_out_item_rejected(self):
        with self.assertRaises(ItemSoldOutError):
            validate_stock_and_availability(
                item_name="Signature Burnt Cheesecake",
                is_available=False,
                stock_qty=5,
                requested_qty=1,
            )

    def test_zero_stock_rejected(self):
        with self.assertRaises(ItemSoldOutError):
            validate_stock_and_availability(
                item_name="Signature Burnt Cheesecake",
                is_available=True,
                stock_qty=0,
                requested_qty=1,
            )

    def test_insufficient_stock_rejected(self):
        with self.assertRaises(InsufficientStockError):
            validate_stock_and_availability(
                item_name="Kaya Butter Croissant",
                is_available=True,
                stock_qty=2,
                requested_qty=3,
            )

    def test_pickup_time_future_accepted_and_past_rejected(self):
        now = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
        future = (now + timedelta(minutes=30)).isoformat()
        parsed = validate_pickup_time(future, now=now)
        self.assertGreater(parsed, now)

        past = (now - timedelta(minutes=10)).isoformat()
        with self.assertRaises(InvalidPickupTimeError):
            validate_pickup_time(past, now=now)

        with self.assertRaises(InvalidPickupTimeError):
            validate_pickup_time("not-a-time", now=now)

    def test_env_validation_rejects_missing_or_bad_database_url(self):
        with self.assertRaises(ValueError):
            load_settings({})
        with self.assertRaises(ValueError):
            load_settings({"DATABASE_URL": "mysql://bad:5432/db"})
        with self.assertRaises(ValueError):
            load_settings(
                {
                    "DATABASE_URL": "postgresql://user:pass@db:5432/bitebox",
                    "APP_PORT": "notaport",
                }
            )

        valid = load_settings(
            {
                "DATABASE_URL": "postgresql://user:pass@db:5432/bitebox",
                "APP_PORT": "8000",
                "APP_ENV": "test",
            }
        )
        self.assertEqual(valid.app_port, 8000)


if __name__ == "__main__":
    unittest.main()
