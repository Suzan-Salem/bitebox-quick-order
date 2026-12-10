import logging
import sys
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Literal

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import load_settings
from app.db import Database
from app.logic import (
    InsufficientStockError,
    InvalidPickupTimeError,
    InvalidQuantityError,
    ItemSoldOutError,
    calculate_order_total,
    validate_pickup_time,
    validate_stock_and_availability,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bitebox-api")

try:
    settings = load_settings()
except ValueError as err:
    logger.critical(str(err))
    sys.exit(1)

db: Database | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db
    db = Database(settings.database_url)
    db.init_schema_and_seed()
    logger.info("BiteBox API initialized and connected to PostgreSQL.")
    yield
    if db is not None:
        db.close()


app = FastAPI(title="BiteBox Quick-Order API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AvailabilityUpdate(BaseModel):
    is_available: bool
    stock_qty: int | None = Field(default=None, ge=0)


class OrderItemRequest(BaseModel):
    menu_item_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreateRequest(BaseModel):
    customer_name: str = Field(min_length=1, max_length=120)
    pickup_time: str = Field(min_length=4, max_length=64)
    items: list[OrderItemRequest] = Field(min_length=1)


class OrderStatusUpdate(BaseModel):
    status: Literal["PENDING", "PREPARING", "READY", "COMPLETED", "CANCELLED"]


@app.get("/health")
def health_check():
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database pool is not initialized.",
        )
    try:
        with db.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1;")
            cur.fetchone()
    except Exception as exc:
        logger.error("Health check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed.",
        ) from exc

    return {"status": "ok", "database": "connected", "shop": "BiteBox"}



@app.get("/menu")
def get_menu():
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                id,
                name,
                description,
                category,
                price,
                stock_qty,
                is_available,
                updated_at
            FROM menu_items
            ORDER BY id ASC;
            """
        )

        rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "name": row[1],
            "description": row[2],
            "category": row[3],
            "price": float(row[4]),
            "stock_qty": row[5],
            "is_available": row[6],
            "updated_at": row[7].isoformat(),
        }
        for row in rows
    ]

@app.patch("/menu/{item_id}/availability")
def update_availability(item_id: int, payload: AvailabilityUpdate):
    with db.connection() as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                if payload.stock_qty is not None:
                    cur.execute(
                        """
                        UPDATE menu_items
                        SET is_available = %s, stock_qty = %s, updated_at = NOW()
                        WHERE id = %s
                        RETURNING id, name, category, price, stock_qty, is_available;
                        """,
                        (payload.is_available, payload.stock_qty, item_id),
                    )
                else:
                    cur.execute(
                        """
                        UPDATE menu_items
                        SET is_available = %s, updated_at = NOW()
                        WHERE id = %s
                        RETURNING id, name, category, price, stock_qty, is_available;
                        """,
                        (payload.is_available, item_id),
                    )
                row = cur.fetchone()
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    if row is None:
        raise HTTPException(status_code=404, detail="Menu item not found.")

    return {
        "id": row[0],
        "name": row[1],
        "category": row[2],
        "price": float(row[3]),
        "stock_qty": row[4],
        "is_available": row[5],
    }


@app.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreateRequest):
    try:
        pickup_dt = validate_pickup_time(payload.pickup_time)
    except InvalidPickupTimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    sorted_items = sorted(payload.items, key=lambda item: item.menu_item_id)

    with db.connection() as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                line_items_for_total: list[tuple[Decimal, int]] = []
                locked_items: list[tuple[int, str, Decimal, int]] = []

                for req_item in sorted_items:
                    cur.execute(
                        """
                        SELECT id, name, price, stock_qty, is_available
                        FROM menu_items
                        WHERE id = %s
                        FOR UPDATE;
                        """,
                        (req_item.menu_item_id,),
                    )
                    row = cur.fetchone()
                    if row is None:
                        raise HTTPException(
                            status_code=404,
                            detail=f"Menu item {req_item.menu_item_id} not found.",
                        )

                    item_id, name, price, stock_qty, is_available = row
                    validate_stock_and_availability(
                        item_name=name,
                        is_available=is_available,
                        stock_qty=stock_qty,
                        requested_qty=req_item.quantity,
                    )
                    line_items_for_total.append((price, req_item.quantity))
                    locked_items.append((item_id, name, price, req_item.quantity))

                total_amount = calculate_order_total(line_items_for_total)

                cur.execute(
                    """
                    INSERT INTO orders (customer_name, pickup_time, status, total_amount)
                    VALUES (%s, %s, 'PENDING', %s)
                    RETURNING id, status, created_at;
                    """,
                    (payload.customer_name.strip(), pickup_dt, total_amount),
                )
                order_id, order_status, created_at = cur.fetchone()

                for item_id, _name, price, qty in locked_items:
                    cur.execute(
                        """
                        INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s);
                        """,
                        (order_id, item_id, qty, price),
                    )
                    cur.execute(
                        """
                        UPDATE menu_items
                        SET stock_qty = stock_qty - %s,
                            is_available = CASE WHEN (stock_qty - %s) <= 0 THEN FALSE ELSE is_available END,
                            updated_at = NOW()
                        WHERE id = %s;
                        """,
                        (qty, qty, item_id),
                    )

            conn.commit()
        except (ItemSoldOutError, InsufficientStockError) as exc:
            conn.rollback()
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except InvalidQuantityError as exc:
            conn.rollback()
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except HTTPException:
            conn.rollback()
            raise
        except Exception as exc:
            conn.rollback()
            logger.error("Order creation failed: %s", exc)
            raise HTTPException(status_code=500, detail="Internal server error.") from exc

    return {
        "order_id": order_id,
        "customer_name": payload.customer_name.strip(),
        "pickup_time": pickup_dt.isoformat(),
        "status": order_status,
        "total_amount": float(total_amount),
        "created_at": created_at.isoformat(),
    }


@app.get("/orders")
def list_orders():
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT id, customer_name, pickup_time, status, total_amount, created_at
                FROM orders
                ORDER BY id DESC
                LIMIT 50;
                """
        )
        rows = cur.fetchall()

    return [
        {
            "order_id": row[0],
            "customer_name": row[1],
            "pickup_time": row[2].isoformat(),
            "status": row[3],
            "total_amount": float(row[4]),
            "created_at": row[5].isoformat(),
        }
        for row in rows
    ]


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    with db.connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT id, customer_name, pickup_time, status, total_amount, created_at
                FROM orders
                WHERE id = %s;
                """,
            (order_id,),
        )
        order = cur.fetchone()
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found.")

        cur.execute(
            """
                SELECT oi.menu_item_id, mi.name, oi.quantity, oi.unit_price
                FROM order_items oi
                JOIN menu_items mi ON mi.id = oi.menu_item_id
                WHERE oi.order_id = %s;
                """,
            (order_id,),
        )
        items = cur.fetchall()

    return {
        "order_id": order[0],
        "customer_name": order[1],
        "pickup_time": order[2].isoformat(),
        "status": order[3],
        "total_amount": float(order[4]),
        "created_at": order[5].isoformat(),
        "items": [
            {
                "menu_item_id": item[0],
                "name": item[1],
                "quantity": item[2],
                "unit_price": float(item[3]),
            }
            for item in items
        ],
    }


@app.patch("/orders/{order_id}/status")
def update_order_status(order_id: int, payload: OrderStatusUpdate):
    with db.connection() as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE orders
                    SET status = %s
                    WHERE id = %s
                    RETURNING id, status;
                    """,
                    (payload.status, order_id),
                )
                row = cur.fetchone()
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    if row is None:
        raise HTTPException(status_code=404, detail="Order not found.")

    return {"order_id": row[0], "status": row[1]}
