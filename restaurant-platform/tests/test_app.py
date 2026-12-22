diff --git a/root/restaurant-platform/tests/test_app.py b/root/restaurant-platform/tests/test_app.py
index 0000000..0000000 100644
--- a/root/restaurant-platform/tests/test_app.py
+++ b/root/restaurant-platform/tests/test_app.py
@@ -1,92 +1,92 @@
 import sqlite3
 import tempfile
 import unittest
 from pathlib import Path
 
 from app import create_app
 
 
 class RestaurantAppTests(unittest.TestCase):
     def setUp(self):
         self.temp_dir = tempfile.TemporaryDirectory()
         database = Path(self.temp_dir.name) / "test.db"
         self.app = create_app(
             {
                 "TESTING": True,
                 "SECRET_KEY": "test-key",
                 "DATABASE": str(database),
             }
         )
         with self.app.app_context():
             self.app.init_db()
         self.client = self.app.test_client()
 
     def tearDown(self):
         self.temp_dir.cleanup()
 
     def _menu_item_id(self):
         connection = sqlite3.connect(self.app.config["DATABASE"])
         try:
             return connection.execute("SELECT id FROM menu_items LIMIT 1").fetchone()[0]
         finally:
             connection.close()
 
     def test_seed_menu_is_searchable(self):
         response = self.client.get("/?q=jollof")
         self.assertEqual(response.status_code, 200)
         self.assertIn("Jollof rice and chicken", response.get_data(as_text=True))
 
     def test_checkout_persists_order_and_clears_cart(self):
         food_id = self._menu_item_id()
         self.client.post(f"/cart/add/{food_id}", data={"quantity": "2"})
         response = self.client.post(
             "/checkout",
             data={
                 "customer_name": "Ada",
                 "address": "12 Example Road, Lagos",
                 "delivery_time": "ASAP",
                 "payment_method": "cash_on_delivery",
             },
             follow_redirects=True,
         )
         text = response.get_data(as_text=True)
         self.assertEqual(response.status_code, 200)
         self.assertIn("Order #1 placed", text)
         self.assertIn("Order #1", text)
         self.assertIn("2 ×", text)
         cart_response = self.client.get("/cart")
         self.assertIn("Your cart is empty", cart_response.get_data(as_text=True))
 
     def test_rider_delivers_only_after_restaurant_workflow(self):
         connection = sqlite3.connect(self.app.config["DATABASE"])
         connection.execute(
             """
             INSERT INTO orders (customer_name, address, delivery_time, payment_method)
             VALUES (?, ?, ?, ?)
             """,
             ("Ada", "12 Example Road", "ASAP", "cash_on_delivery"),
         )
         connection.commit()
         connection.close()
 
         self.client.post("/rider/orders/1/status", follow_redirects=True)
         admin_text = self.client.get("/admin").get_data(as_text=True)
         self.assertIn("New: 1", admin_text)
 
         self.client.post("/restaurant/orders/1/status", data={"status": "accepted"})
         self.client.post("/restaurant/orders/1/status", data={"status": "preparing"})
         self.client.post("/restaurant/orders/1/status", data={"status": "ready"})
         self.assertIn(
             "Order #1",
             self.client.get("/rider").get_data(as_text=True),
         )
 
         self.client.post("/rider/orders/1/status")
         self.client.post("/rider/orders/1/status")
         admin_text = self.client.get("/admin").get_data(as_text=True)
         self.assertIn("Delivered: 1", admin_text)
 
 
 if __name__ == "__main__":
     unittest.main()
