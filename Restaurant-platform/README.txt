diff --git a/root/restaurant-platform/README.md b/root/restaurant-platform/README.md
index 0000000..0000000 100644
--- a/root/restaurant-platform/README.md
+++ b/root/restaurant-platform/README.md
@@ -1,33 +1,33 @@
 # Restaurant Platform MVP
 
 A small Flask application for a restaurant marketplace. It is intentionally an MVP: customer ordering, restaurant menu/order management, a rider handoff view, and an administrator overview are included. SQLite stores menu and order data locally.
 
 ## Run locally
 
 ```bash
 python -m venv .venv
 source .venv/bin/activate
 pip install -r requirements.txt
 python app.py
 ```
 
 Open `http://127.0.0.1:5000`. The app creates `restaurant.db` and seeds sample menu items on first run.
 
 ## Demo routes
 
 - `/` — browse/search food and add items to your cart
 - `/cart`, `/checkout`, `/orders` — review a cart, place an order, and see order updates
 - `/restaurant` — add menu items, mark food unavailable, and advance order status
 - `/rider` — mark ready orders picked up and delivered
 - `/admin` — view order counts, orders and recorded sales
 
 The role pages are demonstration screens, not authenticated dashboards. Do not expose this app publicly without adding authentication, authorization, CSRF protection, production configuration and appropriate operational controls. Online payment is a placeholder and does not process a charge or collect card details. Maps, GPS, live tracking, notifications and AI are not connected. `cash_on_delivery` is a demo order selection; no payment is recorded.
 
 The browser UI is rendered by Python response builders in `app.py`. There are no separate Jinja, CSS or JavaScript files.
 
 Run the focused checks with:
 
 ```bash
 python -m unittest discover -s tests -v
 ```
