"""Compiles a single Ymir file to a WebAssembly program, for the Run buttons of the HTML book and its playground."""

import hashlib
import os
import re
import resource
import signal
import subprocess
import tempfile
from pathlib import Path

TRIPLE = "wasm32-wasip1"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
MODULE_RE = re.compile(r"^\s*in\s+((?:[A-Za-z_]\w*::)*([A-Za-z_]\w*))\s*;", re.M)


class Compiler:
    """A brokkr able to target wasm32-wasip1, and the wasi-sdk it compiles and links with."""

    def __init__(self, brokkr, wasi_sdk=None, timeout=30, cpu=60, output=64 << 20):
        self.brokkr = str(brokkr)
        sdk = wasi_sdk or os.environ.get("WASI_SDK_PATH")
        if not sdk:
            raise SystemExit("playground: no wasi-sdk, pass its path or set WASI_SDK_PATH")
        self.env = dict(os.environ, WASI_SDK_PATH=str(sdk))
        self.strip = Path(sdk) / "bin" / "llvm-strip"
        self.timeout, self.cpu, self.output = timeout, cpu, output
        r = subprocess.run([self.brokkr, "--version"], capture_output=True, text=True, env=self.env)
        self.version = r.stdout + r.stderr

    def key(self, source):
        """The name of what source compiles to, which changes with the compiler."""
        return hashlib.sha256((self.version + "\0" + source).encode()).hexdigest()[:24]

    def _limits(self):
        resource.setrlimit(resource.RLIMIT_CPU, (self.cpu, self.cpu))
        resource.setrlimit(resource.RLIMIT_FSIZE, (self.output, self.output))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    def compile(self, source):
        """Returns (True, the bytes of the program) or (False, the diagnostics, colored as brokkr prints them)."""
        m = MODULE_RE.search(source)
        name = m.group(2) if m else "main"
        with tempfile.TemporaryDirectory(prefix="ymir-play-") as work:
            (Path(work) / f"{name}.yr").write_text(source, encoding="utf-8")
            proc = subprocess.Popen([self.brokkr, "--target", TRIPLE, f"{name}.yr", "-o", "program.wasm"],
                                    cwd=work, env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, preexec_fn=self._limits, start_new_session=True)
            try:
                out, _ = proc.communicate(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
                return False, f"the compilation took more than {self.timeout} seconds\n"
            program = Path(work) / "program.wasm"
            if proc.returncode != 0 or not program.exists():
                text = out.decode("utf-8", "replace")
                if proc.returncode < 0:
                    text += f"\nthe compiler was killed by signal {-proc.returncode}\n"
                return False, text
            subprocess.run([str(self.strip), str(program)], check=True)
            return True, program.read_bytes()
