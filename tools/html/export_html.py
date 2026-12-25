#!/usr/bin/env python3
"""Exports the book to a static website, one page per chapter.

The sources are flattened and rewritten into the LaTeX subset pandoc reads:
headings, captions and references get the numbers of the PDF, listings and
inline code are highlighted here, and the TikZ figures are rendered to SVG with
the book's own preamble. Pandoc then splits the result into pages, and
filter.lua puts the highlighted blocks back in place.
"""

import argparse
import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FAVICON = ROOT / "icons" / "ymir.svg"
PLAY_ASSETS = ("play.js", "play-core.js", "play-worker.js", "wasi.js")

YMIR_KEYWORDS = {
    1: """assert async atomic await break catch class const continue cte def dg
          else ensures entity enum exit extern failure fn for future if impl in inline invariant is
          lazy let loop macro match mod of over panic prot prv pub record ref
          requires return self spawn static success super tag template throw throws trait try
          typeid typeinfo typeof union unsafe use while with yield __dtor
          __mock __pragma __test""",
    2: """bool c8 c16 c32 f32 f64 f80 fsize i8 i16 i32 i64 isize u8 u16 u32 u64
          usize true false Ok Err""",
    3: "alias cast copy dcopy dmut expand move mut none null",
}
C_KEYWORDS = {
    1: """auto break case const continue default do else enum extern for goto if
          inline register restrict return sizeof static struct switch typedef
          union volatile while""",
    2: "char double float int long short signed unsigned void",
}
TOML_KEYWORDS = {
    1: "dependencies std targets",
    2: "authors compiler description libraries license name type url version",
}
KEYWORD_CLASS = {1: "kw", 2: "ty", 3: "mem"}

# style: (badge, css class, language, line numbers)
STYLES = {
    "coloredverbatim": ("Ymir", "ymir", "ymir", True),
    "coloredverbatimCorrect": ("Ymir", "ymir", "ymir", True),
    "coloredverbatimError": ("Invalid Ymir", "error", "ymir", True),
    "cVerb": ("C", "c", "c", True),
    "myilVerb": ("M-YIL", "myil", "ymir", True),
    "lyilVerb": ("L-YIL", "lyil", "ymir", True),
    "bashVerb": ("Terminal", "shell", None, False),
    "tomlVerb": ("TOML", "toml", "toml", False),
    "grammarVerb": ("Grammar", "grammar", "grammar", False),
}

SWATCHES = {"background!40": "ymir", "teal!10": "myil", "olive!10": "lyil",
            "gray!10": "shell", "orange!5": "toml", "PigBlue!5": "grammar"}

CALLOUTS = {
    "notebox": "note", "tipbox": "tip", "cautionbox": "caution",
    "warningbox": "warning", "importantbox": "important",
}
HEADING_LEVELS = {
    "part": "section", "chapter": "subsection", "section": "subsubsection",
    "subsection": "paragraph", "subsubsection": "subparagraph",
}
LATEX_SPECIALS = {"_": "_", "&": "&", "#": "#", "$": "$", "%": "%", "{": "{",
                  "}": "}", "~": "~", "^": "^", " ": " ", "\\": "\n"}
MATH_SYMBOLS = {"pi": "π", "Omega": "Ω", "mu": "μ", "langle": "⟨",
                "rangle": "⟩", "ldots": "…", "dots": "…"}

# Defined for pandoc only; it expands them itself.
PANDOC_MACROS = r"""
\newcommand{\top}{⊤}
\newcommand{\bot}{⊥}
\newcommand{\errhole}{<...>}
\newcommand{\errmsg}[3][Error]{\texttt{#1 [#2] #3}}
\newcommand{\mtilde}{\textasciitilde{}}
\newcommand{\mtildeascii}{\textasciitilde{}}
\newcommand{\ymirth}[1]{\textbf{#1}}
\newcommand{\ymirtablerule}{\midrule}
\newcommand{\lstbox}[1]{#1}
\newcommand{\hb}[1]{#1}
\newcommand{\hcb}[1]{#1}
\newcommand{\korean}[1]{#1}
\newcommand{\japan}[1]{#1}
\newcommand{\ymirsectionbreak}{}
\newcommand{\ymirneed}[1]{}
\newcommand{\forceevenpage}{}
\newcommand{\ymirthumbtabs}{}
\newcommand{\ymirtitlepage}{}
\newcommand{\toolicon}[1]{\includegraphics[height=4em]{icons/#1.svg}}
\newcommand{\dominitoc}{}
\newcommand{\dominilof}{}
\newcommand{\dominilot}{}
\newcommand{\textSFi}{┌}\newcommand{\textSFii}{└}\newcommand{\textSFiii}{┐}
\newcommand{\textSFiv}{┘}\newcommand{\textSFv}{┼}\newcommand{\textSFvi}{┬}
\newcommand{\textSFvii}{┴}\newcommand{\textSFviii}{├}\newcommand{\textSFix}{┤}
\newcommand{\textSFx}{─}\newcommand{\textSFxi}{│}
"""


def warn(msg):
    print(f"export_html: {msg}", file=sys.stderr)


def roman(n):
    out = ""
    for value, digits in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out += digits
            n -= value
    return out


