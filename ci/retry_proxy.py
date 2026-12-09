"""Tiny pass-through in front of LiteLLM: on a 429 (free-tier per-minute quota) wait and retry for up to 25 min."""
import http.client, sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
UP = ("127.0.0.1", 4001)
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def _do(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        deadline = time.time() + 1500
        while True:
            c = http.client.HTTPConnection(*UP, timeout=1800)
            c.request(self.command, self.path, body=body, headers=hdrs)
            r = c.getresponse()
            if r.status == 429 and time.time() < deadline:
                r.read(); c.close(); time.sleep(20); continue
            self.send_response(r.status)
            for k, v in r.getheaders():
                if k.lower() not in ("transfer-encoding", "connection"):
                    self.send_header(k, v)
            self.end_headers()
            while True:
                b = r.read(1024) if False else r.read1(65536)
                if not b: break
                self.wfile.write(b); self.wfile.flush()
            c.close(); return
    do_GET = do_POST = do_PUT = do_DELETE = _do
    def log_message(self, *a): pass
ThreadingHTTPServer(("0.0.0.0", 4000), H).serve_forever()
