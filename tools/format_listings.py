#!/usr/bin/env python3
"""Formats the Ymir sources of the book with `ymirfmt`: the programs of
`examples/` and the inline listings of the chapters.

A listing that is a fragment is formatted inside a function, and the LaTeX
escapes of a listing are put back around the code they decorate. The listings of
`chapters/appendix/codes/` are generated and left alone, as are the ones with a
`%% format: skip` line above them, and the sources that declare or call a macro,
whose rules `ymirfmt` does not indent.

Usage:
    tools/format_listings.py [--check]

With --check, writes nothing and exits with 1 when a source is not formatted.
"""

import argparse
import difflib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GENERATED = ROOT / "chapters" / "appendix" / "codes"
WIDTH = 80  # what a listing of the PDF holds without wrapping
INDENT = 4
STYLES = {"coloredverbatim", "coloredverbatimError", "coloredverbatimCorrect"}

LISTING_RE = re.compile(
    r"(?P<above>(?:^%%[^\n]*\n)*)(?P<begin>^[ \t]*\\begin\{lstlisting\}(?:\[(?P<opts>(?:[^\]\[{]|\{(?:[^{}]|\{[^{}]*\})*\})*)\])?[^\n]*\n)"
    r"(?P<body>.*?)(?=[ \t]*\\end\{lstlisting\})", re.S | re.M)
WRAP_RE = re.compile(r"(\\\w+\{)(.*)(\})", re.S)
TOKEN_RE = re.compile(r"\w+|\S")
MACRO_RE = re.compile(r"^\s*(?:pub\s+)?macro\s+\w+\s*\{|\w#[\[({]", re.M)
MASK = "\ue000"


class FormatError(Exception):
    pass


def ymirfmt(source, width=WIDTH):
    r = subprocess.run(["ymirfmt", "--width", str(width)], input=source,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise FormatError(r.stderr.strip())
    return r.stdout


def format_code(code):
    """Formats a file, or a fragment of the body of a function."""
    try:
        return ymirfmt(code)
    except FormatError:
        out = ymirfmt("fn main() {\n" + code.rstrip("\n") + "\n}\n", WIDTH + INDENT)
    lines = out.rstrip("\n").split("\n")[1:-1]
    return "".join(re.sub(rf"^ {{{INDENT}}}", "", l) + "\n" for l in lines)


def unescape(text):
    return re.sub(r"\\([{}%_&#$])", r"\1", text)


def split_escapes(body, char):
    """Returns the code of a listing, and its escapes as (start, end, source) over that code."""
    code, escapes, pos = "", [], 0
    for m in re.finditer(rf"{re.escape(char)}(.*?){re.escape(char)}", body):
        code += body[pos:m.start()]
        before, after = body[m.start() - 1:m.start()], body[m.end():m.end() + 1]
        wrap = WRAP_RE.fullmatch(m.group(1))
        if before == after == "'":
            text = "?"
        elif before == after == '"' or not wrap:
            text = "x" if before == after == '"' else ""
        else:
            text = unescape(wrap.group(2))
            if "\\" in re.sub(r"\\n", "", text):
                raise FormatError(f"nested escape {m.group(0)}")
        escapes.append((len(code), len(code) + len(text), m.group(0)))
        code += text
        pos = m.end()
    return code + body[pos:], escapes


def tokens(code):
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(code)]


def align(old, new):
    """Maps the index of each token of old to the index of the same token in new."""
    a, b = [t[0] for t in old], [t[0] for t in new]
    return {i + k: j + k
            for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
            for k in range(n)}


def restore_escapes(code, escapes, out, char):
    """Puts the escapes of code around the same tokens in out, the formatted code."""
    old, new = tokens(code), tokens(out)
    where = align(old, new)
    edits = []
    for start, end, source in escapes:
        inside = [i for i, t in enumerate(old) if t[1] < end and t[2] > start]
        if not inside:
            raise FormatError(f"escape without code {source}")
        first, last = where.get(inside[0]), where.get(inside[-1])
        if first is None or last is None:
            raise FormatError(f"lost escape {source}")
        lo = new[first][1] + (start - old[inside[0]][1] if start > old[inside[0]][1] else 0)
        hi = new[last][2] - (old[inside[-1]][2] - end if end < old[inside[-1]][2] else 0)
        text = out[lo:hi]
        if text != code[start:end].strip():
            if "\n" in text:
                raise FormatError(f"escape over several lines {source}")
            macro = WRAP_RE.fullmatch(source[1:-1])
            body = re.sub(r"[{}%_&#$]", r"\\\g<0>", text)
            source = f"{char}{macro.group(1)}{body}{macro.group(3)}{char}"
        edits.append((lo, hi, source))
    for lo, hi, source in sorted(edits, reverse=True):
        out = out[:lo] + source + out[hi:]
    return out


def format_listing(body, opts):
    m = re.search(r"escapechar=([^\s,\]])", opts)
    if not m or m.group(1) not in body:
        return format_code(body)
    code, escapes = split_escapes(body, m.group(1))
    return restore_escapes(code, escapes, format_code(code), m.group(1))


def format_chapter(path, text):
    """Returns text with its listings formatted, the changed ones as (line, old, new), and the
    ones that could not be formatted as (line, error)."""
    changes, errors = [], []

    def replace(m):
        opts, body = m.group("opts") or "", m.group("body")
        style = re.search(r"style=(\w+)", opts)
        if not style or style.group(1) not in STYLES or "%% format: skip" in m.group("above") \
                or MACRO_RE.search(body):
            return m.group(0)
        line = text.count("\n", 0, m.start("begin")) + 1
        try:
            new = format_listing(body, opts)
        except FormatError as e:
            errors.append((line, str(e)))
            return m.group(0)
        if new != body:
            changes.append((line, body, new))
        return m.group("above") + m.group("begin") + new
    return LISTING_RE.sub(replace, text), changes, errors


def chapters():
    return [p for p in sorted((ROOT / "chapters").rglob("*.tex")) if GENERATED not in p.parents]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--check", action="store_true", help="write nothing, fail if a source is not formatted")
    args = p.parse_args()

    changed = failed = 0
    for path in sorted((ROOT / "examples").rglob("*.yr")) + chapters():
        rel, text = path.relative_to(ROOT), path.read_text()
        if path.suffix == ".yr":
            new = text if MACRO_RE.search(text) else ymirfmt(text)
            where = [str(rel)] if new != text else []
        else:
            new, changes, errors = format_chapter(path, text)
            where = [f"{rel}:{line}" for line, _, _ in changes]
            for line, error in errors:
                print(f"{rel}:{line}: {error}", file=sys.stderr)
            failed += len(errors)
        changed += len(where)
        if args.check:
            for w in where:
                print(f"{w}: not formatted")
        elif new != text:
            path.write_text(new)
    print(f"{changed} {'to format' if args.check else 'formatted'}, {failed} that cannot be")
    return 1 if failed or (args.check and changed) else 0


if __name__ == "__main__":
    sys.exit(main())
