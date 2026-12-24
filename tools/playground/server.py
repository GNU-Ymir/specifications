#!/usr/bin/env python3
"""The compile service of the playground of the HTML book.

POST /compile takes a Ymir file (text/plain, UTF-8) and answers the WebAssembly program it compiles to
(application/wasm), or with 422 and the diagnostics of brokkr (text/plain); GET /version answers the version
of the compiler. It never runs a program: the
page does, in the browser of the reader. What it bounds, so that no client can take the machine:

- the size of a source (--max-source), the time and CPU of a compilation (--timeout), and its address space
  (--memory), run as a user id of its own (--uids);
- the compilations of a client, a token bucket per address (--rate a minute, --burst at once): 429 past it;
- the compilations at once (--jobs) and those waiting for one (--queue): 503 past them.

A program already compiled is answered from the cache (--cache, at most --cache-mb), costing nothing. Behind
a reverse proxy, the address of a client is the last of X-Forwarded-For in the requests of a --trust-proxy
address, and the address of the peer otherwise. On a Unix socket (--unix), whose front lets only the proxy in,
it is the last of X-Forwarded-For of every request. A page of another origin reads the answers when it is one
of the --origin.
"""

import argparse
import http.server
import os
import socket
import socketserver
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compiler import ANSI_RE, Compiler  # noqa: E402


class Buckets:
    """A token bucket per client: `rate` tokens a minute, at most `burst` of them saved."""

    def __init__(self, rate, burst):
        self.rate, self.burst = rate / 60.0, burst
        self.tokens = {}
        self.lock = threading.Lock()

    def take(self, client):
        """Takes a token of client, and returns 0, or the seconds until it has one."""
        now = time.monotonic()
        with self.lock:
            if len(self.tokens) > 100_000:
                self.tokens = {c: v for c, v in self.tokens.items() if now - v[1] < self.burst / self.rate}
            tokens, last = self.tokens.get(client, (self.burst, now))
            tokens = min(self.burst, tokens + (now - last) * self.rate)
            if tokens < 1:
                self.tokens[client] = (tokens, now)
                return (1 - tokens) / self.rate
            self.tokens[client] = (tokens - 1, now)
            return 0


class Gate:
    """At most `jobs` compilations at once, and `queue` waiting: enter returns False past them."""

    def __init__(self, jobs, queue, wait):
        self.slots = threading.Semaphore(jobs)
        self.room = jobs + queue
        self.inside = 0
        self.wait = wait
        self.lock = threading.Lock()

    def enter(self):
        with self.lock:
            if self.inside >= self.room:
                return False
            self.inside += 1
        if self.slots.acquire(timeout=self.wait):
            return True
        with self.lock:
            self.inside -= 1
        return False

    def leave(self):
        self.slots.release()
        with self.lock:
            self.inside -= 1


class Cache:
    """The programs and the diagnostics compiled so far, the least recently used dropped past `limit` bytes."""

    def __init__(self, path, limit):
        self.path, self.limit = Path(path), limit
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

    def get(self, key):
        for ext, ok in ((".wasm", True), (".txt", False)):
            f = self.path / (key + ext)
            if f.exists():
                os.utime(f)
                return ok, f.read_bytes()
        return None

    def put(self, key, ok, data):
        with self.lock:
            tmp = self.path / f"{key}.tmp"
            tmp.write_bytes(data)
            tmp.rename(self.path / (key + (".wasm" if ok else ".txt")))
            files = [(f.stat(), f) for f in self.path.iterdir() if f.suffix in (".wasm", ".txt")]
            total = sum(st.st_size for st, _ in files)
            for st, f in sorted(files, key=lambda e: e[0].st_mtime):
                if total <= self.limit:
                    break
                f.unlink(missing_ok=True)
                total -= st.st_size


class UnixHTTPServer(http.server.ThreadingHTTPServer):
    """A threading HTTP server listening on a Unix socket."""

    address_family = socket.AF_UNIX

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = "localhost", 0


