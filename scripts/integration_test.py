#!/usr/bin/env python3
"""End-to-end integration test against live BiteBox API + PostgreSQL containers."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import sys
import urllib.error
import urllib.request

BASE_URL = "http://localhost:8000"


def request(method: str, path: str, body: dict | None = None) -> tuple[int, dict | list]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def main() -> int:
    # 1. Health check
    status, health = request("GET", "/health")
    assert status == 200 and health["status"] == "ok", f"Health failed: {status} {health}"
    print("[PASS] /health returned 200 OK:", health)

    # 2. Menu retrieval
    status, menu = request("GET", "/menu")
    assert status == 200 and len(menu) >= 5, f"Menu failed: {status} {menu}"
    print(f"[PASS] /menu returned {len(menu)} BiteBox items")

    # 3. Normal order flow
    pickup = (datetime.now(timezone.utc) + timedelta(minutes=25)).isoformat()
    latte = next(item for item in menu if item["name"] == "BiteBox Iced Latte")
    status, order = request(
        "POST",
        "/orders",
        {
            "customer_name": "Aisyah",
            "pickup_time": pickup,
            "items": [{"menu_item_id": latte["id"], "quantity": 2}],
        },
    )
    assert status == 201, f"Order creation failed: {status} {order}"
    print("[PASS] Created order:", order)

    # 4. Sold-out race condition test on Signature Burnt Cheesecake (stock = 1)
    cheesecake = next(item for item in menu if item["name"] == "Signature Burnt Cheesecake")

    def place_last_item_order(customer: str):
        return request(
            "POST",
            "/orders",
            {
                "customer_name": customer,
                "pickup_time": pickup,
                "items": [{"menu_item_id": cheesecake["id"], "quantity": 1}],
            },
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(place_last_item_order, "Daniel")
        f2 = pool.submit(place_last_item_order, "Mei Ling")
        res1 = f1.result()
        res2 = f2.result()

    statuses = sorted([res1[0], res2[0]])
    assert statuses == [201, 409], f"Expected [201, 409] for race condition, got {statuses}: {res1}, {res2}"
    print("[PASS] Sold-out race condition handled cleanly:", res1, res2)

    return 0


if __name__ == "__main__":
    sys.exit(main())
