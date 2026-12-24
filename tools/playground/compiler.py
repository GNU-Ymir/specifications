"""Compiles a single Ymir file to a WebAssembly program, for the Run buttons of the HTML book and its playground.

A compilation runs in a child, `python3 compiler.py BROKKR STRIP NAME DIAGNOSTICS`, reading the source on its
standard input and writing `ok\\n` and the program, or `error\\n` and the diagnostics, on its output. Given a range
of user ids, each compilation runs as one of its own, which the files and processes of the others are closed to.
"""

import functools
import hashlib
import os
import re
import resource
import signal
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

TRIPLE = "wasm32-wasip1"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
MODULE_RE = re.compile(r"^\s*in\s+((?:[A-Za-z_]\w*::)*([A-Za-z_]\w*))\s*;", re.M)
KILL_ALL = "import os, signal\ntry:\n    os.kill(-1, signal.SIGKILL)\nexcept ProcessLookupError:\n    pass\n"


class Compiler:
    """A brokkr able to target wasm32-wasip1, and the wasi-sdk it compiles and links with."""

    def __init__(self, brokkr, wasi_sdk=None, timeout=30, cpu=60, output=64 << 20, memory=1536 << 20,
                 diagnostics=256 << 10, uids=None, processes=64):
        self.brokkr = str(brokkr)
        sdk = wasi_sdk or os.environ.get("WASI_SDK_PATH")
        if not sdk:
            raise SystemExit("playground: no wasi-sdk, pass its path or set WASI_SDK_PATH")
        self.env = dict(os.environ, WASI_SDK_PATH=str(sdk))
        self.strip = Path(sdk) / "bin" / "llvm-strip"
        self.timeout, self.cpu, self.output = timeout, cpu, output
        self.memory, self.diagnostics, self.processes = memory, diagnostics, processes
        self.uids, self.turn, self.lock = uids, 0, threading.Lock()
        r = subprocess.run([self.brokkr, "--version"], capture_output=True, text=True, env=self.env)
        self.version = r.stdout + r.stderr

    def key(self, source):
        """The name of what source compiles to, which changes with the compiler."""
        return hashlib.sha256((self.version + "\0" + source).encode()).hexdigest()[:24]

    def _limits(self, own_uid):
        resource.setrlimit(resource.RLIMIT_CPU, (self.cpu, self.cpu))
        resource.setrlimit(resource.RLIMIT_FSIZE, (self.output, self.output))
        resource.setrlimit(resource.RLIMIT_AS, (self.memory, self.memory))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if own_uid:
            resource.setrlimit(resource.RLIMIT_NPROC, (self.processes, self.processes))

    def _next_uid(self):
        with self.lock:
            uid = self.uids[self.turn % len(self.uids)]
            self.turn += 1
        return uid

    def _kill(self, proc, uid):
        """Kills the compilation of proc: every process of uid, or the process group of proc."""
        if uid is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            subprocess.run([sys.executable, "-c", KILL_ALL], user=uid, group=uid, extra_groups=[],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def compile(self, source):
        """Returns (True, the bytes of the program) or (False, the diagnostics, colored as brokkr prints them)."""
        m = MODULE_RE.search(source)
        name = m.group(2) if m else "main"
        uid = self._next_uid() if self.uids else None
        ids = {} if uid is None else {"user": uid, "group": uid, "extra_groups": []}
        if uid is not None:
            self._kill(None, uid)
        proc = subprocess.Popen([sys.executable, __file__, self.brokkr, str(self.strip), name, str(self.diagnostics)],
                                cwd="/", env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, preexec_fn=functools.partial(self._limits, uid is not None),
                                start_new_session=True, **ids)
        expired = threading.Event()

        def expire():
            expired.set()
            self._kill(proc, uid)

        timer = threading.Timer(self.timeout, expire)
        timer.start()
        with proc:
            try:
                proc.stdin.write(source.encode("utf-8"))
                proc.stdin.close()
            except BrokenPipeError:
                pass
            out = proc.stdout.read(self.output + 16)
            timer.cancel()
            self._kill(proc, uid)
        if expired.is_set():
            return False, f"the compilation took more than {self.timeout} seconds\n"
        head, _, body = out.partition(b"\n")
        if head == b"ok":
            return True, body
        if head == b"error":
            return False, body.decode("utf-8", "replace")
        return False, f"the compilation failed (status {proc.returncode})\n"


def build(brokkr, strip, name, diagnostics):
    """The child of a compilation: compiles its standard input as NAME.yr, and writes what it gives."""
    source = sys.stdin.buffer.read()
    with tempfile.TemporaryDirectory(prefix="ymir-play-") as work:
        work = Path(work)
        (work / f"{name}.yr").write_bytes(source)
        with open(work / "log", "wb") as log:
            r = subprocess.run([brokkr, "--target", TRIPLE, f"{name}.yr", "-o", "program.wasm"], cwd=work,
                               stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        program = work / "program.wasm"
        if r.returncode == 0 and program.exists():
            subprocess.run([strip, str(program)], check=True)
            sys.stdout.buffer.write(b"ok\n" + program.read_bytes())
            return
        with open(work / "log", "rb") as f:
            head = f.read(diagnostics + 1)
        text = head[:diagnostics].decode("utf-8", "replace")
        if len(head) > diagnostics:
            text += f"\n[the diagnostics are cut at {diagnostics >> 10} KiB]\n"
        if r.returncode < 0:
            text += f"\nthe compiler was killed by signal {-r.returncode}\n"
        sys.stdout.buffer.write(b"error\n" + text.encode("utf-8"))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