def handler(args, compiler, buckets, gate, cache):
    version = (ANSI_RE.sub("", compiler.version).strip().split("\n")[0] + "\n").encode()

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "ymir-play"
        timeout = 15

        def client(self):
            if args.unix:
                forwarded = self.headers.get("X-Forwarded-For", "") if hasattr(self, "headers") else ""
                return forwarded.split(",")[-1].strip() or "unix"
            if self.client_address[0] in args.trust_proxy:
                forwarded = self.headers.get("X-Forwarded-For", "")
                if forwarded:
                    return forwarded.split(",")[-1].strip()
            return self.client_address[0]

        def cors(self):
            origin = self.headers.get("Origin", "")
            if origin in args.origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Expose-Headers", "Retry-After")
            if args.origin:
                self.send_header("Vary", "Origin")
            return origin in args.origin

        def answer(self, status, body, ctype="text/plain; charset=utf-8", headers=()):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.cors()
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(204)
            if self.cors():
                self.send_header("Access-Control-Allow-Methods", "POST")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Max-Age", "86400")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            if self.path == "/health":
                return self.answer(200, b"ok\n")
            if self.path == "/version":
                return self.answer(200, version)
            self.answer(404, b"not found\n")

        def do_POST(self):
            if self.path != "/compile":
                return self.answer(404, b"not found\n")
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self.answer(411, b"a Content-Length is required\n")
            if length > args.max_source:
                self.close_connection = True
                return self.answer(413, f"a source is at most {args.max_source} bytes\n".encode())
            try:
                source = self.rfile.read(length).decode("utf-8")
            except UnicodeDecodeError:
                return self.answer(400, b"the source is not UTF-8\n")

            key = compiler.key(source)
            hit = cache.get(key)
            if hit is None:
                wait = buckets.take(self.client())
                if wait:
                    return self.answer(429, b"too many compilations, try again in a moment\n",
                                       headers=[("Retry-After", str(int(wait) + 1))])
                if not gate.enter():
                    return self.answer(503, b"the compile service is busy, try again in a moment\n",
                                       headers=[("Retry-After", "5")])
                try:
                    hit = cache.get(key)
                    if hit is None:
                        ok, out = compiler.compile(source)
                        hit = (ok, out if ok else out.encode())
                        cache.put(key, *hit)
                finally:
                    gate.leave()
            ok, data = hit
            if ok:
                self.answer(200, data, "application/wasm")
            else:
                self.answer(422, data)

        def log_message(self, fmt, *a):
            sys.stderr.write(f"{self.log_date_time_string()} {self.client()} {fmt % a}\n")

    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--brokkr", required=True, help="a brokkr able to target wasm32-wasip1")
    p.add_argument("--wasi-sdk", help="the wasi-sdk brokkr uses (default: $WASI_SDK_PATH)")
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8790)
    p.add_argument("--unix", metavar="PATH", help="a Unix socket to listen on, in place of --bind and --port")
    p.add_argument("--jobs", type=int, default=2, help="compilations at once")
    p.add_argument("--queue", type=int, default=8, help="compilations waiting for one")
    p.add_argument("--rate", type=float, default=6, help="compilations a minute per client")
    p.add_argument("--burst", type=int, default=3, help="compilations at once per client")
    p.add_argument("--timeout", type=int, default=20, help="seconds a compilation may take")
    p.add_argument("--memory", type=int, default=1536, help="MiB of address space of a compilation")
    p.add_argument("--uids", metavar="FIRST:COUNT",
                   help="user ids to run each compilation as one of its own (needs CAP_SETUID and CAP_SETGID)")
    p.add_argument("--max-source", type=int, default=64 << 10, help="bytes of a source")
    p.add_argument("--cache", default="/var/cache/ymir-play")
    p.add_argument("--cache-mb", type=int, default=512)
    p.add_argument("--origin", action="append", default=[],
                   help="an origin whose pages may read the answers, when they are not served with the service (repeatable)")
    p.add_argument("--trust-proxy", action="append", default=[], metavar="ADDRESS",
                   help="a reverse proxy, whose X-Forwarded-For names the client (repeatable)")
    args = p.parse_args()

    uids = None
    if args.uids:
        first, count = (int(n) for n in args.uids.split(":"))
        uids = range(first, first + count)
    compiler = Compiler(args.brokkr, args.wasi_sdk, timeout=args.timeout, cpu=args.timeout * 2,
                        memory=args.memory << 20, uids=uids)
    gate = Gate(args.jobs, args.queue, wait=args.timeout * 2)
    Handler = handler(args, compiler, Buckets(args.rate, args.burst), gate,
                      Cache(args.cache, args.cache_mb << 20))
    if args.unix:
        Path(args.unix).unlink(missing_ok=True)
        server = UnixHTTPServer(args.unix, Handler)
        os.chmod(args.unix, 0o666)
    else:
        server = http.server.ThreadingHTTPServer((args.bind, args.port), Handler)
    server.daemon_threads = True
    print(f"ymir-play: listening on {args.unix or f'{args.bind}:{args.port}'}", file=sys.stderr)
    server.serve_forever()


if __name__ == "__main__":
    main()
