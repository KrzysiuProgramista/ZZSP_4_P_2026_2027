import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

MAIN = Path(__file__).resolve().parents[1] / "main.py"


class DemoTests(TestCase):
    def setUp(self):
        workdir = TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.workdir = Path(workdir.name)

    def run_demo(self, *args):
        result = subprocess.run(
            [sys.executable, str(MAIN), *args], cwd=self.workdir,
            capture_output=True, text=True, check=True,
        )
        return result.stdout.strip().splitlines()

    def test_default_sms_and_saved_order(self):
        confirmation, success = self.run_demo()
        with sqlite3.connect(self.workdir / "shopflow.db") as db:
            order_id, customer_id = db.execute("SELECT id, customer_id FROM orders").fetchone()
        self.assertEqual(customer_id, "cust_123")
        self.assertEqual(confirmation, f"[SMS] Sent confirmation for order {order_id}")
        self.assertEqual(success, f"Order placed successfully: {order_id}")
        self.assertFalse((self.workdir / "order_audit.jsonl").exists())

    def test_email_and_audit_append_one_entry_per_order(self):
        ids = []
        for _ in range(2):
            confirmation, success = self.run_demo("--channel", "email", "--audit")
            order_id = success.removeprefix("Order placed successfully: ")
            self.assertEqual(confirmation, f"[EMAIL] Sent to user@example.com: Order {order_id} confirmed!")
            ids.append(order_id)
        self.assertNotEqual(*ids)
        entries = [json.loads(line) for line in
                   (self.workdir / "order_audit.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(e["event"], e["order_id"]) for e in entries],
                         [("OrderPlaced", oid) for oid in ids])
