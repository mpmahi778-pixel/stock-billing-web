import os
import sqlite3
import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-in-prod")

DATABASE_NAME = "stock.db"
ADMIN_PASSWORD = os.getenv("STOCK_ADMIN_PASSWORD", "admin123")
LOW_STOCK_LIMIT = 25


# ----------------- Database Helpers -----------------
def get_db():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            code INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            price REAL,
            qty INTEGER,
            dealer_name TEXT,
            dealer_contact TEXT,
            brand_name TEXT,
            rack_number INTEGER,
            avg_consumption INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_date TEXT,
            code INTEGER,
            name TEXT,
            qty INTEGER,
            price REAL,
            total REAL
        )
    """)
    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ----------------- Auth Routes -----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        password = request.form.get("password", "").strip()
        if password == ADMIN_PASSWORD:
            session["logged_in"] = True
            flash("Welcome back! Access granted.", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid admin password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


# ----------------- Main Dashboard -----------------
@app.route("/")
@login_required
def dashboard():
    conn = get_db()
    cur = conn.cursor()

    search_q = request.args.get("q", "").strip()
    if search_q:
        cur.execute("""
            SELECT * FROM items
            WHERE LOWER(name) LIKE ? OR CAST(code AS TEXT) LIKE ? OR LOWER(brand_name) LIKE ?
            ORDER BY code ASC
        """, (f"%{search_q.lower()}%", f"%{search_q}%", f"%{search_q.lower()}%"))
    else:
        cur.execute("SELECT * FROM items ORDER BY code ASC")
    raw_items = cur.fetchall()

    items = []
    low_stock_items = []
    for row in raw_items:
        item = dict(row)
        avg = item.get("avg_consumption") or 0
        item["days_left"] = round(item["qty"] / avg, 1) if avg > 0 else None
        item["is_low"] = item["qty"] <= LOW_STOCK_LIMIT
        items.append(item)
        if item["is_low"]:
            low_stock_items.append(item)

    today = datetime.date.today().isoformat()
    cur.execute("SELECT COALESCE(SUM(total), 0) FROM bills WHERE bill_date = ?", (today,))
    today_sales = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM items")
    total_products = cur.fetchone()[0]

    conn.close()
    return render_template(
        "dashboard.html",
        items=items,
        low_stock_items=low_stock_items,
        low_stock_limit=LOW_STOCK_LIMIT,
        today_sales=today_sales,
        total_products=total_products,
        today=today,
        search_q=search_q,
    )


# ----------------- Inventory CRUD -----------------
@app.route("/add", methods=["POST"])
@login_required
def add_item():
    try:
        code = int(request.form["code"])
        name = request.form["name"].strip()
        price = float(request.form["price"])
        qty = int(request.form["qty"])
        dealer_name = request.form["dealer_name"].strip()
        dealer_contact = request.form["dealer_contact"].strip()
        brand_name = request.form["brand_name"].strip()
        rack_number = int(request.form["rack_number"])
        avg_consumption = int(request.form.get("avg_consumption", 0))
    except (ValueError, KeyError):
        flash("Please fill in all fields with valid numbers.", "danger")
        return redirect(url_for("dashboard"))

    if not name or price <= 0 or qty < 0 or rack_number < 1 or avg_consumption < 0:
        flash("Invalid values: check price, quantity, or rack number.", "danger")
        return redirect(url_for("dashboard"))

    if not (dealer_contact.isdigit() and len(dealer_contact) == 10):
        flash("Dealer contact must be exactly 10 digits.", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM items WHERE code = ? OR LOWER(name) = LOWER(?)", (code, name))
    if cur.fetchone():
        conn.close()
        flash("Item code or name already exists.", "warning")
        return redirect(url_for("dashboard"))

    cur.execute("""
        INSERT INTO items (
            code, name, price, qty, dealer_name, dealer_contact,
            brand_name, rack_number, avg_consumption
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (code, name, price, qty, dealer_name, dealer_contact, brand_name, rack_number, avg_consumption))
    conn.commit()
    conn.close()

    flash(f"Added '{name}' to inventory.", "success")
    return redirect(url_for("dashboard"))


@app.route("/update/<code>", methods=["POST"])
@login_required
def update_item(code):
    try:
        price = float(request.form["price"])
        qty = int(request.form["qty"])
        dealer_name = request.form["dealer_name"].strip()
        dealer_contact = request.form["dealer_contact"].strip()
        brand_name = request.form["brand_name"].strip()
        rack_number = int(request.form["rack_number"])
        avg_consumption = int(request.form["avg_consumption"])
    except (ValueError, KeyError):
        flash("Invalid update inputs.", "danger")
        return redirect(url_for("dashboard"))

    if not (dealer_contact.isdigit() and len(dealer_contact) == 10):
        flash("Dealer contact must be 10 digits.", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        UPDATE items
        SET price = ?, qty = ?, dealer_name = ?, dealer_contact = ?,
            brand_name = ?, rack_number = ?, avg_consumption = ?
        WHERE code = ?
    """, (price, qty, dealer_name, dealer_contact, brand_name, rack_number, avg_consumption, code))
    conn.commit()
    conn.close()

    flash(f"Updated item #{code}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/delete/<code>", methods=["POST"])
@login_required
def delete_item(code):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM items WHERE code = ?", (code,))
    conn.commit()
    conn.close()
    flash(f"Deleted item #{code}.", "info")
    return redirect(url_for("dashboard"))


# ----------------- Point-of-Sale Billing -----------------
@app.route("/bill", methods=["POST"])
@login_required
def generate_bill():
    try:
        code = int(request.form["code"])
        qty_sold = int(request.form["qty"])
    except (ValueError, KeyError):
        flash("Enter valid item code and quantity.", "danger")
        return redirect(url_for("dashboard"))

    if qty_sold <= 0:
        flash("Quantity sold must be at least 1.", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT code, name, price, qty FROM items WHERE code = ?", (code,))
    item = cur.fetchone()

    if not item:
        conn.close()
        flash("Item not found.", "danger")
        return redirect(url_for("dashboard"))

    if qty_sold > item["qty"]:
        conn.close()
        flash(f"Insufficient stock for '{item['name']}' (Available: {item['qty']}).", "danger")
        return redirect(url_for("dashboard"))

    total = round(qty_sold * item["price"], 2)
    bill_date = datetime.date.today().isoformat()

    cur.execute("UPDATE items SET qty = qty - ? WHERE code = ?", (qty_sold, code))
    cur.execute("""
        INSERT INTO bills (bill_date, code, name, qty, price, total)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (bill_date, code, item["name"], qty_sold, item["price"], total))
    conn.commit()
    conn.close()

    flash(f"Bill generated for {qty_sold}x {item['name']} — Total: Rs. {total:.2f}", "success")
    return redirect(url_for("dashboard"))


@app.route("/bills")
@login_required
def bill_history():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM bills ORDER BY id DESC")
    bills = cur.fetchall()
    cur.execute("SELECT COALESCE(SUM(total), 0) FROM bills")
    all_time_revenue = cur.fetchone()[0]
    conn.close()
    return render_template("bills.html", bills=bills, all_time_revenue=all_time_revenue)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
