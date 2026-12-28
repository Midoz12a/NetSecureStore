import os
import tempfile
import unittest
from pathlib import Path

_temporary = tempfile.TemporaryDirectory()
os.environ["NETSECURE_DB"] = str(Path(_temporary.name) / "test.sqlite3")
from app import app


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_pages(self):
        for path in ("/", "/?category=1", "/?q=router", "/product/1", "/cart", "/reports", "/orders/1"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_catalog(self):
        self.assertEqual(len(self.client.get("/api/products").json), 20)
        self.assertEqual(self.client.get("/product/99999").status_code, 404)

    def test_checkout(self):
        before = self.client.get("/api/products").json[0]["stock"]
        response = self.client.post("/api/orders", json={"items": {"1": 1}, "name": "Demo"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/orders/" + str(response.json["id"])).status_code, 200)
        self.assertEqual(self.client.get("/api/products").json[0]["stock"], before - 1)
        self.assertEqual(self.client.post("/api/orders", json={"items": {"1": 999999}}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
