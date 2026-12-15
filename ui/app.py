"""Server antarmuka web Python untuk Knapsack Planner (Kelompok 05).

Jalankan:
    python main.py --ui
atau:
    python -m ui.app --port 8501
"""
import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
import sys
import urllib.parse
import webbrowser

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import main  # noqa: E402
from algorithms import dp  # noqa: E402
from ui import services  # noqa: E402

UI_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(UI_DIR, "templates")
STATIC_DIR = os.path.join(UI_DIR, "static")


class KnapsackHTTPHandler(BaseHTTPRequestHandler):
    """Menangani halaman HTML, aset statis, gambar benchmark, dan endpoint API JSON."""

    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):  # noqa: A002
        return  # jaga konsol tetap bersih saat dijalankan atau diuji

    def _send_bytes(self, status: int, content_type: str, payload: bytes, extra_headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, status: int, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _serve_file(self, base_dir: str, rel_path: str):
        safe_path = os.path.normpath(os.path.join(base_dir, rel_path))
        if not safe_path.startswith(os.path.abspath(base_dir)) or not os.path.isfile(safe_path):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Berkas tidak ditemukan."})
            return
        mime, _ = mimetypes.guess_type(safe_path)
        if safe_path.endswith(".css"):
            mime = "text/css; charset=utf-8"
        elif safe_path.endswith(".js"):
            mime = "application/javascript; charset=utf-8"
        elif safe_path.endswith(".html"):
            mime = "text/html; charset=utf-8"
        with open(safe_path, "rb") as fh:
            self._send_bytes(HTTPStatus.OK, mime or "application/octet-stream", fh.read())

    def do_GET(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._serve_file(TEMPLATES_DIR, "index.html")
            return

        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            self._serve_file(STATIC_DIR, rel)
            return

        if path.startswith("/benchmark/hasil/"):
            rel = path[len("/benchmark/hasil/"):]
            self._serve_file(services.BENCH_DIR, rel)
            return

        if path == "/api/bootstrap":
            payload = {
                "scenarios": services.load_default_scenarios(),
                "algorithms": [
                    {
                        "key": m["key"],
                        "name": m["name"],
                        "complexity": m["complexity"],
                        "optimal": m["optimal"],
                        "author": m["author"],
                        "summary": m["summary"],
                    }
                    for m in services.ALGO_META
                ],
                "limits": {
                    "bf_max_n": main.BATAS_BRUTE_FORCE,
                    "node_limit": main.BATAS_NODE,
                    "dp_max_cells": dp.MAX_CELLS_DEFAULT,
                },
                "greedy_failure": services.get_greedy_failure_data(),
                "benchmark": services.load_benchmark_results(),
                "docs": services.list_docs(),
                "team": services.TEAM_MEMBERS,
            }
            self._send_json(HTTPStatus.OK, payload)
            return

        if path == "/api/docs":
            qs = urllib.parse.parse_qs(parsed.query)
            slug = (qs.get("slug") or ["laporan_lengkap"])[0]
            try:
                self._send_json(HTTPStatus.OK, services.read_doc(slug))
            except ValueError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint tidak ditemukan."})

    def do_POST(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
        except (ValueError, UnicodeDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Format permintaan JSON tidak valid."})
            return

        try:
            if path == "/api/solve":
                res = services.solve_comparison(
                    raw_items=body.get("items", []),
                    budget=int(body.get("budget", 0)),
                    selected_keys=body.get("algorithms"),
                    bf_max_n=int(body.get("bf_max_n", main.BATAS_BRUTE_FORCE)),
                    node_limit=int(body.get("node_limit", main.BATAS_NODE)),
                    dp_max_cells=int(body.get("dp_max_cells", dp.MAX_CELLS_DEFAULT)),
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/dp-table":
                res = services.get_dp_table_preview(
                    raw_items=body.get("items", []),
                    budget=int(body.get("budget", 0)),
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/greedy-stats":
                res = services.run_greedy_stats(
                    n=int(body.get("n", 12)),
                    trials=int(body.get("trials", 100)),
                    seed=int(body.get("seed", 42)),
                    ratio=float(body.get("ratio", 0.5)),
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/generate":
                res = services.generate_random_scenario(
                    n=int(body.get("n", 15)),
                    seed=int(body.get("seed", 42)),
                    ratio=float(body.get("ratio", 0.5)),
                    cost_min=int(body.get("cost_min", 1)),
                    cost_max=int(body.get("cost_max", 100)),
                    val_min=int(body.get("val_min", 1)),
                    val_max=int(body.get("val_max", 200)),
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/parse-csv":
                items = services.parse_csv_text(body.get("csv_text", ""))
                self._send_json(HTTPStatus.OK, {"items": items})
                return

            if path == "/api/export-csv":
                csv_text = services.export_csv_text(body.get("items", []))
                self._send_json(HTTPStatus.OK, {"csv_text": csv_text})
                return

            if path == "/api/benchmark/run":
                raw_sizes = body.get("sizes", [8, 10, 12, 16])
                sizes = [int(x) for x in raw_sizes]
                res = services.run_live_benchmark(
                    sizes=sizes,
                    repeats=int(body.get("repeats", 2)),
                    ratio=float(body.get("ratio", 0.5)),
                    seed=int(body.get("seed", 2024)),
                    node_limit=int(body.get("node_limit", 200_000)),
                    bf_max_n=int(body.get("bf_max_n", 16)),
                    batas_detik=float(body.get("batas_detik", 0.5)),
                    plot=bool(body.get("plot", True)),
                )
                self._send_json(HTTPStatus.OK, res)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint POST tidak ditemukan."})
        except (ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:  # pragma: no cover - jaga stabilitas server
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Kesalahan server: {exc}"})


def create_server(host: str = "127.0.0.1", port: int = 8501) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), KnapsackHTTPHandler)


def run_server(host: str = "127.0.0.1", port: int = 8501, open_browser: bool = True):
    server = create_server(host, port)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}"
    print(f"Knapsack Planner (Kelompok 05) berjalan di {url}")
    print("Tekan Ctrl+C untuk menghentikan server.")
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        server.server_close()


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description="Antarmuka Web Perencana Anggaran Knapsack")
    ap.add_argument("--host", default="127.0.0.1", help="Host server (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8501, help="Port server (default 8501)")
    ap.add_argument("--no-browser", action="store_true", help="Jangan buka browser otomatis")
    return ap.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    run_server(host=args.host, port=args.port, open_browser=not args.no_browser)
