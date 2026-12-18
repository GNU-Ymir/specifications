#!/usr/bin/env python3
"""Serves the book and its playground on this machine, as the VPS does: the site on one port, the playground on
another, its /compile, /version and /health forwarded to server.py, run on a third with the arguments after --."""

import argparse
import functools
import http.server
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORWARDED = ("/compile", "/version", "/health")


def static(directory):
    class Handler(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm"}

        def log_message(self, fmt, *a):
            pass

    return functools.partial(Handler, directory=directory)


def proxied(directory, service):
    class Handler(static(directory).func):
        def forward(self, body=None):
            req = urllib.request.Request(service + self.path, data=body, method=self.command,
                                         headers={"Content-Type": self.headers.get("Content-Type", "text/plain")})
            try:
                r = urllib.request.urlopen(req, timeout=120)
            except urllib.error.HTTPError as e:
                r = e
            except OSError as e:
                return self.send_error(502, f"the compile service does not answer: {e}")
            data = r.read()
            self.send_response(r.status)
            for h in ("Content-Type", "Retry-After"):
                if r.headers.get(h):
                    self.send_header(h, r.headers[h])
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.split("?")[0] in FORWARDED:
                return self.forward()
            super().do_GET()

        def do_POST(self):
            if self.path.split("?")[0] not in FORWARDED:
                return self.send_error(404)
            self.forward(self.rfile.read(int(self.headers.get("Content-Length", 0))))

    return functools.partial(Handler, directory=directory)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--site", required=True, help="the directory of the book")
    p.add_argument("--site-port", type=int, default=8000)
    p.add_argument("--page", help="the directory of the playground, served when given")
    p.add_argument("--page-port", type=int, default=8001)
    p.add_argument("--service-port", type=int, default=8790)
    p.add_argument("service", nargs=argparse.REMAINDER, help="-- then the arguments of server.py")
    args = p.parse_args()

    servers = [("the book", http.server.ThreadingHTTPServer(("127.0.0.1", args.site_port), static(args.site)))]
    service = None
    if args.page:
        extra = args.service[1:] if args.service[:1] == ["--"] else args.service
        service = subprocess.Popen([sys.executable, str(HERE / "server.py"), "--bind", "127.0.0.1",
                                    "--port", str(args.service_port), *extra])
        handler = proxied(args.page, f"http://127.0.0.1:{args.service_port}")
        servers.append(("the playground", http.server.ThreadingHTTPServer(("127.0.0.1", args.page_port), handler)))

    for name, server in servers:
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"serve: {name} at http://localhost:{server.server_address[1]}/", file=sys.stderr)
    try:
        if service:
            sys.exit(service.wait())
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        if service and service.poll() is None:
            service.terminate()
            service.wait()


if __name__ == "__main__":
    main()
