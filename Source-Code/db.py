"""SQLite database setup for the prototype."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer', token TEXT);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    size TEXT NOT NULL, colour TEXT NOT NULL, price INTEGER NOT NULL, stock INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cart (
    user_id INTEGER, product_id INTEGER, quantity INTEGER NOT NULL,
    PRIMARY KEY (user_id, product_id));
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, user_id INTEGER, address TEXT NOT NULL,
    total INTEGER NOT NULL, payment_status TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS order_items (
    order_id INTEGER, product_id INTEGER, quantity INTEGER, price INTEGER);
"""

SAMPLE_PRODUCTS = [
    ("Cotton Shirt", "Men", "M", "Blue", 600, 20),
    ("Denim Jeans", "Men", "L", "Black", 1200, 15),
    ("Printed Kurti", "Women", "M", "Red", 800, 25),
    ("Summer Dress", "Women", "S", "Yellow", 950, 10),
    ("Kids T-Shirt", "Kids", "S", "Green", 350, 30),
]


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path):
    conn = connect(path)
    conn.executescript(SCHEMA)
    if not conn.execute("SELECT 1 FROM products").fetchone():
        conn.executemany(
            "INSERT INTO products (name, category, size, colour, price, stock) VALUES (?,?,?,?,?,?)",
            SAMPLE_PRODUCTS)
    conn.commit()
    conn.close()
