
import random
import sqlite3
from pathlib import Path
from datetime import date, timedelta

# Reproducible dataset
random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed"
DB_PATH = DATA_DIR / "novamart.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)


def create_database():
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("PRAGMA foreign_keys = ON")

    # Remove existing tables so the script can be rerun safely
    cursor.executescript("""
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            city TEXT NOT NULL,
            country TEXT NOT NULL,
            signup_date TEXT NOT NULL
        );

        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            unit_price REAL NOT NULL CHECK(unit_price > 0)
        );

        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (customer_id)
                REFERENCES customers(customer_id)
        );

        CREATE TABLE order_items (
            item_id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price > 0),
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        );
    """)

    # Generate customers
    cities = [
        ("Berlin", "Germany"),
        ("Munich", "Germany"),
        ("Hamburg", "Germany"),
        ("Leipzig", "Germany"),
        ("Frankfurt", "Germany"),
        ("Paris", "France"),
        ("Amsterdam", "Netherlands"),
        ("Madrid", "Spain"),
        ("Vienna", "Austria"),
        ("Milan", "Italy"),
    ]

    customers = []

    for customer_id in range(1, 201):
        city, country = random.choice(cities)
        signup = date(2023, 1, 1) + timedelta(
            days=random.randint(0, 900)
        )

        customers.append((
            customer_id,
            f"Customer {customer_id}",
            city,
            country,
            signup.isoformat()
        ))

    cursor.executemany("""
        INSERT INTO customers
        VALUES (?, ?, ?, ?, ?)
    """, customers)

    # Generate products
    product_catalogue = [
        ("Laptop", "Electronics", 899.99),
        ("Smartphone", "Electronics", 649.99),
        ("Headphones", "Electronics", 89.99),
        ("Monitor", "Electronics", 229.99),
        ("Keyboard", "Electronics", 49.99),
        ("Mouse", "Electronics", 29.99),
        ("Office Chair", "Furniture", 179.99),
        ("Desk", "Furniture", 249.99),
        ("Bookshelf", "Furniture", 119.99),
        ("Notebook", "Stationery", 4.99),
        ("Pen Set", "Stationery", 9.99),
        ("Backpack", "Accessories", 59.99),
        ("Water Bottle", "Accessories", 19.99),
        ("Running Shoes", "Sports", 99.99),
        ("Yoga Mat", "Sports", 24.99),
    ]

    products = []

    for product_id in range(1, 31):
        name, category, price = random.choice(product_catalogue)
        price = round(price * random.uniform(0.85, 1.20), 2)

        products.append((
            product_id,
            f"{name} Model {product_id}",
            category,
            price
        ))

    cursor.executemany("""
        INSERT INTO products
        VALUES (?, ?, ?, ?)
    """, products)

    # Generate orders
    statuses = ["completed", "completed", "completed",
                "pending", "cancelled"]

    orders = []

    for order_id in range(1, 501):
        customer_id = random.randint(1, 200)
        order_date = date(2024, 1, 1) + timedelta(
            days=random.randint(0, 730)
        )

        orders.append((
            order_id,
            customer_id,
            order_date.isoformat(),
            random.choice(statuses)
        ))

    cursor.executemany("""
        INSERT INTO orders
        VALUES (?, ?, ?, ?)
    """, orders)

    # Generate order items
    order_items = []
    item_id = 1

    product_prices = {
        product[0]: product[3] for product in products
    }

    for order_id in range(1, 501):
        selected_products = random.sample(
            range(1, 31),
            random.randint(1, 4)
        )

        for product_id in selected_products:
            quantity = random.randint(1, 5)
            unit_price = product_prices[product_id]

            order_items.append((
                item_id,
                order_id,
                product_id,
                quantity,
                unit_price
            ))

            item_id += 1

    cursor.executemany("""
        INSERT INTO order_items
        VALUES (?, ?, ?, ?, ?)
    """, order_items)

    connection.commit()

    # Print database summary
    print("\nNovaMart database created successfully!")
    print(f"Database location: {DB_PATH}")

    for table in [
        "customers",
        "products",
        "orders",
        "order_items"
    ]:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"{table}: {count} records")

    connection.close()


if __name__ == "__main__":
    create_database()