def read_group(text, i, open_="{", close="}"):
    """Returns the content of the group opening at text[i], and the index after it.
    A bracket group ends at the first `]` outside braces."""
    assert text[i] == open_, text[i:i + 40]
    braces, j = 0, i + (open_ == "[")
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            braces += 1
        elif c == "}":
            braces -= 1
            if braces == 0 and open_ == "{":
                return text[i + 1:j], j + 1
        elif c == close and braces == 0:
            return text[i + 1:j], j + 1
        j += 1
    raise ValueError(f"unbalanced group: {text[i:i + 80]!r}")


def anchor(label):
    """A label as an HTML id; a colon in a file name or URL is avoided."""
    return label.replace(":", "-")


def skip_spaces(text, i):
    while i < len(text) and text[i] in " \t":
        i += 1
    return i


def parse_options(opts):
    """Splits `key=value, ...` at depth 0; one level of braces around a value is dropped."""
    out, depth, cur = {}, 0, ""
    for c in opts + ",":
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        if c == "," and depth == 0:
            if "=" in cur:
                k, v = cur.split("=", 1)
                v = v.strip()
                if v.startswith("{") and v.endswith("}"):
                    v = v[1:-1]
                out[k.strip()] = v
            elif cur.strip():
                out[cur.strip()] = ""
            cur = ""
        else:
            cur += c
    return out


def emoji_table():
    path = subprocess.run(["kpsewhich", "emoji-table.def"], capture_output=True,
                          text=True).stdout.strip()
    table = {}
    if path:
        for m in re.finditer(r"\{\^\^\^\^\^\^([0-9a-f]+)\} \{([^}]*)\}",
                             Path(path).read_text()):
            table[m.group(2)] = chr(int(m.group(1), 16))
    return table


EMOJI = {}


# ---------------------------------------------------------------------------
# Flattening

CHECK_RE = re.compile(r"^\s*%%\s*check:\s*(\w+)")


def strip_comments(text, checks=False):
    """Drops TeX comments outside verbatim environments; a comment line goes whole. With checks, the
    `%% check: X` line before a listing becomes a YMIRCHECKX marker, which extract_listings takes."""
    out, verb = [], None
    for line in text.split("\n"):
        if verb:
            out.append(line)
            if f"\\end{{{verb}}}" in line:
                verb = None
            continue
        d = CHECK_RE.match(line) if checks else None
        if d:
            out.append(f"YMIRCHECK{d.group(1)}")
            continue
        c = re.search(r"(?<!\\)%", line)
        b = re.search(r"\\begin\{(lstlisting|verbatim)\}", line)
        if b and (c is None or b.start() < c.start()):
            out.append(line)
            if f"\\end{{{b.group(1)}}}" not in line[b.end():]:
                verb = b.group(1)
            continue
        if c is None:
            out.append(line)
        elif line[:c.start()].strip():
            out.append(line[:c.start()])
    return "\n".join(out)


VERBATIM_RE = re.compile(r"\\begin\{(lstlisting|verbatim)\}.*?\\end\{\1\}", re.S)


