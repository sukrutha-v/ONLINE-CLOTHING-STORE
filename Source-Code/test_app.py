"""Tests for the main cases in the report (run: python -m unittest)."""
import os
import tempfile
import unittest

os.environ["ADMIN_PASSWORD"] = "test-only-password"
from app import create_app


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = create_app(os.path.join(self.tmp.name, "t.db")).test_client()
        self.client.post("/api/register", json={"username": "abc", "password": "secret1"})
        self.user = self.login("abc", "secret1")
        self.admin = self.login("admin", "test-only-password")

    def tearDown(self):
        self.tmp.cleanup()

    def login(self, name, password):
        r = self.client.post("/api/login", json={"username": name, "password": password})
        return {"Authorization": "Bearer " + r.get_json()["token"]}

    def test_tc01_tc02_login(self):
        self.assertIn("Authorization", self.user)
        r = self.client.post("/api/login", json={"username": "abc", "password": "wrong"})
        self.assertEqual(r.status_code, 401)

    def test_tc03_tc04_search_and_filter(self):
        self.assertEqual(self.client.get("/api/products?search=shirt").get_json()[0]["name"], "Cotton Shirt")
        self.assertTrue(all(p["size"] == "M" for p in self.client.get("/api/products?size=M").get_json()))

    def test_tc05_to_tc08_cart_checkout_payment(self):
        self.client.put("/api/cart/1", json={"quantity": 1}, headers=self.user)
        r = self.client.put("/api/cart/1", json={"quantity": 2}, headers=self.user)
        self.assertEqual(r.get_json()["total"], 1200)
        failed = self.client.post("/api/checkout", json={"address": "Guntur", "payment": "fail"}, headers=self.user)
        self.assertEqual(failed.status_code, 402)
        r = self.client.post("/api/checkout", json={"address": "Guntur", "payment": "success"}, headers=self.user)
        self.assertEqual((r.status_code, r.get_json()["total"]), (201, 1200))
        self.assertEqual(self.client.get("/api/products").get_json()[0]["stock"], 18)

    def test_tc09_admin_updates_stock(self):
        r = self.client.put("/api/admin/products/1/stock", json={"stock": 50}, headers=self.admin)
        self.assertEqual(r.status_code, 200)

    def test_tc10_unauthorized_admin_access(self):
        self.assertEqual(self.client.get("/api/admin/report", headers=self.user).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/report").status_code, 401)


if __name__ == "__main__":
    unittest.main()
