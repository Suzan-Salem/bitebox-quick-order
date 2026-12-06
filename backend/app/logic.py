from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP


class DomainError(Exception):
    """Base error for BiteBox F&B business rules."""


class InvalidQuantityError(DomainError):
    """Raised when an order item quantity is <= 0."""


class InvalidPickupTimeError(DomainError):
    """Raised when pickup time is malformed or in the past."""


class ItemSoldOutError(DomainError):
    """Raised when a menu item is marked unavailable or has 0 stock."""


class InsufficientStockError(DomainError):
    """Raised when requested quantity exceeds remaining stock."""


def calculate_order_total(line_items: list[tuple[Decimal, int]]) -> Decimal:
    if not line_items:
        raise InvalidQuantityError("Order must contain at least one item.")

    total = Decimal("0.00")
    for unit_price, quantity in line_items:
        if quantity <= 0:
            raise InvalidQuantityError(
                f"Item quantity must be at least 1, got {quantity}."
            )
        if unit_price < Decimal("0.00"):
            raise ValueError("Unit price cannot be negative.")
        total += Decimal(str(unit_price)) * quantity

    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_stock_and_availability(
    item_name: str,
    is_available: bool,
    stock_qty: int,
    requested_qty: int,
) -> None:
    if requested_qty <= 0:
        raise InvalidQuantityError(
            f"Requested quantity for '{item_name}' must be at least 1."
        )
    if not is_available or stock_qty <= 0:
        raise ItemSoldOutError(f"'{item_name}' is currently sold out.")
    if requested_qty > stock_qty:
        raise InsufficientStockError(
            f"Only {stock_qty} left for '{item_name}', cannot order {requested_qty}."
        )


def validate_pickup_time(
    pickup_time_str: str,
    now: datetime | None = None,
) -> datetime:
    cleaned = pickup_time_str.strip()
    if not cleaned:
        raise InvalidPickupTimeError("Pickup time is required.")

    reference_now = now or datetime.now(timezone.utc)
    if reference_now.tzinfo is None:
        reference_now = reference_now.replace(tzinfo=timezone.utc)

    # Support either full ISO-8601 (e.g. 2026-12-06T10:30:00Z) or HH:MM today
    if len(cleaned) == 5 and ":" in cleaned:
        try:
            parsed_time = datetime.strptime(cleaned, "%H:%M").time()
        except ValueError as exc:
            raise InvalidPickupTimeError(
                "Pickup time must be HH:MM (24-hour) or ISO-8601 format."
            ) from exc
        candidate = reference_now.replace(
            hour=parsed_time.hour,
            minute=parsed_time.minute,
            second=0,
            microsecond=0,
        )
    else:
        normalized = cleaned.replace("Z", "+00:00")
        try:
            candidate = datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise InvalidPickupTimeError(
                "Pickup time must be HH:MM (24-hour) or ISO-8601 format."
            ) from exc
        if candidate.tzinfo is None:
            candidate = candidate.replace(tzinfo=reference_now.tzinfo)

    if candidate <= reference_now:
        raise InvalidPickupTimeError(
            "Pickup time must be in the future."
        )

    return candidate