def outside_verbatim(text, fn):
    """Applies fn to the parts of text outside lstlisting and verbatim environments."""
    out, pos = [], 0
    for m in VERBATIM_RE.finditer(text):
        out.append(fn(text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(fn(text[pos:]))
    return "".join(out)


class Figures:
    """Collects the TikZ figures, rendered later as one preview page per picture."""

    def __init__(self):
        self.units = []

    def add(self, body):
        self.units.append(body)
        return f"figures/fig-{len(self.units):03d}.svg"

    def snippet(self, text):
        """One pandoc figure for each figure environment of a figure file."""
        text = re.sub(r"\\captionsetup\{[^}]*\}", "", text)
        figs = re.findall(r"\\begin\{figure\}(?:\[[^\]]*\])?(.*?)\\end\{figure\}", text, re.S)
        return "".join(self.figure(f) for f in figs) if figs else self.figure(text)

    def figure(self, text):
        subs, letters = [], "abcdefghij"
        for k, m in enumerate(re.finditer(
                r"\\begin\{subfigure\}(?:\[[^\]]*\])?\{[^}]*\}(.*?)\\end\{subfigure\}",
                text, re.S)):
            body, cap, labels = take_caption(m.group(1))
            subs.append((self.add(body), cap, labels, letters[k]))
        rest = re.sub(r"\\begin\{subfigure\}.*?\\end\{subfigure\}%?", "", text,
                      flags=re.S)
        body, cap, labels = take_caption(rest)
        images = [s[0] for s in subs] if subs else [self.add(body)]
        out = "\\begin{figure}\n\\centering\n"
        out += "\n".join(f"\\includegraphics{{{img}}}" for img in images)
        caption = cap or ""
        for _, scap, slabels, letter in subs:
            caption += f" ({letter})" + "".join(
                f"\\ymirsublabel{{{lab}}}{{{letter}}}" for lab in slabels) + f" {scap}"
        out += f"\n\\caption{{{caption.strip()}}}\n"
        out += "".join(f"\\label{{{lab}}}" for lab in labels)
        return out + "\n\\end{figure}\n"


def take_caption(text):
    """Removes the caption and labels of a figure body; returns body, caption, labels."""
    caption, labels = None, []
    m = re.search(r"\\caption\s*\{", text)
    if m:
        content, end = read_group(text, m.end() - 1)
        caption = content
        text = text[:m.start()] + text[end:]
    if caption is not None:
        labels += re.findall(r"\\label\{([^}]*)\}", caption)
        caption = re.sub(r"\\label\{[^}]*\}", "", caption).strip()
    labels += re.findall(r"\\label\{([^}]*)\}", text)
    text = re.sub(r"\\label\{[^}]*\}", "", text)
    return text.strip(), caption, labels


def flatten(path, figures):
    text = strip_comments((ROOT / path).read_text(), checks=True)

    def inputs(chunk):
        def repl(m):
            name = m.group(1)
            if not name.endswith(".tex"):
                name += ".tex"
            if name in ("special_header.tex", "versions.tex"):
                return ""
            if "/figures/" in name:
                fig = strip_comments((ROOT / name).read_text())
                if "tikzpicture" in fig:
                    return figures.snippet(fig)
            return flatten(name, figures)
        return re.sub(r"\\input\{([^}]*)\}", repl, chunk)

    return outside_verbatim(text, inputs)


# ---------------------------------------------------------------------------
# Listings

def extract_listings(text):
    """Replaces every listing by a YMIRLST placeholder paragraph; a listing keeps the check marker right
    before it, the file it is read from, and whether it is in the questions of an Exercises section."""
    listings = []
    check, exercise = None, False

    def placeholder(opts, body, first=1, path=None):
        listings.append({"opts": parse_options(opts), "body": body, "first": first, "check": check,
                         "path": path, "exercise": exercise})
        return f"\n\nYMIRLST{len(listings) - 1:05d}\n\n"

    out, pos = [], 0
    pattern = re.compile(r"\\begin\{lstlisting\}|\\lstinputlisting\b|\\begin\{verbatim\}")
    while True:
        m = pattern.search(text, pos)
        if not m:
            out.append(text[pos:])
            break
        before = text[pos:m.start()]
        headings = re.findall(r"\\(?:chapter|section)\*?\s*(?:\[[^\]]*\])?\{(\w*)", before)
        if headings:
            exercise = headings[-1] == "Exercises"
        d = re.search(r"YMIRCHECK(\w+)\s*$", before)
        check = d.group(1) if d else None
        out.append(before[:d.start()] if d else before)
        i = m.end()
        if m.group(0) == "\\begin{verbatim}":
            end = text.index("\\end{verbatim}", i) + len("\\end{verbatim}")
            out.append(text[m.start():end])
            pos = end
            continue
        opts = ""
        j = skip_spaces(text, i)
        if j < len(text) and text[j] == "[":
            opts, i = read_group(text, j, "[", "]")
        if m.group(0) == "\\lstinputlisting":
            j = skip_spaces(text, i)
            name, i = read_group(text, j)
            o = parse_options(opts)
            lines = (ROOT / name).read_text().split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            first = int(o.get("firstline", 1))
            last = int(o.get("lastline", len(lines)))
            out.append(placeholder(opts, "\n".join(lines[first - 1:last]), first, name))
            pos = i
            continue
        end = text.index("\\end{lstlisting}", i)
        body = text[i:end]
        body = body[body.index("\n") + 1:] if "\n" in body else ""
        if body.endswith("\n"):
            body = body[:-1]
        out.append(placeholder(opts, body))
        pos = end + len("\\end{lstlisting}")
    return re.sub(r"YMIRCHECK\w+\n?", "", "".join(out)), listings


def keyword_table(lang):
    table = {"ymir": YMIR_KEYWORDS, "c": C_KEYWORDS, "toml": TOML_KEYWORDS}.get(lang, {})
    return {w: KEYWORD_CLASS[k] for k, words in table.items() for w in words.split()}


def highlight(text, lang):
    """Returns one CSS class (or None) per character of text."""
    classes = [None] * len(text)
    if lang is None:
        return classes
    keywords = keyword_table(lang)
    i, n = 0, len(text)

    def mark(a, b, cls):
        for k in range(a, b):
            classes[k] = cls

    while i < n:
        c = text[i]
        if lang == "grammar":
            if c == "'":
                j = text.find("'", i + 1)
                j = n if j < 0 else j + 1
                mark(i, j, "kw")
                i = j
            else:
                i += 1
            continue
        if lang == "toml" and c == "#" or lang != "toml" and text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            mark(i, j, "com")
            i = j
        elif lang != "toml" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            mark(i, j, "com")
            i = j
        elif c in "\"'" and not (lang == "toml" and c == "'"):
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            mark(i, j, "str")
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            cls = keywords.get(text[i:j])
            if cls:
                mark(i, j, cls)
            i = j
        else:
            i += 1
    return classes


ESCAPE_ARITY = {"hb": 1, "hcb": 1, "textit": 1, "emph": 1, "texttt": 1, "textbf": 1,
                "korean": 1, "japan": 1, "ensuremath": 1, "emoji": 1, "lstbox": 1,
                "color": 1, "textcolor": 2, "raisebox": 2, "vspace": 1, "hspace": 1,
                "ref": 1, "pageref": 1, "label": 1, "phantom": 1}
TEXT_SYMBOLS = {"mtilde": "~", "mtildeascii": "~", "textbackslash": "\\",
                **{f"textSF{k}": v for k, v in (("i", "┌"), ("ii", "└"), ("iii", "┐"),
                   ("iv", "┘"), ("v", "┼"), ("vi", "┬"), ("vii", "┴"), ("viii", "├"),
                   ("ix", "┤"), ("x", "─"), ("xi", "│"))}}


def color_class(name):
    """The CSS class of a LaTeX colour expression, or None for the default colour."""
    for key in ("green", "teal", "purple", "orange", "red"):
        if key in name:
            return f"c-{key}"
    return None


def balanced(s, i):
    try:
        read_group(s, i)
        return True
    except ValueError:
        return False


def escape_to_html(src):
    """Converts the LaTeX of a listing escape to (text, wrappers) runs."""
    runs = []

    def walk(s, wraps):
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\":
                m = re.match(r"\\([a-zA-Z]+)\s*", s[i:])
                if not m:
                    ch = s[i + 1:i + 2]
                    runs.append(("\u2009" if ch == "," else LATEX_SPECIALS.get(ch, ch), wraps))
                    i += 2
                    continue
                name, i = m.group(1), i + len(m.group(0))
                args = []
                for _ in range(ESCAPE_ARITY.get(name, 0)):
                    if i < len(s) and s[i] == "{":
                        a, i = read_group(s, i)
                        args.append(a)
                if name in ("hb", "hcb"):
                    walk(args[0], wraps + (name,))
                elif name in ("textit", "emph"):
                    walk(args[0], wraps + ("em",))
                elif name == "textbf":
                    walk(args[0], wraps + ("strong",))
                elif name == "emoji":
                    runs.append((EMOJI.get(args[0], "?"), wraps))
                elif name == "japan" and args:
                    # The PDF's CJK font sets box drawing wide; its padding shrinks to one column a char.
                    walk(re.sub(r"~+", lambda t: " " * round(len(t.group(0)) * 0.6), args[0]),
                         wraps)
                elif name == "ensuremath" and args:
                    walk(re.sub(r"\s+", "", args[0]), wraps)
                elif name in ("ref", "pageref"):
                    runs.append((f"\ue010{args[0]}\ue011", wraps))
                elif name in MATH_SYMBOLS or name in TEXT_SYMBOLS:
                    runs.append((MATH_SYMBOLS.get(name) or TEXT_SYMBOLS[name], wraps))
                    if s[i:i + 2] == "{}":
                        i += 2
                elif name == "color":
                    cls = color_class(args[0]) if args else None
                    wraps = tuple(w for w in wraps if not w.startswith("c-"))
                    wraps += (cls,) if cls else ()
                elif name == "textcolor":
                    cls = color_class(args[0])
                    base = tuple(w for w in wraps if not w.startswith("c-"))
                    walk(args[1], base + ((cls,) if cls else ()))
                elif name in ("vspace", "hspace", "label", "phantom"):
                    pass
                elif args:
                    walk(args[-1], wraps)
            elif c == "{" and balanced(s, i):
                group, i = read_group(s, i)
                walk(group, wraps)
            elif c == "}":
                i += 1
            elif c == "~":
                runs.append((" ", wraps))
                i += 1
            else:
                runs.append((c, wraps))
                i += 1

    walk(src, ())
    return runs


def listing_chars(body, esc):
    """Splits a listing body into (char, wrappers) pairs, resolving escapes."""
    chars = []
    if not esc:
        return [(c, ()) for c in body]
    parts = body.split(esc)
    for k, part in enumerate(parts):
        if k % 2:
            chars += [(c, w) for text, w in escape_to_html(part) for c in text]
        else:
            chars += [(c, ()) for c in part]
    return chars


WRAP_TAGS = {"hb": ('<mark class="hb">', "</mark>"),
             "hcb": ('<mark class="hcb">', "</mark>"),
             "em": ("<em>", "</em>"), "strong": ("<strong>", "</strong>")}


def render_runs(chars, lang):
    """HTML of a run of (char, wrappers), highlighted as lang; returns one string per line."""
    text = "".join(c for c, _ in chars)
    classes = highlight(text, lang)
    lines, cur, prev = [], [], None
    for k, (c, wraps) in enumerate(chars):
        key = (classes[k], wraps)
        if c == "\n":
            lines.append(cur)
            cur, prev = [], None
            continue
        if key != prev:
            cur.append([key, ""])
            prev = key
        cur[-1][1] += c
    lines.append(cur)
    out = []
    for line in lines:
        s = ""
        for (cls, wraps), piece in line:
            frag = html.escape(piece, quote=False)
            if cls:
                frag = f'<span class="{cls}">{frag}</span>'
            for w in reversed(wraps):
                tags = WRAP_TAGS.get(w, (f'<span class="{w}">', "</span>"))
                frag = tags[0] + frag + tags[1]
            s += frag
        out.append(s)
    return out


def render_listing(lst):
    style = lst["opts"].get("style", "coloredverbatim")
    if style not in STYLES:
        warn(f"unknown listing style {style!r}")
    badge, cls, lang, numbers = STYLES.get(style, ("", "plain", None, False))
    lines = render_runs(listing_chars(lst["body"], lst["opts"].get("escapechar")), lang)
    rows = []
    for k, line in enumerate(lines):
        num = f'<span class="ln">{lst["first"] + k}</span>' if numbers else ""
        rows.append(f'<span class="line">{num}{line}</span>')
    play = lst.get("play")
    data = f' data-open="{html.escape(play["open"])}"' if play else ""
    if play and play["key"]:
        data += f' data-play="{play["key"]}" data-kind="{play["kind"]}"'
    return (f'<div class="code {cls}"{data}><span class="badge">{badge}</span>'
            f'<pre><code>{chr(10).join(rows)}</code></pre></div>')


def unescape_token(s):
    s = re.sub(r"\\textbackslash(\{\})?", "\\\\", s)
    s = re.sub(r"\\([^a-zA-Z\\])", r"\1", s)
    return s


def render_token(src):
    text = unescape_token(src)
    line = render_runs([(c, ()) for c in text], "ymir")
    return f'<code class="tok">{" ".join(line)}</code>'


# ---------------------------------------------------------------------------
# Run buttons

def playground_code(source):
    """The fragment of a link of the playground holding source: its raw deflate, in base64url."""
    deflate = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = deflate.compress(source.encode()) + deflate.flush()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def precompile(listings, args, cache):
    """Compiles the program of every Ymir listing to WebAssembly, the way tools/check_listings.py rebuilds it:
    a listing whose program compiles as the book expects (it runs, or an error demo fails) gets its Run
    button and the link opening it in the playground, lst["play"], and leaves its program or diagnostics in
    cache. One in the questions of an exercise only gets the link. Returns the files of the buttons."""
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "playground")]
    import check_listings as cl
    from compiler import Compiler

    compiler = Compiler(args.play_brokkr, args.play_wasi_sdk)
    cache.mkdir(parents=True, exist_ok=True)

    def compile(unit):
        key = compiler.key(unit)
        wasm, txt = cache / f"{key}.wasm", cache / f"{key}.txt"
        if not wasm.exists() and not txt.exists():
            ok, data = compiler.compile(unit)
            (wasm if ok else txt).write_bytes(data if ok else data.encode())
        return (0, "") if wasm.exists() else (1, cl.ANSI_RE.sub("", txt.read_text()))

    def one(lst):
        style = lst["opts"].get("style", "coloredverbatim")
        if style not in cl.YMIR_STYLES or lst["check"] == "skip":
            return None
        if lst["path"]:
            file = ROOT / lst["path"]
            if cl.project_of(file):
                return None
            body = file.read_text()
        else:
            esc = lst["opts"].get("escapechar")
            body = cl.strip_escapes(lst["body"], f"escapechar={esc}" if esc else "")
        code, _, unit = cl.settle(compile, body)
        if (code != 0) != (style == cl.ERROR_STYLE or lst["check"] == "error"):
            return None
        return {"key": compiler.key(unit), "kind": "error" if code else "run",
                "open": f"{args.playground}#code={playground_code(unit)}"}

    with ThreadPoolExecutor(args.play_jobs) as pool:
        plays = list(pool.map(one, listings))
    files = []
    for lst, play in zip(listings, plays):
        if play:
            lst["play"] = play
            if lst["exercise"]:
                play["key"] = None
                continue
            files.append(cache / (play["key"] + (".txt" if play["kind"] == "error" else ".wasm")))
    shown = sum(1 for lst in listings if lst["opts"].get("style", "coloredverbatim") in cl.YMIR_STYLES)
    print(f"export_html: {len(files)} of {shown} Ymir listings have a Run button", file=sys.stderr)
    return files


