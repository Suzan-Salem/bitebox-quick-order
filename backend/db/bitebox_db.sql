
-- ============================================
-- BiteBox Quick-Order Database
-- PostgreSQL 16
-- ============================================

BEGIN;

-- 1. MENU ITEMS TABLE
CREATE TABLE IF NOT EXISTS menu_items (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    category VARCHAR(60) NOT NULL,
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0),
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Support existing databases
ALTER TABLE menu_items
ADD COLUMN IF NOT EXISTS description TEXT;

UPDATE menu_items
SET description = ''
WHERE description IS NULL;

ALTER TABLE menu_items
ALTER COLUMN description SET DEFAULT '',
ALTER COLUMN description SET NOT NULL;

-- 2. ORDERS TABLE
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(120) NOT NULL,
    pickup_time TIMESTAMPTZ NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    total_amount NUMERIC(10, 2) NOT NULL
        CHECK (total_amount >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. ORDER ITEMS TABLE
CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL
        REFERENCES orders(id) ON DELETE CASCADE,
    menu_item_id INTEGER NOT NULL
        REFERENCES menu_items(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL
        CHECK (unit_price >= 0)
);

-- 4. INITIAL MENU DATA
-- Insert only when the menu table is empty.

INSERT INTO menu_items
    (name, category, price, stock_qty, is_available)
SELECT *
FROM (VALUES
    ('BiteBox Iced Latte', 'Coffee', 12.90, 15, TRUE),
    ('Spanish Latte', 'Coffee', 14.50, 10, TRUE),
    ('Matcha Oat Latte', 'Non-Coffee', 15.00, 8, TRUE),
    ('Kaya Butter Croissant', 'Pastry', 9.50, 5, TRUE),
    ('Signature Burnt Cheesecake', 'Dessert', 16.00, 1, TRUE)
) AS initial_menu(name, category, price, stock_qty, is_available)
WHERE NOT EXISTS (
    SELECT 1 FROM menu_items
);

-- 5. UPDATE MENU DESCRIPTIONS

UPDATE menu_items
SET description = CASE name

    WHEN 'BiteBox Iced Latte' THEN
        'Smooth espresso blended with fresh milk and served over ice for a refreshing coffee experience.'

    WHEN 'Spanish Latte' THEN
        'A rich espresso mixed with creamy milk and sweet condensed milk, creating a smooth and sweet coffee taste.'

    WHEN 'Matcha Oat Latte' THEN
        'Premium matcha blended with creamy oat milk, offering a smooth and refreshing earthy flavour.'

    WHEN 'Kaya Butter Croissant' THEN
        'A golden, flaky croissant filled with aromatic kaya coconut jam and creamy butter.'

    WHEN 'Signature Burnt Cheesecake' THEN
        'A rich and creamy cheesecake with a beautifully caramelized top and a soft, melt-in-your-mouth centre.'

    ELSE description
END
WHERE name IN (
    'BiteBox Iced Latte',
    'Spanish Latte',
    'Matcha Oat Latte',
    'Kaya Butter Croissant',
    'Signature Burnt Cheesecake'
);

COMMIT;
