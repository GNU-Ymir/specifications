#!/usr/bin/env python3
"""Builds the playground of play.ymir-lang.org into a directory: the page, the editor and the runner it shares with
the Run buttons of the book, the keywords the editor highlights, and the programs of its menu of examples, taken
from examples/, or from tools/playground/examples/ for a program written for the playground."""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HTML = ROOT / "tools" / "html"

HELLO = 'use std::io;\n\nfn main() {\n  println("Hello, world!");\n}\n'
EXAMPLES = [
    ("Hello, world", None),
    ("Generators", "examples/generators/countdown.yr"),
    ("Async", "tools/playground/examples/brew.yr"),
    ("Async, gather", "tools/playground/examples/breakfast.yr"),
    ("Templates", "tools/playground/examples/templates.yr"),
    ("Classes", "examples/classes/shapes.yr"),
    ("Exceptions", "examples/exceptions/halves.yr"),
    ("Options", "tools/playground/examples/options.yr"),
    ("Pattern matching", "examples/patterns/email.yr"),
    ("Comprehensions", "examples/comprehensions/words.yr"),
    ("Enumerations", "examples/enums/suits.yr"),
    ("Records", "examples/records/walk.yr"),
]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("out", help="the directory to write, replaced")
    out = Path(p.parse_args().out).resolve()

    sys.path.insert(0, str(HTML))
    from export_html import keyword_table

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in ("playground.js", "playground.css", "theme.js"):
        shutil.copy(HERE / "page" / f, out / f)
    for f in ("play-core.js", "play-worker.js", "wasi.js"):
        shutil.copy(HTML / f, out / f)
    shutil.copy(ROOT / "icons" / "ymir.svg", out / "favicon.svg")
    (out / "syntax.json").write_text(json.dumps(keyword_table("ymir")))
    examples = [{"title": title, "source": (ROOT / path).read_text() if path else HELLO}
                for title, path in EXAMPLES]
    (out / "examples.json").write_text(json.dumps(examples, ensure_ascii=False))

    assets = hashlib.sha256(b"".join(f.read_bytes() for f in sorted(out.iterdir()))
                            + (HERE / "page" / "index.html").read_bytes()).hexdigest()[:10]
    (out / "index.html").write_text((HERE / "page" / "index.html").read_text().replace("$assets$", assets))
    print(f"build_page: the playground written to {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
