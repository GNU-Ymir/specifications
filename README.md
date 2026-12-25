# Ymir Book

The sources of the Ymir presentation book. It is written for new developers,
including people with no prior computer science background, who want to learn
the [Ymir](https://github.com/GNU-Ymir) language. It is a training course, not a
language specification.

## Requirements

- `lualatex` (TeX Live) with the packages loaded in `special_header.tex`
  (`fontspec`, `listingsutf8`, `tcolorbox`, `awesomebox`, `minitoc`, `tikz`, …)
- `rsync`, used to stage the sources into the build directory
- Optional, for the consistency checks: `python3` and `brokkr` (the version `YMIR_VERSION` names in the Makefile)

## Building the book

```
$ make        # quick single-pass build: no table of contents, unresolved refs
$ make refs   # full three-pass build with table of contents and cross-references
$ make clean  # remove the .build directory
```

Sources are copied to `.build/`, compiled there, and the result is copied back
as `main.pdf`.

## Compiler error codes

The compiler error codes are a separate document, `error_codes.pdf`, with one
page per code. It is built only on request:

```
$ make error-codes      # full build of error_codes.pdf
$ make gen-error-codes  # regenerate its sources from the compiler
```

`tools/gen_error_codes.py` converts the compiler's own pages,
`ymirc/docs/errors/E*.md` of the brokkr repository
(`~/ymir/ymir-dev/repos/brokkr/ymirc`, `BOOTSTRAP=path` overrides it), into
`chapters/appendix/codes/`. Do not edit those files by hand. The codes are
grouped by the themes of `tools/error_themes.txt`. The generator refuses to run
while a live code has no theme there, or a theme lists a code that is not live.

The versions of Ymir (the compiler `brokkr`) and Gyllir that the book documents are Makefile
variables, `YMIR_VERSION` and `GYLLIR_VERSION`. They are typeset through the
`\ymirversion` and `\gyllirversion` macros. Override them on the command line:

```
$ make refs YMIR_VERSION=1.3 GYLLIR_VERSION=1.1
```

## Website

```
$ make html   # -> site/, a static website, one page per section
```

`tools/html/export_html.py` rewrites the sources into the LaTeX subset that
pandoc reads, numbers headings, figures, tables and listings as the PDF does,
highlights the listings, and renders the TikZ figures to SVG with the book's own
preamble (`lualatex` and `pdftocairo`). Pandoc (3.0 or later) then splits the
book into one page per section, and `tools/html/filter.lua` puts the
highlighted blocks back. Each solution is folded under its exercise, on the
page of the exercises, and left out of the search. The page template, style
sheet and script (sidebar, dark mode, search) are in `tools/html/`. `site/`
needs no server-side code: copy it to any static host (GitHub Pages, Netlify, a
web server). Search reads `search.json`, so it works only when the site is
served over HTTP, not opened as a local file:

```
$ python3 -m http.server -d site 8000
```

`make deploy-html` builds the site and publishes it on the project server, in
place of the book at <https://ymir-lang.org/en/>: it copies `site/` into
`/var/www/ymir-lang/en` of the ssh host `vps`, and keeps the previous version
in `/var/www/ymir-lang/en.prev`. `VPS` and `VPS_DIR` override both. To roll
back, swap the two directories on the server.

## Examples

`examples/` holds the complete programs of the course, one file per program,
grouped by chapter (`examples/functions/`). The book reads them with
`\lstinputlisting`, so a listing and its file cannot drift apart. They are
published with each release as a zip archive:

```
$ make examples   # -> examples.zip
```

## Consistency checks

```
$ make check                  # run both checkers
$ make check-refs             # \ref with no \label, duplicate labels
$ make check-listings               # compile every Ymir listing with brokkr
$ make check BROKKR=/path/to/brokkr # use a specific compiler
```

- `tools/check_refs.py` reports broken cross-references. References to chapters
  and sections that are planned but not written yet are listed in
  `tools/pending_labels.txt` and reported separately.
- `tools/check_listings.py` extracts every Ymir code listing, wraps it in a
  compilable unit and compiles it with `brokkr -c`. A `\lstinputlisting` is
  checked with the file it reads, and an example file that no listing shows is
  compiled as is; the programs of `examples/` are linked too. Listings that
  deliberately show an error or are not standalone can be annotated on the line
  above `\begin{lstlisting}`:

  ```latex
  %% check: error   -- must fail to compile
  %% check: skip    -- narrative fragment, not compilable on its own
  ```

  Use `--only SUBSTR`, `--verbose` or `--dump FILE:LINE` to investigate a
  single listing.

## Releases

The book is built only when a release is triggered. The release workflows in
`.github/workflows` are run by hand from the Actions tab. They run on the
organisation's self-hosted runners (`[self-hosted, linux, x64]`) and build the
book inside the Docker image described by `Dockerfile`. That image is Ubuntu
26.04 with TeX Live and the fonts that `special_header.tex` declares. The build
runs `make check-refs`, `make refs`, `make error-codes` and `make examples`, and fails on a
broken reference, a LaTeX error or a missing glyph. `check-listings` is not run, because it needs
the reference `brokkr`. To reproduce the release build locally:

```
$ docker build --target export --output type=local,dest=out .   # -> out/main.pdf, out/error_codes.pdf, out/examples.zip
```

- `release.yml`: publishes the GitHub release `<version>`, where the version
  is read from `VERSION`, with `ymir-book_<version>.pdf` and
  `ymir-error-codes_<version>.pdf` and `ymir-book-examples_<version>.zip`
  attached. The release
  notes list the pull requests merged since the previous release. Only titles
  of the form `[BOOK-N][kind] Text` are listed. The workflow refuses a version
  that is already released, so bump `VERSION` first.
- `release-preview.yml`, on any branch: replaces the rolling `preview`
  pre-release and its `ymir-book_preview.pdf`, `ymir-error-codes_preview.pdf`
  and `ymir-book-examples_preview.zip`.

## Layout

```
main.tex              entry point, includes the chapters in order
error_codes.tex       entry point of the separate error-code document
special_header.tex    preamble: packages, fonts, listing styles, macros
chapters/
  preamble.tex        introduction to the book
  course/             Part I, one chapter per label topic (basics, types, control,
                      functions, collections, mutability)
  programming/        Part II, one chapter per label topic (cost, sorting, graphs,
                      networks, ...), drafts for now
  spec/               Part III (notation, scalars, flow, compound, memory, global,
                      compr, error, lazy)
    flow.tex          chapter title, intro text, and \input of its sections
    flow/sectionM.tex
    flow/figures/     TikZ figures, \input from the sections
  appendix/codes.tex  compiler error codes; codes/ is generated, see above
examples/             complete programs of the course, read by the book and zipped for release
tools/                consistency checkers, error-code generator
Dockerfile            release build environment (see above); VERSION is the next release number
icons/                Ymir, Gyllir, Midgard and Brokkr icons (64 × 64 SVG), names in runes
frames/, test/        draft of hand-drawn listing frames, not used by the book yet
BOOK_AUDIT.md         audit of the sources: applied fixes, open decisions, roadmap
BOOK_PLAN.md          structure of the book: the three parts, chapter order, open decisions
BOOK_REVIEW.md        editorial review: contradictions found and fixed
BOOK_STYLE.md         house style: markup, labels, register
progress.org          what is written, chapter by chapter (progress.html is its export)
```

Current chapters:

Part I, Learning Ymir:

1. Fundamentals
2. Fundamental types, constants and variables
3. Control flow
4. Functions
5. Compound types and collections
6. Memory, mutability and references

Part II, Programming: thirteen chapters on algorithms, design, concurrency and
networks. The first two, on the cost of a program and on searching and sorting, are
drafted, and the sections of the others are placeholders; see `progress.org`.

Part III, Language specification:

7. Notation
8. Native scalar types
9. Native compound types
10. Control flows
11. Variables and memory management
12. Global constructions
13. Comprehensions
14. Error handling
15. Laziness

Chapters 7 to 14 of Part I are planned, and so are their missing Part III
counterparts; see `BOOK_PLAN.md` and `progress.org`.

## Contributing

- Check each code listing against a current `brokkr` before committing, and run
  `make check`.
- `BOOK_AUDIT.md` lists the known discrepancies between the book and the
  compiler, and the chapters still to be written. Read it before changing a
  listing that fails to compile, because the fix may belong in the compiler.
