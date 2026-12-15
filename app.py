from flask import Flask, render_template, request, jsonify, redirect, session, url_for, send_file
from functools import wraps
import sqlite3
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super-secret-key"  # change later


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            return "Access denied", 403
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            return "Access denied", 403
        return f(*args, **kwargs)
    return wrapper

@app.route("/admin/orders")
@admin_required
def admin_orders():
    with get_db() as db:
        rows = db.execute("""
            SELECT orders.*, users.username
            FROM orders
            JOIN users ON orders.user_id = users.id
            ORDER BY orders.created_at DESC
        """).fetchall()

    return render_template("admin.html", orders=rows)


@app.route("/admin/update-status/<int:order_id>", methods=["POST"])
@admin_required
def update_status(order_id):
    status = request.form["status"]

    with get_db() as db:
        db.execute("""
            UPDATE orders
            SET status = ?
            WHERE id = ?
        """, (status, order_id))

    return redirect("/admin/orders")

@app.route("/")
def home():
    return render_template("MainWeb.html")

DB_NAME = "orders.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


with get_db() as db:
    # USERS TABLE
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            age INTEGER,
            birthdate TEXT,
            sex TEXT,
            role TEXT DEFAULT 'user'
        )
    """)

    # ORDERS TABLE
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            order_data TEXT NOT NULL,
            total REAL NOT NULL,
            note TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    #CART TABLE BRO
    db.execute("""

        CREATE TABLE IF NOT EXISTS cart (
        user_id INTEGER,
        item_id TEXT,
        title TEXT,
        price REAL,
        img TEXT,
        qty INTEGER,
        PRIMARY KEY (user_id, item_id)
        )
    """)


@app.route("/cart")
@login_required
def cart():
    return render_template("cart.html")

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        age = request.form['age']
        birthdate = request.form['birthdate']
        sex = request.form['sex']

        with get_db() as db:
            # Check if username exists
            existing = db.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if existing:
                return render_template(
                    'register.html',
                    error="Username already exists"
                )

            # Save user
            db.execute("""
                INSERT INTO users (username, password, age, birthdate, sex)
                VALUES (?, ?, ?, ?, ?)
            """, (username, password, age, birthdate, sex))

        return redirect('/login')

    return render_template('register.html')

@app.route('/aboutpdf')
def about_pdf():
    return send_file('static/assets/about-us.pdf', mimetype='application/pdf')

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/recipe")
def recipe():
    return render_template("recipe.html")

@app.route("/costing")
def costing():
    return render_template("costing.html")

@app.route("/frames")
def frames():
    return render_template("frames.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        with get_db() as db:
            user = db.execute("""
                SELECT * FROM users
                WHERE username = ? AND password = ?
            """, (username, password)).fetchone()

            if not user:
                return render_template(
                    "text-input.html",
                    error="Invalid username or password"
                )

            #  set session auth info
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            #  LOAD CART FROM DATABASE
            rows = db.execute("""
                SELECT * FROM cart
                WHERE user_id = ?
            """, (user["id"],)).fetchall()

        #  rebuild cart dict into session
        cart = {}
        for r in rows:
            cart[r["item_id"]] = {
                "id": r["item_id"],
                "title": r["title"],
                "price": r["price"],
                "img": r["img"],
                "qty": r["qty"]
            }

        session["cart"] = cart  

        return redirect("/")

    return render_template("text-input.html")

@app.route("/cart-data")
@login_required
def cart_data():
    user_id = session["user_id"]

    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM cart WHERE user_id = ?",
            (user_id,)
        ).fetchall()

    cart = {}
    for r in rows:
        cart[r["item_id"]] = {
            "id": r["item_id"],
            "title": r["title"],
            "price": r["price"],
            "img": r["img"],
            "qty": r["qty"]
        }

    session["cart"] = cart
    return jsonify(cart)



@app.route("/add-to-cart", methods=["POST"])
@login_required
def add_to_cart():
    data = request.get_json()
    item_id = data["id"]
    title = data["title"]
    price = data["price"]
    img = data["img"]

    user_id = session["user_id"]

    with get_db() as db:
        #SAVE TO DATABASE FIRST
        db.execute("""
            INSERT INTO cart (user_id, item_id, title, price, img, qty)
            VALUES (?, ?, ?, ?, ?, 1)
            ON CONFLICT(user_id, item_id)
            DO UPDATE SET qty = qty + 1
        """, (user_id, item_id, title, price, img))

        #RELOAD CART FROM DB
        rows = db.execute("""
            SELECT * FROM cart WHERE user_id = ?
        """, (user_id,)).fetchall()

    
    cart = {}
    for r in rows:
        cart[r["item_id"]] = {
            "id": r["item_id"],
            "title": r["title"],
            "price": r["price"],
            "img": r["img"],
            "qty": r["qty"]
        }

    session["cart"] = cart
    return jsonify(cart)



@app.route("/update-cart", methods=["POST"])
@login_required
def update_cart():
    user_id = session["user_id"]
    cart = request.get_json()

    with get_db() as db:
        # clear existing cart in DB
        db.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))

        #  reinsert updated cart
        for item in cart.values():
            db.execute("""
                INSERT INTO cart (user_id, item_id, title, price, img, qty)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                item["id"],
                item["title"],
                item["price"],
                item["img"],
                item["qty"]
            ))

    session["cart"] = cart
    return jsonify({"status": "ok"})



@app.route("/clear-cart", methods=["POST"])
@login_required
def clear_cart():
    user_id = session["user_id"]

    with get_db() as db:
        db.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))

    session.pop("cart", None)
    return jsonify({"status": "cleared"})


@app.route("/cart-count")
@login_required
def cart_count():
    cart = session.get("cart", {})
    count = sum(item["qty"] for item in cart.values())
    return jsonify({"count": count})


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    session.pop("role", None)
    session.pop("cart", None)
    return redirect("/login")


@app.route("/my-orders")
@login_required
def my_orders():
    user_id = session["user_id"]

    with get_db() as db:
        rows = db.execute("""
            SELECT *
            FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

    orders = []
    for row in rows:
        orders.append({
            "id": row["id"],
            "items": json.loads(row["order_data"]),
            "total": row["total"],
            "note": row["note"],              # ✅ ADD THIS
            "status": row["status"],
            "created_at": row["created_at"]
        })

    return render_template("my-orders.html", orders=orders)  # ✅ REQUIRED



@app.route("/save-order", methods=["POST"])
@login_required
def save_order():
    data = request.get_json()

    cart_data = data.get("cart")
    total = data.get("total")
    note = data.get("note", "")
    user_id = session["user_id"]

    if not cart_data or total is None:
        return jsonify({"error": "Invalid order data"}), 400

    with get_db() as db:
        db.execute("""
            INSERT INTO orders (user_id, order_data, total, note, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            json.dumps(cart_data),
            total,
            note,
            "Pending",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

    return jsonify({"status": "success"})




@app.route("/orders")
@login_required
def orders():
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    orders = []
    for row in rows:
        orders.append({
            "id": row["id"],
            "items": json.loads(row["order_data"]),
            "total": row["total"],
            "note": row["note"],
            "created_at": row["created_at"]
        })

    return render_template("orders.html", orders=orders)

@app.route("/delete-order/<int:order_id>", methods=["POST"])
def delete_order(order_id):
    with get_db() as db:
        db.execute(
            "DELETE FROM orders WHERE id = ?",
            (order_id,)
        )

    return jsonify({"status": "deleted"})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