# ---------------------------------------------------------------------------
# Numbering and rewriting

class Book:
    def __init__(self, listings):
        self.listings = listings
        self.blocks = {"lst": {}, "tok": {}}
        self.labels = {}
        self.part = self.chapter = 0
        self.counters = {"section": 0, "subsection": 0, "figure": 0, "table": 0,
                         "listing": 0, "subfigure": 0}
        self.current = ""
        self.envs = []

    def number_heading(self, kind):
        if kind == "part":
            self.part += 1
            return f"Part {roman(self.part)}"
        if kind == "chapter":
            self.chapter += 1
            for k in self.counters:
                self.counters[k] = 0
            return str(self.chapter)
        if kind == "section":
            self.counters["section"] += 1
            self.counters["subsection"] = 0
            return f"{self.chapter}.{self.counters['section']}"
        if kind == "subsection":
            self.counters["subsection"] += 1
            return f"{self.chapter}.{self.counters['section']}.{self.counters['subsection']}"
        return None

    def next_float(self, kind):
        self.counters[kind] += 1
        self.counters["subfigure"] = 0
        return f"{self.chapter}.{self.counters[kind]}"

    def raw(self, fragment):
        """Inline HTML, as a marker that filter.lua replaces."""
        key = str(len(self.blocks["tok"]))
        self.blocks["tok"][key] = fragment
        return f"\\verb|tok:{key}|"

    def token(self, src):
        return self.raw(render_token(src))

    PATTERN = re.compile(
        r"\\(part|chapter|section|subsection|subsubsection)(\*?)\s*(?=[\[{])"
        r"|\\caption\b\s*"
        r"|\\captionof\{(figure|table)\}\s*"
        r"|\\label\{([^}]*)\}"
        r"|\\(ref|pageref)\{([^}]*)\}"
        r"|\\ymirsublabel\{([^}]*)\}\{([^}]*)\}"
        r"|\\(token|tokennolst)\s*(?=\{)"
        r"|\\(?:my)?(notebox|tipbox|cautionbox|warningbox|importantbox)\s*(?=\{)"
        r"|\\begin\{(figure|table|subfigure)\*?\}(\[[^\]]*\])?"
        r"|\\end\{(figure|table|subfigure)\*?\}"
        r"|\\begin\{adjustbox\}\s*(?=\{)|\\end\{adjustbox\}|\\adjustbox\s*(?=\{)"
        r"|\\makecell(\[[^\]]*\])?\s*(?=\{)"
        r"|\\emoji\{([^}]*)\}"
        r"|\\Xhline\{[^}]*\}"
        r"|\\minitoc\b"
        r"|YMIRLST(\d{5})"
        r"|\\hyperref\[([^\]]*)\]"
        r"|\\ymirbadge(ymir|error|shell|myil|lyil|c|grammar|toml)\b"
        r"|\\fcolorbox\{[^}]*\}\{([^}]*)\}\{\\phantom\{[^}]*\}\}"
        r"|\\(hb|hcb)\s*(?=\{)"
        r"|\\begin\{verbatim\}.*?\\end\{verbatim\}", re.S)

    def transform(self, text):
        out, pos = [], 0
        while True:
            m = self.PATTERN.search(text, pos)
            if not m:
                out.append(text[pos:])
                return "".join(out)
            out.append(text[pos:m.start()])
            rep, pos = self.rewrite(text, m)
            out.append(rep)

    def rewrite(self, text, m):
        g, s, i = m.group, m.group(0), m.end()
        if g(1):
            kind, star = g(1), g(2)
            if text[i] == "[":
                _, i = read_group(text, i, "[", "]")
            title, i = read_group(text, skip_spaces(text, i))
            num = None if star else self.number_heading(kind)
            if num:
                self.current = num
            title = self.transform(title)
            prefix = f"\\verb|num:{num}| " if num else ""
            label = f"\\label{{part-{self.part}}}" if kind == "part" else ""
            return f"\\{HEADING_LEVELS[kind]}{{{prefix}{title}}}{label}", i
        if g(3):
            cap, i = read_group(text, skip_spaces(text, i))
            num = self.next_float(g(3))
            self.current = num
            name = "Table" if g(3) == "table" else "Figure"
            return (f"\n\n\\begin{{ymircaption}}\\verb|num:{name} {num}.| "
                    f"{self.transform(cap)}\\end{{ymircaption}}\n\n"), i
        if s.startswith("\\caption"):
            if text[i] == "[":
                _, i = read_group(text, i, "[", "]")
            cap, i = read_group(text, skip_spaces(text, i))
            env = self.envs[-1] if self.envs else "figure"
            if env == "subfigure":
                self.counters["subfigure"] += 1
                self.current = (f"{self.chapter}.{self.counters['figure'] + 1}"
                                f"{'abcdefghij'[self.counters['subfigure'] - 1]}")
                return f"\\caption{{{self.transform(cap)}}}", i
            num = self.next_float("table" if env == "table" else "figure")
            self.current = num
            name = "Table" if env == "table" else "Figure"
            return f"\\caption{{\\verb|num:{name} {num}.| {self.transform(cap)}}}", i
        if g(4) is not None:
            self.labels[g(4)] = self.current
            return f"\\label{{{anchor(g(4))}}}", i
        if g(5):
            return f"\ue010{g(6)}\ue011", i
        if g(7):
            self.labels[g(7)] = f"{self.current}{g(8)}"
            return f"\\label{{{anchor(g(7))}}}", i
        if g(9):
            arg, i = read_group(text, i)
            if g(9) == "token":
                return self.token(arg), i
            return f"\\texttt{{{self.transform(arg)}}}", i
        if g(10):
            arg, i = read_group(text, i)
            return (f"\n\n\\begin{{ymir{CALLOUTS[g(10)]}}}\n{self.transform(arg)}\n"
                    f"\\end{{ymir{CALLOUTS[g(10)]}}}\n\n"), i
        if g(11):
            self.envs.append(g(11))
            return f"\\begin{{{g(11)}}}", i
        if g(13):
            if self.envs:
                self.envs.pop()
            if g(13) == "subfigure":
                return "", i
            return f"\\end{{{g(13)}}}", i
        if s.startswith("\\begin{adjustbox}"):
            _, i = read_group(text, i)
            return "", i
        if s == "\\end{adjustbox}":
            return "", i
        if s.startswith("\\adjustbox"):
            _, i = read_group(text, i)
            body, i = read_group(text, skip_spaces(text, i))
            return self.transform(body), i
        if s.startswith("\\makecell"):
            body, i = read_group(text, i)
            return self.transform(body.replace("\\\\", " ")), i
        if g(15):
            return EMOJI.get(g(15), "?"), i
        if s.startswith("\\Xhline"):
            return "\\midrule", i
        if s == "\\minitoc":
            return "\n\nYMIRMINITOC\n\n", i
        if g(16):
            return self.listing(int(g(16))), i
        if g(17):
            return f"\\hyperref[{anchor(g(17))}]", i
        if g(18):
            cls = {"ymir": "ymir", "error": "error", "shell": "shell", "myil": "myil",
                   "lyil": "lyil", "c": "c", "grammar": "grammar", "toml": "toml"}[g(18)]
            label = next(b for b, c, _, _ in STYLES.values() if c == cls)
            return self.raw(f'<span class="badge-inline {cls}">{label}</span>'), i
        if g(19):
            cls = SWATCHES.get(g(19), "ymir")
            return self.raw(f'<span class="swatch {cls}"></span>'), i
        if g(20):
            arg, i = read_group(text, i)
            return self.raw(f'<mark class="{g(20)}">{html.escape(arg)}</mark>'), i
        return s, i

    def listing(self, n):
        lst = self.listings[n]
        opts = lst["opts"]
        caption, label = opts.get("caption"), opts.get("label")
        head = ""
        if caption:
            num = self.next_float("listing")
            self.current = num
            head = f" \\verb|num:Listing {num}.| {self.transform(caption)}"
        if label:
            self.labels[label] = self.current
        self.blocks["lst"][str(n)] = {"html": render_listing(lst),
                                      "id": anchor(label) if label else ""}
        return f"YMIRLST{n:05d}{head}"

    def resolve(self, text):
        """Numbers the references; one to a pending label prints ??, as in the PDF."""
        pending = set(re.findall(r"^([^#\s]+)", (ROOT / "tools/pending_labels.txt").read_text(),
                                 re.M))
        missing = set()

        def repl(m):
            label = m.group(1)
            if label in self.labels:
                return f"\\hyperref[{anchor(label)}]{{{self.labels[label]}}}"
            if label not in pending:
                missing.add(label)
            return "??"
        text = re.sub("\ue010([^\ue011]*)\ue011", repl, text)

        def link(m):
            label = m.group(1)
            if label in self.labels:
                return f'<a href="#{anchor(label)}">{self.labels[label]}</a>'
            if label not in pending:
                missing.add(label)
            return "??"
        for block in self.blocks["lst"].values():
            block["html"] = re.sub("\ue010([^\ue011]*)\ue011", link, block["html"])
        for label in sorted(missing):
            warn(f"undefined reference {label}")
        return text


