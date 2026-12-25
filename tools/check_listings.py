#!/usr/bin/env python3
"""Compile-check every Ymir listing in the book against a reference compiler.

Extracts each `lstlisting` written in a Ymir style, reconstructs a compilable
translation unit around it, and compiles it with `brokkr -c`; a file of `examples/`
is a whole program, and is linked too.  The unit tests of a listing are compiled
as well.  Listings are a mix of
top-level declarations and loose "inside main" statements, so the extractor
splits them and synthesises a `main` when needed.

A listing in `style=coloredverbatimError` must FAIL to compile: it is a
deliberate error demo, and the style is what badges it "Invalid Ymir" in the
PDF.  A `\\lstinputlisting` reads its body from a file of `examples/`, the
programs distributed with the book; an example file that no listing shows is
compiled as is.  A directory of `examples/` holding a `gyllir.toml` is a Gyllir
project: it is built and its tests compiled with `gyllir`, and a listing showing
one of its files passes when the project does.  A dependency named after a
sibling project of `examples/` is taken from a local copy of it.  Listings can
also be annotated in the .tex source, on the line
*before* `\\begin{lstlisting}`:

    %% check: error    -- must FAIL to compile (deliberate error demo)
    %% check: skip     -- narrative fragment, not compilable standalone

Usage:
    tools/check_listings.py [--compiler PATH] [--verbose] [--only SUBSTR]

Exit status is non-zero if any listing's outcome differs from what was expected.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

BOOK_ROOT = Path(__file__).resolve().parent.parent
# The installed `brokkr` (1.18) is the compiler the book documents.
DEFAULT_COMPILER = shutil.which("brokkr") or "brokkr"

# Styles whose bodies are Ymir source.  `lyilVerb`/`myilVerb` hold YIL, the
# compiler's intermediate language, and `bashVerb` holds shell transcripts.
YMIR_STYLES = {"coloredverbatim", "coloredverbatimError", "coloredverbatimCorrect"}

LISTING_RE = re.compile(
    r"\\begin\{lstlisting\}(?:\[(?P<opts>[^\]]*)\])?\n(?P<body>.*?)\\end\{lstlisting\}",
    re.DOTALL,
)
INPUT_RE = re.compile(
    r"\\lstinputlisting(?:\[(?P<opts>[^\]]*)\])?\{(?P<path>[^{}]+)\}"
)
EXAMPLES_DIR = BOOK_ROOT / "examples"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Tokens that can start a top-level declaration.
DECL_START = re.compile(
    r"^\s*(?:@\w+\s+)*"
    r"(?:pub|prv|prot)?\s*"
    r"(?:fn|class|record|entity|enum|trait|tag|mod|macro|def|static|lazy|extern|use|in|import|__test|__mock|aka)\b"
    r"|^\s*impl\b.*\bfor\b"
)
# An attribute may sit alone on the line above the declaration it applies to.
ATTR_ONLY = re.compile(r"^\s*@\w+\s*(?:\(.*\)\s*)?$")


def strip_escapes(body, opts):
    """Remove the LaTeX escapes that the listing's `escapechar` permits.

    Most listings escape with `@`; one that shows a parameter declared `@name`
    escapes with another character, such as `|`.
    """
    m = re.search(r"escapechar=([^\s,\]])", opts)
    if not m:
        return body
    e = re.escape(m.group(1))
    # An escape between single quotes *is* the character -- it stands in for one
    # the mono font cannot draw (see BOOK_AUDIT.md ss 1.3).  Substitute a
    # placeholder before anything else, so it does not get unwrapped into the
    # LaTeX macro's argument or deleted outright, leaving `''`.
    body = re.sub(rf"(?<='){e}.*?{e}(?=')", "?", body)
    # Between double quotes the escape holds the text of a string literal, set
    # in a font the listing cannot use (`"@\korean{... 안녕하세요}@"`).  Keep
    # the text: listings assert on its length.
    body = re.sub(rf'(?<="){e}(.*?){e}(?=")', lambda m: latex_text(m.group(1)), body)
    # Elsewhere, highlighting wrappers such as @\hb{a}@ merely decorate real
    # code: keep the argument.  Braces and TeX specials inside it are escaped
    # (@\hb{if c \{ 1 \}}@), so unescape them rather than drop the argument.
    body = re.sub(
        rf"{e}\\\w+\{{((?:[^{{}}\\]|\\[{{}}%_&#$])*)\}}{e}",
        lambda m: re.sub(r"\\([{}%_&#$])", r"\1", m.group(1)),
        body,
    )
    body = re.sub(rf"{e}[^\n]*?{e}", "", body)
    return body


def latex_text(escape):
    """The text a LaTeX escape typesets, without its macros and braces."""
    escape = re.sub(r"\\color\{[^{}]*\}", "", escape)
    escape = re.sub(r"\\\w+", "", escape)
    return escape.replace("{", "").replace("}", "").strip()


def parse_opts(opts):
    style = None
    m = re.search(r"style=(\w+)", opts or "")
    if m:
        style = m.group(1)
    return style


def extract(paths):
    """Yield (file, line, opts, body, directive, source) for every Ymir listing.

    The body of a `\\lstinputlisting` is the file it names, or None when that
    file does not exist; `source` is that file, None for an inline listing.
    """
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        found = [(m, None) for m in LISTING_RE.finditer(text)]
        found += [(m, m.group("path")) for m in INPUT_RE.finditer(text)]
        for m, source in sorted(found, key=lambda f: f[0].start()):
            opts = m.group("opts") or ""
            if parse_opts(opts) not in YMIR_STYLES:
                continue
            line = text[: m.start()].count("\n") + 1
            # Look for a `%% check: ...` directive immediately above.
            directive = None
            prev_start = text.rfind("\n", 0, m.start() - 1)
            prev_line = text[prev_start + 1 : m.start()].strip()
            d = re.match(r"%%\s*check:\s*(\w+)", prev_line)
            if d:
                directive = d.group(1)
            if source is None:
                body = strip_escapes(m.group("body"), opts)
            else:
                source = BOOK_ROOT / source
                body = source.read_text(encoding="utf-8") if source.is_file() else None
            yield path, line, opts, body, directive, source


def project_of(file):
    """The Gyllir project of `examples/` holding `file`, or None."""
    for parent in Path(file).resolve().parents:
        if parent == EXAMPLES_DIR or EXAMPLES_DIR not in parent.parents:
            return None
        if (parent / "gyllir.toml").exists():
            return parent
    return None


COMPILER_TABLE_RE = re.compile(r'^\[compiler\]\n(?:[^\[\n].*\n?|\n)*', re.M)


def copy_project(compiler, project, dest):
    """Copy a Gyllir project to `dest`, its manifest building it with `compiler`."""
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(project, dest, ignore=shutil.ignore_patterns(".target", ".deps", "*.test", "gyllir.lock"))
    toml = dest / "gyllir.toml"
    text = COMPILER_TABLE_RE.sub("", toml.read_text()).rstrip("\n")
    toml.write_text(f'{text}\n\n[compiler]\nbin = "{compiler}"\n')
    return toml


def override_sibling_dependencies(compiler, project, copy, workdir):
    """Take each dependency named after a sibling project of `examples/` from a local
    git checkout of it, through a `gyllir.toml.override` in `copy`."""
    deps = tomllib.loads((project / "gyllir.toml").read_text()).get("dependencies", {})
    override = ""
    for name in deps:
        sibling = project.parent / name
        if not (sibling / "gyllir.toml").exists():
            continue
        dest = Path(workdir) / "deps" / project.name / name
        copy_project(compiler, sibling, dest)
        git = ["git", "-c", "user.name=check", "-c", "user.email=check@localhost", "-c", "commit.gpgSign=false"]
        for cmd in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "example"]):
            subprocess.run([*git, *cmd], cwd=dest, check=True, capture_output=True)
        override += f'[dependencies.{name}]\nversion = "*"\nurl = {{ local = "{dest}" }}\n\n'
    if override:
        (copy / "gyllir.toml.override").write_text(override)


def build_project(compiler, project, workdir):
    """Build a Gyllir project with `compiler`, and compile its tests if it has any."""
    copy = Path(workdir) / "projects" / project.name
    copy_project(compiler, project, copy)
    override_sibling_dependencies(compiler, project, copy, workdir)
    out = ""
    cmds = [["build"]] + ([["test", "--dry"]] if (copy / "test").is_dir() else [])
    for cmd in cmds:
        proc = subprocess.run(["gyllir", *cmd], cwd=copy, capture_output=True, text=True, timeout=600)
        out += ANSI_RE.sub("", proc.stdout + proc.stderr)
        if proc.returncode != 0:
            return proc.returncode, out
    return 0, out


def input_files(paths):
    """The files named by a `\\lstinputlisting` in any of `paths`."""
    files = set()
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        files.update((BOOK_ROOT / m.group("path")).resolve() for m in INPUT_RE.finditer(text))
    return files


def split_decls(body):
    """Split a listing body into (top-level declarations, main-body statements).

    A line that starts a declaration opens a region that runs until its brace
    depth returns to zero (or, for a bodiless prototype, until the `;`).
    """
    decls, stmts = [], []
    depth = 0
    in_decl = False
    for raw in body.split("\n"):
        line = raw
        if not in_decl and depth == 0 and (DECL_START.match(line) or ATTR_ONLY.match(line)):
            in_decl = True
        target = decls if in_decl else stmts
        target.append(line)
        code = re.sub(r"//.*", "", line).rstrip()
        depth += code.count("{") + code.count("(") - code.count("}") - code.count(")")
        if in_decl and depth <= 0 and code.endswith(("}", ";")):
            in_decl = False
            depth = 0
    return "\n".join(decls), "\n".join(stmts)


MODULE_RE = re.compile(r"^\s*(?:in|mod)\s+([\w:]+)\s*;", re.M)
MAIN_RE = re.compile(r"^\s*(?:pub\s+)?fn\s+main\b", re.M)


def module_name(body):
    """A listing declaring `in foo;` must live in a file literally named foo.yr."""
    m = MODULE_RE.search(body)
    return m.group(1).split("::")[-1] if m else None


# The harness imports std::io for the many listings that call `println` without
# importing it.  The compiler rejects a `use` that resolves nothing (E3038), so
# when it reports that very line, the unit is rebuilt without it.
IO_HEADER = "use ::std::io;\n"
IO_IMPORTED_RE = re.compile(r"^\s*use\s+(?:::)?std::(?:io\s*;|\{[^}]*\bio\b)", re.M)
UNUSED_HEADER_RE = re.compile(
    r"no symbol is resolved through the use of (?:::)?std::io\s*\n\s*--> \S+:\(1,"
)


def build_unit(body, throws=(), io=True):
    # A listing that writes its own `main` is already a whole translation unit;
    # splitting it would only risk synthesising a second, colliding one.
    if MAIN_RE.search(body):
        decls, stmts = body, ""
    else:
        decls, stmts = split_decls(body)
    # `in`/`mod` must precede everything, so no `use` may be prepended there.
    header = IO_HEADER if io and not MODULE_RE.search(body) and not IO_IMPORTED_RE.search(body) else ""
    unit = header + decls
    if stmts.strip():
        sig = "fn main ()"
        if throws:
            sig += "\n  throws " + ", ".join(sorted(throws))
        unit += "\n" + sig + " {\n" + stmts + "\n}\n"
    # A `//` comment on the last line is reported as an unterminated comment
    # block when the file does not end with a newline.
    return unit if unit.endswith("\n") else unit + "\n"


# `main` must declare every exception its body can propagate, but declaring one
# that cannot actually be thrown is itself an error -- so the set is discovered
# by compiling once and reading it back off the diagnostic.
UNDECLARED_THROW_RE = re.compile(
    r"might throw an exception of type (?:mut &\(mut )?([\w:]+)"
)

# Failure classes that reflect a compiler policy the book predates, rather than
# a defect in the listing.  Tracked separately so the totals stay honest.
CLASSES = [
    # The installed standard library can be older than the reference compiler,
    # in which case importing it fails for reasons that have nothing to do with
    # the book.  Checked first so it never masquerades as a listing defect.
    ("stale-stdlib", re.compile(r"/usr/include/ymir/")),
    ("unused", re.compile(r"the symbol \w+ was declared but never used")),
    # A `use` the listing itself writes but resolves nothing through (E3038).
    ("unused-use", re.compile(r"no symbol is resolved through the use of")),
    ("const-assert", re.compile(r"useless runtime assertion")),
    ("undefined-symbol", re.compile(r"undefined symbol")),
    ("shadowing", re.compile(r"declaration of \w+ shadows another declaration")),
]


# A listing whose code is deliberately wrong carries `style=coloredverbatimError',
# which is also what puts the "Invalid Ymir" badge on it in the PDF.  The book
# used to mark error demos with `// error` comments and "Invalid" captions; every
# one now carries the style, and matching the old spellings only misread a valid
# listing whose comment mentions an "error option value" (BOOK_AUDIT.md ss 2.3).
ERROR_STYLE = "coloredverbatimError"


def settle(compile, body):
    """Compiles the translation unit of a listing body with `compile` (a unit to (status, output)), rebuilt
    without the harness's `use std::io` or with the exceptions main has to declare when the output asks for it.
    Returns the status, the output and the unit of the last compilation."""
    unit = build_unit(body)
    code, out = compile(unit)

    # Retry without the harness's own `use std::io`, if it is unused.
    io = not UNUSED_HEADER_RE.search(out)
    if code != 0 and not io:
        unit = build_unit(body, io=io)
        code, out = compile(unit)

    # Retry with the exceptions the first pass reported as undeclared.
    throws = set(UNDECLARED_THROW_RE.findall(out))
    if code != 0 and throws:
        unit = build_unit(body, throws, io)
        code, out = compile(unit)

    # A type reported through a private module (std::fs::fs_error::FsError)
    # is declared by the name its parent module re-exports.
    if code != 0 and throws and "is private in this context" in out:
        throws = {t.rsplit("::", 1)[-1] for t in throws}
        unit = build_unit(body, throws, io)
        code, out = compile(unit)

    # The unused `use std::io` may only be reported once main declares its throws.
    if code != 0 and io and UNUSED_HEADER_RE.search(out):
        unit = build_unit(body, throws, False)
        code, out = compile(unit)
    return code, out, unit


def expects_error(body, opts, directive):
    return directive == "error" or parse_opts(opts) == ERROR_STYLE


def classify(out):
    for name, rx in CLASSES:
        if rx.search(out):
            return name
    return "other"


# The compiler only validates the unit tests and the mocks under `--funittest`.
UNITTEST_RE = re.compile(r"^\s*__(?:test|mock)\b", re.M)


def run(compiler, source, workdir, modname, link=False):
    """Compile `source` to an object file, or to an executable when `link`, and its
    unit tests if it has any."""
    path = Path(workdir) / f"{modname}.yr"
    path.write_text(source, encoding="utf-8")
    output = ["-o", modname] if link else ["-c", "-o", f"{modname}.o"]
    for flags in ([], ["--funittest"]) if UNITTEST_RE.search(source) else ([],):
        proc = subprocess.run(
            [compiler, *flags, *output, path.name],
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if proc.returncode != 0:
            break
    return proc.returncode, ANSI_RE.sub("", proc.stdout + proc.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--compiler", default=os.environ.get("BROKKR", DEFAULT_COMPILER))
    ap.add_argument("--verbose", "-v", action="store_true", help="show compiler output for each unexpected result")
    ap.add_argument("--only", help="only check listings whose file path contains this substring")
    ap.add_argument("--dump", metavar="FILE:LINE", help="print the reconstructed unit for one listing and exit")
    args = ap.parse_args()

    if not Path(args.compiler).exists() and not shutil.which(args.compiler):
        sys.exit(f"compiler not found: {args.compiler}\nset --compiler or $BROKKR")

    paths = sorted((BOOK_ROOT / "chapters").rglob("*.tex"))
    if args.only:
        paths = [p for p in paths if args.only in str(p)]

    if args.dump:
        want_file, want_line = args.dump.rsplit(":", 1)
        for path, line, opts, body, directive, _ in extract(paths):
            if want_file in str(path) and line == int(want_line):
                print(build_unit(body))
                return 0
        sys.exit(f"no listing at {args.dump}")

    ok = failed = skipped = xfail_ok = xfail_bad = 0
    problems = []

    projects = {}

    with tempfile.TemporaryDirectory() as workdir:
        def project_result(project):
            if project not in projects:
                projects[project] = build_project(args.compiler, project, workdir)
            return projects[project]

        for n, (path, line, opts, body, directive, source) in enumerate(extract(paths)):
            rel = path.relative_to(BOOK_ROOT)
            if directive == "skip":
                skipped += 1
                continue
            if body is None:
                failed += 1
                problems.append((rel, line, "input file not found", "missing-file", ""))
                continue
            expect_error = expects_error(body, opts, directive)
            project = project_of(BOOK_ROOT / source) if source else None
            if project:
                code, out = project_result(project)
                if code == 0:
                    ok += 1
                else:
                    failed += 1
                    problems.append((rel, line, f"project {project.name} failed to build", classify(out), out))
                continue
            modname = module_name(body) or f"lst{n:04d}"
            link = source is not None
            code, out, _ = settle(lambda unit: run(args.compiler, unit, workdir, modname, link), body)

            if expect_error:
                if code != 0:
                    xfail_ok += 1
                else:
                    xfail_bad += 1
                    problems.append((rel, line, "expected a compile error, but it compiled", "other", ""))
            else:
                if code == 0:
                    ok += 1
                else:
                    failed += 1
                    problems.append((rel, line, "failed to compile", classify(out), out))

        # Example files the book does not show are compiled under their own
        # name, which is also their module name.
        extra = 0
        if not args.only:
            shown = input_files(sorted((BOOK_ROOT / "chapters").rglob("*.tex")))
            for file in sorted(EXAMPLES_DIR.rglob("*.yr")):
                if file.resolve() in shown:
                    continue
                project = project_of(file)
                if project:
                    if project not in projects:
                        extra += 1
                        code, out = project_result(project)
                        if code != 0:
                            failed += 1
                            problems.append((project.relative_to(BOOK_ROOT), 1, "project failed to build", classify(out), out))
                    continue
                extra += 1
                code, out = run(args.compiler, file.read_text(encoding="utf-8"), workdir, file.stem, link=True)
                if code != 0:
                    failed += 1
                    problems.append((file.relative_to(BOOK_ROOT), 1, "failed to compile", classify(out), out))

    counts = {}
    for rel, line, what, kind, out in problems:
        counts[kind] = counts.get(kind, 0) + 1
        print(f"{rel}:{line}: {what} [{kind}]")
        if args.verbose and out:
            print("\n".join("    " + l for l in out.strip().split("\n")[:24]))
            print()

    print(
        f"\n{ok}/{ok + failed} plain listings compile; "
        f"{xfail_ok}/{xfail_ok + xfail_bad} error demos fail as intended; "
        f"{skipped} skipped."
    )
    if extra:
        print(f"{extra} example files not shown in the book were compiled too.")
    if counts:
        print("failures by cause:")
        for kind, c in sorted(counts.items(), key=lambda kv: -kv[1]):
            print(f"  {c:4d}  {kind}")
    return 1 if (failed or xfail_bad) else 0


if __name__ == "__main__":
    sys.exit(main())
