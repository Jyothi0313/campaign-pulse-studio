import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

import app


class TestCampaignPulse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_campaigns.db"
        self.conn = app.init_db(self.db_path)
        app.seed_sample_data(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_kpi_calculation(self):
        row = app.compute_kpis(
            {"impressions": 1000, "reach": 800, "saves": 40, "three_sec_views": 350, "clicks": 50, "spend_inr": 500.0}
        )
        self.assertEqual(row["save_rate_pct"], 5.0)
        self.assertEqual(row["hold_rate_pct"], 35.0)
        self.assertEqual(row["ctr_pct"], 5.0)
        self.assertEqual(row["cpc_inr"], 10.0)

    def test_create_list_delete_and_csv(self):
        created = app.create_campaign(
            self.conn,
            {
                "brand": "TestBrand",
                "platform": "Instagram Reel",
                "format": "9:16 Video",
                "hook": "Test hook",
                "cta": "Link in bio",
                "impressions": 2000,
                "reach": 1500,
                "saves": 75,
                "three_sec_views": 900,
                "clicks": 60,
                "spend_inr": 300.0,
            },
        )
        self.assertEqual(created["save_rate_pct"], 5.0)
        items = app.list_campaigns(self.conn)
        self.assertEqual(len(items), 4)
        csv_text = app.export_csv(self.conn)
        self.assertIn("TestBrand", csv_text)
        self.assertTrue(app.delete_campaign(self.conn, created["id"]))
        self.assertEqual(len(app.list_campaigns(self.conn)), 3)

    def test_hook_generator_and_http(self):
        hooks = app.generate_hooks("AI Reels", "D2C founders", "contrarian")
        self.assertEqual(len(hooks), 2)
        self.assertIn("AI Reels", hooks[0]["hook"])

        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(self.conn))
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/analytics") as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["total_campaigns"], 3)

            req = Request(
                f"http://127.0.0.1:{port}/api/hooks",
                data=json.dumps({"topic": "SEO", "audience": "students"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(req) as resp:
                hdata = json.loads(resp.read().decode("utf-8"))
                self.assertGreaterEqual(len(hdata["hooks"]), 4)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