# ---------------------------------------------------------------------------
# Figures

FIGURE_DOC = r"""\documentclass[twoside,a4paper,11pt]{book}
\input{special_header}
\input{versions}
\usepackage{varwidth}
\usepackage[active,tightpage]{preview}
\setlength\PreviewBorder{4pt}
\begin{document}
\pagestyle{empty}
"""


def figure_key(body, preamble, versions):
    """Names the rendering of a figure after what it depends on: its source, the preamble without its comment
    lines, and the tool versions when it prints one."""
    deps = [FIGURE_DOC, re.sub(r"(?m)^\s*%.*\n", "", preamble), body]
    if re.search(r"\\(ymir|gyllir)version", body):
        deps.append(versions)
    return hashlib.sha256("\0".join(deps).encode()).hexdigest()[:24]


def render_figures(units, work, out_dir, versions):
    """Renders every figure unit to out_dir/fig-NNN.svg. The renderings are kept in work/figure-cache, and only
    the figures it does not hold are built."""
    cache = work / "figure-cache"
    cache.mkdir(parents=True, exist_ok=True)
    preamble = (ROOT / "special_header.tex").read_text()
    keys = [figure_key(body, preamble, versions) for body in units]
    missing = {key: body for key, body in zip(keys, units) if not (cache / f"{key}.svg").exists()}
    if missing:
        doc = FIGURE_DOC + "".join(
            "\\begin{preview}\\begin{varwidth}{\\linewidth}\\centering\n"
            f"{body}\n\\end{{varwidth}}\\end{{preview}}\n\\clearpage\n" for body in missing.values()
        ) + "\\end{document}\n"
        (work / "figures.tex").write_text(doc)
        (work / "versions.tex").write_text(versions)
        env = dict(os.environ, TEXINPUTS=f"{ROOT}:{ROOT / 'frames'}:")
        print(f"export_html: rendering {len(missing)} of {len(units)} figures", file=sys.stderr)
        r = subprocess.run(["lualatex", "-interaction=nonstopmode", "-halt-on-error",
                            "figures.tex"], cwd=work, env=env, capture_output=True,
                           text=True)
        if r.returncode != 0:
            sys.exit(f"export_html: figure build failed, see {work / 'figures.log'}")

        def convert(page, key):
            tmp = cache / f"{key}.tmp"
            subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page),
                            str(work / "figures.pdf"), str(tmp)], check=True)
            tmp.rename(cache / f"{key}.svg")
        with ThreadPoolExecutor() as pool:
            list(pool.map(convert, range(1, len(missing) + 1), missing))

    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    for k, key in enumerate(keys, 1):
        shutil.copy(cache / f"{key}.svg", out_dir / f"fig-{k:03d}.svg")
    for svg in cache.iterdir():
        if svg.stem not in keys:
            svg.unlink()


