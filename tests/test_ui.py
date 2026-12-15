"""Pengujian end-to-end server web Python dan API antarmuka Knapsack Planner."""
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ui.app import create_server  # noqa: E402


class TestKnapsackWebUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def _get(self, path: str):
        with urllib.request.urlopen(f"{self.base_url}{path}", timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post_json(self, path: str, body: dict):
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_halaman_html_semantik_dan_aset(self):
        status, html = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn('<html lang="id"', html)
        self.assertIn("<header", html)
        self.assertIn("<nav", html)
        self.assertIn("<main", html)
        self.assertIn("<footer", html)
        self.assertEqual(html.count("<h1"), 1)
        self.assertNotIn("\u2014", html)

        st_css, css = self._get("/static/styles.css")
        st_js, js = self._get("/static/app.js")
        self.assertEqual(st_css, 200)
        self.assertEqual(st_js, 200)
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("bootstrap", js)

    def test_bootstrap_memuat_semua_modul_repo(self):
        status, raw = self._get("/api/bootstrap")
        self.assertEqual(status, 200)
        data = json.loads(raw)

        scenario_ids = {s["id"] for s in data["scenarios"]}
        self.assertIn("studi-kampus", scenario_ids)
        self.assertIn("contoh-kecil", scenario_ids)
        self.assertIn("data-acak-15", scenario_ids)
        self.assertIn("greedy-gagal-1", scenario_ids)

        algo_keys = [a["key"] for a in data["algorithms"]]
        self.assertEqual(
            algo_keys,
            ["brute_force", "greedy", "dp", "backtracking", "branch_and_bound"],
        )
        self.assertEqual(len(data["greedy_failure"]["cases"]), 3)
        self.assertEqual(len(data["benchmark"]["images"]), 5)
        self.assertTrue(len(data["benchmark"]["tables"]["ringkasan"]) > 0)
        self.assertTrue(len(data["docs"]) >= 4)

    def test_solve_studi_kasus_kampus_optimal_405(self):
        _, raw = self._get("/api/bootstrap")
        data = json.loads(raw)
        kampus = next(s for s in data["scenarios"] if s["id"] == "studi-kampus")

        status, res = self._post_json("/api/solve", {
            "items": kampus["items"],
            "budget": 15000,
        })
        self.assertEqual(status, 200)
        self.assertEqual(res["optimal_value"], 405)
        self.assertEqual(res["best"]["value"], 405)
        self.assertEqual(res["best"]["cost"], 15000)

        by_key = {r["key"]: r for r in res["results"]}
        self.assertEqual(by_key["greedy"]["value"], 385)
        self.assertEqual(by_key["dp"]["value"], 405)
        self.assertEqual(by_key["branch_and_bound"]["value"], 405)

    def test_solve_tanpa_algoritma_mengembalikan_error_400(self):
        status, res = self._post_json("/api/solve", {
            "items": [{"name": "A", "cost": 1, "value": 2}],
            "budget": 5,
            "algorithms": [],
        })
        self.assertEqual(status, 400)
        self.assertIn("error", res)

    def test_dp_table_dan_skala_fpb(self):
        _, raw = self._get("/api/bootstrap")
        data = json.loads(raw)
        contoh = next(s for s in data["scenarios"] if s["id"] == "contoh-kecil")
        status, dp_res = self._post_json("/api/dp-table", {
            "items": contoh["items"],
            "budget": 5,
        })
        self.assertEqual(status, 200)
        self.assertFalse(dp_res["too_large"])
        self.assertEqual(dp_res["best_value"], 7)

        kampus = next(s for s in data["scenarios"] if s["id"] == "studi-kampus")
        st2, dp_kampus = self._post_json("/api/dp-table", {
            "items": kampus["items"],
            "budget": 15000,
        })
        self.assertEqual(st2, 200)
        self.assertFalse(dp_kampus["too_large"])
        self.assertEqual(dp_kampus["scale"], 100)
        self.assertEqual(dp_kampus["best_value"], 405)

    def test_csv_generator_greedy_stats_dan_docs(self):
        st_gen, gen = self._post_json("/api/generate", {"n": 10, "seed": 7, "ratio": 0.5})
        self.assertEqual(st_gen, 200)
        self.assertEqual(len(gen["items"]), 10)

        st_csv, parsed = self._post_json("/api/parse-csv", {
            "csv_text": "name,cost,value\nA,10,60\nB,20,100\nC,30,120\n"
        })
        self.assertEqual(st_csv, 200)
        self.assertEqual(len(parsed["items"]), 3)

        st_bad, bad = self._post_json("/api/parse-csv", {"csv_text": "name,cost\nA,10\n"})
        self.assertEqual(st_bad, 400)
        self.assertIn("error", bad)

        st_gs, gs = self._post_json("/api/greedy-stats", {"n": 10, "trials": 20, "seed": 3, "ratio": 0.5})
        self.assertEqual(st_gs, 200)
        self.assertTrue(0 <= gs["persen_optimal"] <= 100)

        st_doc, doc_raw = self._get("/api/docs?slug=laporan_lengkap")
        self.assertEqual(st_doc, 200)
        self.assertIn("Knapsack", json.loads(doc_raw)["content"])

        with urllib.request.urlopen(f"{self.base_url}/benchmark/hasil/grafik_waktu_vs_n.png", timeout=10) as resp:
            self.assertEqual(resp.status, 200)
            self.assertTrue(len(resp.read()) > 1000)


if __name__ == "__main__":
    unittest.main()
