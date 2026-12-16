"""Server trung gian cho trang dự báo thời tiết.

Chạy:  python3 server_thoi_tiet.py
Mở:    http://localhost:8000

- "/"            -> trang du_bao_thoi_tiet.html
- "/api/weather" -> tải dữ liệu từ eth.cnnd.vn rồi chuyển cho trang
                    (Python không bị chặn CORS như trình duyệt)
- Tải thành công thì lưu thêm vào weather.json; nếu lần sau mất mạng
  thì dùng bản đã lưu.
"""
import json
import ssl
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

UPSTREAM = "https://eth.cnnd.vn/api-weather.htm"  # chỉ gọi đúng link này
PORT = 8000
HERE = Path(__file__).resolve().parent
HTML = HERE / "du_bao_thoi_tiet.html"
CACHE = HERE / "weather.json"


def make_ssl_context():
    try:
        import certifi  # có thì dùng (tránh lỗi chứng chỉ trên macOS)
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch_upstream():
    req = urllib.request.Request(UPSTREAM, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20, context=make_ssl_context()) as r:
        raw = r.read()
    json.loads(raw.decode("utf-8"))  # kiểm tra đúng là JSON
    CACHE.write_bytes(raw)
    return raw


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._send(200, HTML.read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/weather":
            try:
                body = fetch_upstream()
            except Exception as e:
                if CACHE.exists():
                    print("Không tải được API, dùng bản đã lưu:", e)
                    body = CACHE.read_bytes()
                else:
                    msg = json.dumps({"error": str(e)}).encode()
                    return self._send(502, msg, "application/json")
            self._send(200, body, "application/json; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain")


if __name__ == "__main__":
    print(f"Mở trình duyệt tại http://localhost:{PORT}  (Ctrl+C để dừng)")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
