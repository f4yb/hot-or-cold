"""Tiny local web server for the Hot or Cold game (standard library only).

Why it exists: the game streams your music files, and browsers only allow that
over http, not when you double-click Index.html. This serves the folder it sits in
and supports "Range" requests so the music can loop and stay in sync.

Run:  python serve_game.py        (or double-click play-game.bat)
"""
import http.server
import os
import re
import socketserver
import threading
import webbrowser

PORT = 8000
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        m = re.match(r"bytes=(\d*)-(\d*)$", rng or "")
        if not (m and os.path.isfile(path)):
            return super().do_GET()
        size = os.path.getsize(path)
        if m.group(1) == "" and m.group(2) == "":
            return super().do_GET()
        if m.group(1) == "":                                  # suffix range: last N bytes
            start, end = max(0, size - int(m.group(2))), size - 1
        else:
            start = int(m.group(1))
            end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
        if start > end or start >= size:
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % size)
            self.end_headers()
            return
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with open(path, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    page = "Index.html"
    for f in os.listdir(HERE):
        if f.lower() == "index.html":
            page = f
    url = "http://localhost:%d/%s" % (PORT, page)
    print("Game running at", url, "(close this window to stop it)")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    Server(("127.0.0.1", PORT), Handler).serve_forever()
