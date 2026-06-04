"""Serve the AES comparison dashboard locally.

Run:
    python serve_frontend.py
Then open:
    http://127.0.0.1:8000/frontend/
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


class DashboardHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 8000), DashboardHandler)
    print('Serving dashboard at http://127.0.0.1:8000/frontend/')
    print('Press Ctrl+C to stop.')
    server.serve_forever()
