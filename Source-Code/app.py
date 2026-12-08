"""Online Clothing Store - Flask REST API (student prototype)."""
import os
import secrets
from functools import wraps

from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

import db

STATUSES = ["Confirmed", "Packed", "Shipped", "Delivered"]


def create_app(db_path="store.db"):
    app = Flask(__name__)
    db.init_db(db_path)

    # The admin account is created from environment variables, never hardcoded.
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if admin_password:
        conn = db.connect(db_path)
        conn.execute("INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?,?,'admin')",
                     ("admin", generate_password_hash(admin_password)))
        conn.commit()
        conn.close()

    def conn():
        if "db" not in g:
            g.db = db.connect(db_path)
        return g.db

    @app.teardown_appcontext
    def close(_):
        if "db" in g:
            g.db.close()

    def error(message, code=400):
        return jsonify(error=message), code

    def body():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    def positive_int(value, allow_zero=False):
        return type(value) is int and value >= (0 if allow_zero else 1)

    def login_required(role=None):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
                user = conn().execute("SELECT * FROM users WHERE token = ?", (token,)).fetchone() if token else None
                if not user:
                    return error("Login required", 401)
                if role and user["role"] != role:
                    return error("Access denied", 403)
                g.user = user
                return view(*args, **kwargs)
            return wrapped
        return decorator

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    # ---------- Authentication ----------
    @app.post("/api/register")
    def register():
        data = body()
        username, password = str(data.get("username", "")).strip(), str(data.get("password", ""))
        if not username or len(password) < 6:
            return error("Username and a password of at least 6 characters are required")
        if username.lower() == "admin" or conn().execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
            return error("Username already taken", 409)
        conn().execute("INSERT INTO users (username, password_hash) VALUES (?,?)",
                       (username, generate_password_hash(password)))
        conn().commit()
        return jsonify(message="Registered"), 201

    @app.post("/api/login")
    def login():
        data = body()
        user = conn().execute("SELECT * FROM users WHERE username = ?",
                              (str(data.get("username", "")),)).fetchone()
        if not user or not check_password_hash(user["password_hash"], str(data.get("password", ""))):
            return error("Invalid username or password", 401)
        token = secrets.token_hex(24)
        conn().execute("UPDATE users SET token = ? WHERE id = ?", (token, user["id"]))
        conn().commit()
        return jsonify(token=token, role=user["role"])

    # ---------- Products ----------
    @app.get("/api/products")
    def products():
        sql, params = "SELECT * FROM products WHERE 1=1", []
        for field in ("category", "size", "colour"):
            if request.args.get(field):
                sql += f" AND lower({field}) = lower(?)"
                params.append(request.args[field])
        if request.args.get("search"):
            sql += " AND name LIKE ?"
            params.append(f"%{request.args['search']}%")
        max_price = request.args.get("max_price", type=int)
        if max_price is not None:
            sql += " AND price <= ?"
            params.append(max_price)
        return jsonify([dict(r) for r in conn().execute(sql, params)])

    @app.post("/api/admin/products")
    @login_required("admin")
    def add_product():
        d = body()
        if not all(str(d.get(k, "")).strip() for k in ("name", "category", "size", "colour")) \
                or not positive_int(d.get("price")) or not positive_int(d.get("stock"), True):
            return error("name, category, size, colour, price and stock are required")
        cur = conn().execute(
            "INSERT INTO products (name, category, size, colour, price, stock) VALUES (?,?,?,?,?,?)",
            (d["name"], d["category"], d["size"], d["colour"], d["price"], d["stock"]))
        conn().commit()
        return jsonify(id=cur.lastrowid), 201

    @app.put("/api/admin/products/<int:product_id>/stock")
    @login_required("admin")
    def update_stock(product_id):
        stock = body().get("stock")
        if not positive_int(stock, True):
            return error("stock must be 0 or more")
        cur = conn().execute("UPDATE products SET stock = ? WHERE id = ?", (stock, product_id))
        conn().commit()
        return jsonify(message="Stock updated") if cur.rowcount else error("Product not found", 404)

    # ---------- Cart ----------
    def cart_items():
        rows = conn().execute(
            "SELECT p.id AS product_id, p.name, p.price, p.stock, c.quantity FROM cart c "
            "JOIN products p ON p.id = c.product_id WHERE c.user_id = ?", (g.user["id"],))
        return [dict(r) for r in rows]

    @app.get("/api/cart")
    @login_required()
    def view_cart():
        items = cart_items()
        return jsonify(items=items, total=sum(i["price"] * i["quantity"] for i in items))

    @app.put("/api/cart/<int:product_id>")
    @login_required()
    def set_cart_item(product_id):
        quantity = body().get("quantity")
        if not positive_int(quantity, True):
            return error("quantity must be 0 or more")
        product = conn().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not product:
            return error("Product not found", 404)
        if quantity > product["stock"]:
            return error("Not enough stock", 409)
        if quantity == 0:
            conn().execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (g.user["id"], product_id))
        else:
            conn().execute("INSERT OR REPLACE INTO cart VALUES (?,?,?)", (g.user["id"], product_id, quantity))
        conn().commit()
        return view_cart()

    # ---------- Orders and payment ----------
    @app.post("/api/checkout")
    @login_required()
    def checkout():
        data = body()
        address = str(data.get("address", "")).strip()
        if not address:
            return error("Delivery address is required")
        # SIMULATED payment: no real gateway is contacted and no card data is collected.
        if data.get("payment") != "success":
            return error("Payment failed", 402)
        c = conn()
        c.execute("BEGIN IMMEDIATE")  # lock so two buyers cannot take the same stock
        items = cart_items()
        if not items:
            c.rollback()
            return error("Cart is empty")
        if any(i["quantity"] > i["stock"] for i in items):
            c.rollback()
            return error("Not enough stock", 409)
        total = sum(i["price"] * i["quantity"] for i in items)
        order_id = c.execute(
            "INSERT INTO orders (user_id, address, total, payment_status, status) VALUES (?,?,?,?,?)",
            (g.user["id"], address, total, "Successful (simulated)", STATUSES[0])).lastrowid
        for i in items:
            c.execute("INSERT INTO order_items VALUES (?,?,?,?)",
                      (order_id, i["product_id"], i["quantity"], i["price"]))
            c.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (i["quantity"], i["product_id"]))
        c.execute("DELETE FROM cart WHERE user_id = ?", (g.user["id"],))
        c.commit()
        return jsonify(order_id=order_id, total=total, status=STATUSES[0]), 201

    @app.get("/api/orders")
    @login_required()
    def my_orders():
        rows = conn().execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (g.user["id"],))
        return jsonify([dict(r) for r in rows])

    @app.put("/api/admin/orders/<int:order_id>/status")
    @login_required("admin")
    def update_status(order_id):
        status = body().get("status")
        if status not in STATUSES:
            return error(f"status must be one of {STATUSES}")
        cur = conn().execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        conn().commit()
        return jsonify(message="Status updated") if cur.rowcount else error("Order not found", 404)

    @app.get("/api/admin/report")
    @login_required("admin")
    def sales_report():
        row = conn().execute("SELECT COUNT(*) AS orders, COALESCE(SUM(total), 0) AS revenue FROM orders").fetchone()
        return jsonify(dict(row))

    return app


if __name__ == "__main__":
    create_app().run()