# ---------------------------------------------------------------------------
# Site

def fix_links(site):
    """Points every link to an id of another page at that page; pandoc misses some."""
    pages = {p: p.read_text() for p in site.glob("*.html")}
    owner = {}
    for p, doc in pages.items():
        for i in re.findall(r'\sid="([^"]+)"', doc):
            owner.setdefault(i, p.name)
    for p, doc in pages.items():
        here = set(re.findall(r'\sid="([^"]+)"', doc))

        def repl(m):
            target = m.group(1)
            if target in here or target not in owner:
                return m.group(0)
            return f'href="{owner[target]}#{target}"'
        fixed = re.sub(r'href="#([^"]+)"', repl, doc)
        if fixed != doc:
            p.write_text(fixed)


def search_index(site):
    """Builds search.json: the text of every section of every page."""
    entries = []
    for page in sorted(site.glob("*.html")):
        doc = page.read_text()
        main = re.search(r'<main[^>]*>(.*)</main>', doc, re.S)
        if not main:
            continue
        text = re.sub(r"<annotation.*?</annotation>|<details class=\"solution\">.*?</details>"
                      r"|<div class=\"part-toc\">.*?</div>",
                      "", main.group(1), flags=re.S)
        parts = re.split(r'(<h[1-4][^>]*id="[^"]*"[^>]*>.*?</h[1-4]>)', text,
                         flags=re.S)
        anchor, title = "", ""
        for part in parts:
            h = re.match(r'<h[1-4][^>]*id="([^"]*)"[^>]*>(.*?)</h[1-4]>', part, re.S)
            if h:
                anchor = h.group(1)
                title = html.unescape(re.sub(r"<[^>]+>", "", h.group(2))).strip()
                continue
            body = html.unescape(re.sub(r"<[^>]+>", " ", part))
            body = re.sub(r"\s+", " ", body).strip()
            if title or body:
                entries.append({"u": f"{page.name}#{anchor}" if anchor else page.name,
                                "t": title, "b": body})
    (site / "search.json").write_text(json.dumps(entries, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", default=str(ROOT / "site"), help="output directory")
    p.add_argument("--work", default=str(ROOT / ".build-html"), help="work directory")
    p.add_argument("--ymir-version", default="??")
    p.add_argument("--gyllir-version", default="??")
    p.add_argument("--play-brokkr", help="a brokkr able to target wasm32-wasip1: the listings get a Run button")
    p.add_argument("--play-wasi-sdk", help="the wasi-sdk of --play-brokkr (default: $WASI_SDK_PATH)")
    p.add_argument("--playground", default="https://play.ymir-lang.org/",
                   help="the playground the Open button of a listing opens its program in")
    p.add_argument("--play-jobs", type=int, default=os.cpu_count(), help="compilations at once")
    args = p.parse_args()

    out, work = Path(args.out).resolve(), Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    EMOJI.update(emoji_table())
    TEXT_SYMBOLS.update(ymirversion=args.ymir_version, gyllirversion=args.gyllir_version)
    versions = (f"\\newcommand{{\\ymirversion}}{{{args.ymir_version}}}\n"
                f"\\newcommand{{\\gyllirversion}}{{{args.gyllir_version}}}\n")

    figures = Figures()
    text = flatten("main.tex", figures)
    body = text[text.index("\\begin{document}") + len("\\begin{document}"):
                text.index("\\end{document}")]
    body = re.sub(r"\\tableofcontents|\\begingroup|\\endgroup|\\hypersetup\{[^}]*\}",
                  "", body)
    body, listings = extract_listings(body)
    plays = precompile(listings, args, work / "play") if args.play_brokkr else []
    body = re.sub(r"\\exercise\{([^}]*)\}[ \t]*", r"\n\n\\verb|ex:\1| ", body)
    book = Book(listings)
    body = book.resolve(book.transform(body))
    (work / "book.tex").write_text(PANDOC_MACROS + versions + "\\begin{document}\n"
                                   + body + "\n\\end{document}\n")
    (work / "blocks.json").write_text(json.dumps(book.blocks, ensure_ascii=False))

    if out.exists():
        shutil.rmtree(out)
    render_figures(figures.units, work, work / "figures", versions)
    scripts = ("book.css", "book.js") + (PLAY_ASSETS if plays else ())
    assets = hashlib.sha256(b"".join(p.read_bytes() for p in [HERE / s for s in scripts] + [FAVICON])
                            ).hexdigest()[:10]
    pandoc = ["pandoc", str(work / "book.tex"), "-f", "latex", "-t", "chunkedhtml",
              "--split-level=3", "--chunk-template=%i.html", "--toc", "--toc-depth=3",
              "--mathml", "--template", str(HERE / "template.html"),
              "--lua-filter", str(HERE / "filter.lua"),
              "--resource-path", str(work),
              "--metadata", "title=The Ymir Book",
              "--metadata", "subtitle=A Guided Tour",
              "--metadata", "lang=en",
              "--metadata", f"assets={assets}",
              *(["--variable", "play"] if plays else []),
              "-o", str(out)]
    r = subprocess.run(pandoc, env=dict(os.environ, YMIR_BLOCKS=str(work / "blocks.json")),
                       capture_output=True, text=True)
    for line in r.stderr.splitlines():
        warn(line)
    if r.returncode != 0:
        sys.exit(r.returncode)
    for asset in scripts:
        shutil.copy(HERE / asset, out / asset)
    if plays:
        (out / "play").mkdir()
        for f in plays:
            shutil.copy(f, out / "play" / f.name)
    shutil.copy(FAVICON, out / "favicon.svg")
    shutil.copytree(ROOT / "icons", out / "icons", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("*.pdf"))
    shutil.copytree(work / "figures", out / "figures", dirs_exist_ok=True)
    fix_links(out)
    search_index(out)
    print(f"export_html: site written to {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
