"""Chạy web trên máy: python bainhom_cai_tien/web/serve.py rồi mở http://localhost:8124"""
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def end_headers(self):  # cho phép CPU chạy nhiều luồng
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "credentialless")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


os.chdir(os.path.dirname(os.path.abspath(__file__)))
print("Mở http://localhost:8124")
ThreadingHTTPServer(("127.0.0.1", 8124), H).serve_forever()
