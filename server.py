#!/usr/bin/env python3
"""Static file server for the sticker app + a sink for Agentation annotations.

Serves the project directory like `python -m http.server`, and additionally:
  POST /__annotations  -> append the JSON body (one line) to annotations.jsonl,
                          and mirror any markdown to annotations.md
  GET  /__annotations  -> return annotations.jsonl

So "read annotations" just means reading annotations.jsonl / annotations.md.
"""
import http.server, socketserver, json, os, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
JSONL = os.path.join(HERE, "annotations.jsonl")
MD = os.path.join(HERE, "annotations.md")


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path.split("?")[0] != "/__annotations":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n).decode("utf-8", "replace")
        try:
            data = json.loads(raw)
        except Exception:
            data = {"raw": raw}
        data["_ts"] = datetime.datetime.now().isoformat(timespec="seconds")
        with open(JSONL, "a") as f:
            f.write(json.dumps(data) + "\n")
        md = None
        if isinstance(data, dict):
            md = data.get("markdown") or (data.get("payload") or {}).get("markdown")
        if md:
            with open(MD, "w") as f:
                f.write(md)
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/__annotations":
            body = b""
            if os.path.exists(JSONL):
                with open(JSONL, "rb") as f:
                    body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def log_message(self, *a):
        pass


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


if __name__ == "__main__":
    os.chdir(HERE)
    ThreadingServer(("127.0.0.1", 5173), Handler).serve_forever()
