
from contextlib import contextmanager

from psycopg2.pool import ThreadedConnectionPool

# Menu format:
# (name, description, category, price, stock_qty, is_available)


SEED_MENU = [
    (
        "BiteBox Iced Latte",
        "A smooth and refreshing iced coffee made with espresso and fresh milk.",
        "Coffee",
        12.90,
        15,
        True
    ),
    (
        "Spanish Latte",
        "A rich espresso-based coffee blended with creamy milk and sweet condensed milk.",
        "Coffee",
        14.50,
        10,
        True
    ),
    (
        "Matcha Oat Latte",
        "A creamy matcha drink blended with oat milk for a smooth and earthy flavour.",
        "Non-Coffee",
        15.00,
        8,
        True
    ),
    (
        "Kaya Butter Croissant",
        "A flaky golden croissant filled with fragrant kaya spread and creamy butter.",
        "Pastry",
        9.50,
        5,
        True
    ),
    (
        "Signature Burnt Cheesecake",
        "A rich and creamy baked cheesecake with a beautifully caramelized top.",
        "Dessert",
        16.00,
        1,
        True
    ),
]


class Database:

    def __init__(self, database_url: str) -> None:
        self.pool = ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            dsn=database_url,
        )

    @contextmanager
    def connection(self):
        conn = self.pool.getconn()

        try:
            yield conn
        finally:
            self.pool.putconn(conn)

    def close(self) -> None:
        self.pool.closeall()

    def init_schema_and_seed(self) -> None:
        with self.connection() as conn:
            conn.autocommit = False

            try:
                with conn.cursor() as cur:

                    # 1. Create menu_items table
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS menu_items (
                            id SERIAL PRIMARY KEY,
                            name VARCHAR(120) NOT NULL UNIQUE,
                            description TEXT NOT NULL DEFAULT '',
                            category VARCHAR(60) NOT NULL,
                            price NUMERIC(10, 2) NOT NULL
                                CHECK (price >= 0),
                            stock_qty INTEGER NOT NULL
                                CHECK (stock_qty >= 0),
                            is_available BOOLEAN NOT NULL DEFAULT TRUE,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                        """
                    )

                    # 2. Update existing database safely
                    cur.execute(
                        """
                        ALTER TABLE menu_items
                        ADD COLUMN IF NOT EXISTS description TEXT;
                        """
                    )

                    cur.execute(
                        """
                        UPDATE menu_items
                        SET description = ''
                        WHERE description IS NULL;
                        """
                    )

                    cur.execute(
                        """
                        ALTER TABLE menu_items
                        ALTER COLUMN description SET DEFAULT '',
                        ALTER COLUMN description SET NOT NULL;
                        """
                    )

                    # 3. Create orders table
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS orders (
                            id SERIAL PRIMARY KEY,
                            customer_name VARCHAR(120) NOT NULL,
                            pickup_time TIMESTAMPTZ NOT NULL,
                            status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
                            total_amount NUMERIC(10, 2) NOT NULL
                                CHECK (total_amount >= 0),
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                        """
                    )

                    # 4. Create order_items table
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS order_items (
                            id SERIAL PRIMARY KEY,
                            order_id INTEGER NOT NULL
                                REFERENCES orders(id) ON DELETE CASCADE,
                            menu_item_id INTEGER NOT NULL
                                REFERENCES menu_items(id),
                            quantity INTEGER NOT NULL
                                CHECK (quantity > 0),
                            unit_price NUMERIC(10, 2) NOT NULL
                                CHECK (unit_price >= 0)
                        );
                        """
                    )

                    # 5. Insert sample menu only if table is empty
                    cur.execute(
                        "SELECT COUNT(*) FROM menu_items;"
                    )

                    count = cur.fetchone()[0]

                    if count == 0 and SEED_MENU:
                        cur.executemany(
                            """
                            INSERT INTO menu_items
                            (
                                name,
                                description,
                                category,
                                price,
                                stock_qty,
                                is_available
                            )
                            VALUES (%s, %s, %s, %s, %s, %s);
                            """,
                            SEED_MENU,
                        )

                conn.commit()

            except Exception:
                conn.rollback()
                raise
