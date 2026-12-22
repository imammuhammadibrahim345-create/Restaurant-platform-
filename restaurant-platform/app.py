diff --git a/root/restaurant-platform/app.py b/root/restaurant-platform/app.py
index 0000000..0000000 100644
--- a/root/restaurant-platform/app.py
+++ b/root/restaurant-platform/app.py
@@ -1,420 +1,420 @@
 import os
 import sqlite3
 from html import escape
 from pathlib import Path
 
 from flask import Flask, abort, flash, g, redirect, request, session, url_for
 
 
 BASE_DIR = Path(__file__).resolve().parent
 DATABASE = BASE_DIR / "restaurant.db"
 
 STATUSES = ("new", "accepted", "preparing", "ready", "picked_up", "delivered", "cancelled")
 RESTAURANT_TRANSITIONS = {
     "new": {"accepted", "cancelled"},
     "accepted": {"preparing", "cancelled"},
     "preparing": {"ready", "cancelled"},
 }
 RIDER_TRANSITIONS = {"ready": "picked_up", "picked_up": "delivered"}
 
 
 def create_app(test_config=None):
     app = Flask(__name__)
     app.config.from_mapping(
         SECRET_KEY=os.environ.get("SECRET_KEY") or os.urandom(32),
         DATABASE=str(DATABASE),
     )
     if test_config:
         app.config.update(test_config)
 
     @app.template_filter("naira")
     def naira(amount):
         return f"₦{amount:,.2f}"
 
     def page(title, content):
         from flask import get_flashed_messages
 
         messages = "".join(
             f"<li>{escape(message)}</li>" for message in get_flashed_messages()
         )
         if messages:
             messages = f'<ul aria-live="polite">{messages}</ul>'
         else:
             messages = ""
         flash_messages = messages
         return f"""<!doctype html>
 <html lang="en">
 <head>
 <meta charset="utf-8">
 <meta name="viewport" content="width=device-width, initial-scale=1">
 <title>{escape(title)} · ChopNow</title>
 </head>
 <body>
 <header>
 <h1><a href="{url_for('index')}">ChopNow</a></h1>
 <nav>
 <a href="{url_for('index')}">Menu</a> |
 <a href="{url_for('cart')}">Cart</a> |
 <a href="{url_for('orders')}">My orders</a> |
 <a href="{url_for('restaurant')}">Restaurant</a> |
 <a href="{url_for('rider')}">Rider</a> |
 <a href="{url_for('admin')}">Admin</a>
 </nav>
 </header>
 <main>{flash_messages}{content}</main>
 <footer><p>Demo marketplace · Payment and delivery integrations are not live.</p></footer>
 </body>
 </html>"""
 
     def get_db():
         if "db" not in g:
             g.db = sqlite3.connect(app.config["DATABASE"])
             g.db.row_factory = sqlite3.Row
             g.db.execute("PRAGMA foreign_keys = ON")
         return g.db
 
     @app.teardown_appcontext
     def close_db(_error=None):
         db = g.pop("db", None)
         if db is not None:
             db.close()
 
     def init_db():
         db = get_db()
         db.executescript(
             """
             CREATE TABLE IF NOT EXISTS menu_items (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT NOT NULL,
                 category TEXT NOT NULL,
                 description TEXT NOT NULL DEFAULT '',
                 price INTEGER NOT NULL CHECK (price > 0),
                 available INTEGER NOT NULL DEFAULT 1
             );
             CREATE TABLE IF NOT EXISTS orders (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 customer_name TEXT NOT NULL,
                 address TEXT NOT NULL,
                 delivery_time TEXT NOT NULL,
                 payment_method TEXT NOT NULL,
                 status TEXT NOT NULL DEFAULT 'new',
                 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
             );
             CREATE TABLE IF NOT EXISTS order_items (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                 menu_item_id INTEGER REFERENCES menu_items(id) ON DELETE SET NULL,
                 item_name TEXT NOT NULL,
                 unit_price INTEGER NOT NULL,
                 quantity INTEGER NOT NULL CHECK (quantity > 0)
             );
             """
         )
         if db.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0] == 0:
             db.executemany(
                 """
                 INSERT INTO menu_items (name, category, description, price)
                 VALUES (?, ?, ?, ?)
                 """,
                 [
                     ("Jollof rice and chicken", "Rice dishes", "Smoky party jollof served with grilled chicken.", 4500),
                     ("Fried rice", "Rice dishes", "Vegetable fried rice with a side of plantain.", 3800),
                     ("Egusi and pounded yam", "Local Nigerian food", "Melon seed soup with leafy greens and pounded yam.", 5200),
                     ("Beef suya", "Grilled food", "Spiced grilled beef with onions and tomatoes.", 3000),
                     ("Chicken shawarma", "Fast food", "Chicken, vegetables and house sauce in flatbread.", 4000),
                     ("Fresh zobo", "Drinks", "Chilled hibiscus drink with ginger.", 900),
                 ],
             )
         db.commit()
 
     def read_cart():
         raw_cart = session.get("cart", {})
         cart = {}
         for item_id, quantity in raw_cart.items():
             try:
                 parsed_id, parsed_quantity = int(item_id), int(quantity)
             except (TypeError, ValueError):
                 continue
             if parsed_id > 0 and parsed_quantity > 0:
                 cart[parsed_id] = parsed_quantity
         return cart
 
     def cart_items():
         cart = read_cart()
         if not cart:
             return []
         placeholders = ",".join("?" for _ in cart)
         items = get_db().execute(
             f"SELECT * FROM menu_items WHERE id IN ({placeholders}) AND available = 1",
             tuple(cart),
         ).fetchall()
         return [
             {
                 **dict(item),
                 "quantity": cart[item["id"]],
                 "line_total": item["price"] * cart[item["id"]],
             }
             for item in items
         ]
 
     def order_with_items(order_id):
         order = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
         if order is None:
             return None
         items = get_db().execute(
             "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
         ).fetchall()
         return {
             **dict(order),
             "items": [dict(item) for item in items],
             "total": sum(item["unit_price"] * item["quantity"] for item in items),
         }
 
     def checkout_page(items, total):
         summary = "".join(
             f"<li>{item['quantity']} × {escape(item['name'])} — {naira(item['line_total'])}</li>"
             for item in items
         )
         content = f"""
 <h2>Checkout</h2>
 <h3>Order summary</h3><ul>{summary}</ul>
 <p><strong>Total: {naira(total)}</strong></p>
 <form method="post">
 <p><label>Your name <input name="customer_name" required maxlength="100"></label></p>
 <p><label>Delivery address <textarea name="address" required maxlength="500"></textarea></label></p>
 <p><label>Delivery time <input name="delivery_time" placeholder="ASAP or preferred time" required maxlength="100"></label></p>
 <p><label>Payment option <select name="payment_method" required>
 <option value="cash_on_delivery">Cash on delivery (demo selection)</option>
 <option value="online_demo">Online payment placeholder (not processed)</option>
 </select></label></p>
 <p>No card details are requested or stored. No map or GPS validation is performed.</p>
 <button type="submit">Place demo order</button>
 </form>
 """
         return page("Checkout", content)
 
     @app.route("/")
     def index():
         category = request.args.get("category", "").strip()
         search = request.args.get("q", "").strip()
         clauses = ["available = 1"]
         params = []
         if category:
             clauses.append("category = ?")
             params.append(category)
         if search:
             clauses.append("(name LIKE ? OR description LIKE ?)")
             params.extend((f"%{search}%", f"%{search}%"))
         db = get_db()
         foods = db.execute(
             f"SELECT * FROM menu_items WHERE {' AND '.join(clauses)} ORDER BY category, name",
             params,
         ).fetchall()
         categories = db.execute(
             "SELECT DISTINCT category FROM menu_items ORDER BY category"
         ).fetchall()
         category_options = "".join(
             f'<option value="{escape(row["category"])}"'
             f'{" selected" if row["category"] == category else ""}>'
             f'{escape(row["category"])}</option>'
             for row in categories
         )
         food_cards = "".join(
             f"""<article>
 <h3>{escape(food["name"])}</h3>
 <p>{escape(food["description"])}</p>
 <p>{escape(food["category"])} · <strong>{naira(food["price"])}</strong></p>
 <form method="post" action="{url_for('add_to_cart', item_id=food['id'])}">
 <label>Quantity <input type="number" name="quantity" value="1" min="1" max="20"></label>
 <button type="submit">Add to cart</button>
 </form>
 </article>"""
             for food in foods
         ) or "<p>No available menu items matched your search.</p>"
         content = f"""
 <h2>Find your next meal</h2>
 <form method="get" action="{url_for('index')}">
 <label>Search food <input name="q" value="{escape(search)}" placeholder="e.g. jollof"></label>
 <label>Category <select name="category">
 <option value="">All categories</option>{category_options}
 </select></label>
 <button type="submit">Search</button>
 </form>
 {food_cards}
 """
         return page("Menu", content)
 
     @app.post("/cart/add/<int:item_id>")
     def add_to_cart(item_id):
         item = get_db().execute(
             "SELECT id FROM menu_items WHERE id = ? AND available = 1", (item_id,)
         ).fetchone()
         if item is None:
             abort(404)
         try:
             quantity = int(request.form.get("quantity", "1"))
         except ValueError:
             quantity = 0
         if not 1 <= quantity <= 20:
             flash("Choose a quantity between 1 and 20.")
             return redirect(url_for("index"))
         cart = read_cart()
         cart[item_id] = min(cart.get(item_id, 0) + quantity, 20)
         session["cart"] = {str(key): value for key, value in cart.items()}
         flash("Added to your cart.")
         return redirect(url_for("index"))
 
     @app.route("/cart", methods=["GET", "POST"])
     def cart():
         items = cart_items()
         total = sum(item["line_total"] for item in items)
         if request.method == "POST":
             action = request.form.get("action")
             if action == "remove":
                 cart_data = read_cart()
                 try:
                     cart_data.pop(int(request.form.get("item_id", "")), None)
                 except ValueError:
                     pass
                 session["cart"] = {str(key): value for key, value in cart_data.items()}
                 return redirect(url_for("cart"))
             if action == "update":
                 updated_cart = {}
                 for item in items:
                     try:
                         quantity = int(request.form.get(f"quantity_{item['id']}", "0"))
                     except ValueError:
                         quantity = 0
                     if 1 <= quantity <= 20:
                         updated_cart[item["id"]] = quantity
                     elif quantity != 0:
                         flash("Quantities must be between 1 and 20, or zero to remove.")
                         return redirect(url_for("cart"))
                 session["cart"] = {str(key): value for key, value in updated_cart.items()}
                 return redirect(url_for("cart"))
         if not items:
             content = f'<h2>Your cart</h2><p>Your cart is empty. <a href="{url_for("index")}">Browse the menu</a>.</p>'
             return page("Cart", content)
         rows = "".join(
             f"""<tr>
 <td>{escape(item['name'])}</td>
 <td>{naira(item['price'])}</td>
 <td><input form="cart-update" type="number" name="quantity_{item['id']}" value="{item['quantity']}" min="0" max="20"></td>
 <td>{naira(item['line_total'])}</td>
 <td><form method="post"><input type="hidden" name="action" value="remove"><input type="hidden" name="item_id" value="{item['id']}"><button type="submit">Remove</button></form></td>
 </tr>"""
             for item in items
         )
         content = f"""
 <h2>Your cart</h2>
 <form id="cart-update" method="post"><input type="hidden" name="action" value="update"></form>
 <table><thead><tr><th>Food</th><th>Unit price</th><th>Quantity</th><th>Subtotal</th><th>Remove</th></tr></thead><tbody>{rows}</tbody></table>
 <p><strong>Total: {naira(total)}</strong></p>
 <button type="submit" form="cart-update">Update quantities</button>
 <p><a href="{url_for('checkout')}">Continue to checkout</a></p>
 """
         return page("Cart", content)
 
     @app.route("/checkout", methods=["GET", "POST"])
     def checkout():
         items = cart_items()
         if not items:
             flash("Your cart is empty or contains unavailable items.")
             return redirect(url_for("cart"))
         total = sum(item["line_total"] for item in items)
         if request.method == "POST":
             customer_name = request.form.get("customer_name", "").strip()
             address = request.form.get("address", "").strip()
             delivery_time = request.form.get("delivery_time", "").strip()
             payment_method = request.form.get("payment_method", "")
             if not customer_name or not address or not delivery_time:
                 flash("Enter your name, delivery address and preferred delivery time.")
                 return checkout_page(items, total)
             if payment_method not in {"cash_on_delivery", "online_demo"}:
                 flash("Select a listed payment option.")
                 return checkout_page(items, total)
             db = get_db()
             cursor = db.execute(
                 """
                 INSERT INTO orders (customer_name, address, delivery_time, payment_method)
                 VALUES (?, ?, ?, ?)
                 """,
                 (customer_name, address, delivery_time, payment_method),
             )
             order_id = cursor.lastrowid
             db.executemany(
                 """
                 INSERT INTO order_items (order_id, menu_item_id, item_name, unit_price, quantity)
                 VALUES (?, ?, ?, ?, ?)
                 """,
                 [
                     (order_id, item["id"], item["name"], item["price"], item["quantity"])
                     for item in items
                 ],
             )
             db.commit()
             session.pop("cart", None)
             flash(f"Order #{order_id} placed. Payment and delivery integrations are demo-only.")
             return redirect(url_for("orders"))
         return checkout_page(items, total)
 
     @app.route("/orders")
     def orders():
         db = get_db()
         order_rows = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
         customer_orders = [order_with_items(row["id"]) for row in order_rows]
         if not customer_orders:
             content = "<h2>Order history</h2><p>You have not placed any orders yet.</p>"
             return page("Orders", content)
         articles = "".join(
             f"""<article>
 <h3>Order #{order['id']} · {escape(order['status'].replace('_', ' ').title())}</h3>
 <p>Placed {escape(order['created_at'])} · Delivery to {escape(order['address'])} · Requested: {escape(order['delivery_time'])}</p>
 <ul>{''.join(f"<li>{item['quantity']} × {escape(item['item_name'])} — {naira(item['unit_price'] * item['quantity'])}</li>" for item in order['items'])}</ul>
 <p><strong>Total: {naira(order['total'])}</strong></p>
 </article>"""
             for order in customer_orders
         )
         return page("Orders", f"<h2>Order history</h2>{articles}")
 
     @app.route("/restaurant", methods=["GET", "POST"])
     def restaurant():
         db = get_db()
         if request.method == "POST" and request.form.get("action") == "add_item":
             name = request.form.get("name", "").strip()
             category = request.form.get("category", "").strip()
             description = request.form.get("description", "").strip()
             try:
                 price = int(request.form.get("price", "0"))
             except ValueError:
                 price = 0
             if not name or not category or price < 1:
                 flash("Enter a food name, category and valid whole-number price.")
             else:
                 db.execute(
                     "INSERT INTO menu_items (name, category, description, price) VALUES (?, ?, ?, ?)",
                     (name, category, description, price),
                 )
                 db.commit()
                 flash("Menu item added.")
             return redirect(url_for("restaurant"))
         if request.method == "POST" and request.form.get("action") == "toggle_item":
             try:
                 item_id = int(request.form.get("item_id", "0"))
             except ValueError:
                 abort(400)
             db.execute(
                 "UPDATE menu_items SET available = CASE available WHEN 1 THEN 0 ELSE 1 END WHERE id = ?",
                 (item_id,),
             )
             db.commit()
             return redirect(url_for("restaurant"))
         menu = db.execute("SELECT * FROM menu_items ORDER BY category, name").fetchall()
         order_rows = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
         restaurant_orders = [order_with_items(row["id"]) for row in order_rows]
         menu_items = "".join(
             f"""<li>{escape(item['name'])} — {naira(item['price'])} ({escape(item['category'])}) · {"Available" if item['available'] else "Sold out"}
 <form method="post"><input type="hidden" name="action" value="toggle_item"><input type="hidden" name="item_id" value="{item['id']}"><button type="submit">Mark {"sold out" if item['available'] else "available"}</button></form></li>"""
             for item in menu
         )
         next_statuses = {
