# Ymir book — audit, applied fixes, and roadmap

Audit date: 2026-08-08. Second pass the same day (§1.4 onward, plus the tooling
in §3.4) continued the work left mid-flight. Re-audited with `ymirc` on
2026-09-26 (§1.7, and §2 rewritten against it), brought to gyc 1.16 on
2026-12-04 (§1.11), to gyc 1.17 on 2026-12-08 (§1.13), and ported to brokkr
1.18.3 on 2026-12-14 (§1.14).

Reference compiler: the installed `brokkr` (`/usr/bin/brokkr`, 1.18.3) since
2026-12-14. From 2026-12-08 to then it was the installed `gyc` 1.17.0, with
Midgard 4.4.2. From 2026-09-26 to 2026-12-08 it was `ymirc`
(`~/.local/bin/ymirc`), which runs the preview build of `~/ymir/ymir-dev/target`;
§1.7 to §1.12 were measured with it. Until 2026-09-26 it was
`~/ymir/gcc/gcc-install/bin/gyc`, which no longer exists; §1.1 to §1.6 were
measured with it.

Authoritative language reference:
`~/ymir/ymir-dev/repos/brokkr/ymirc/src/ymirc/lexing/keys.yr` (keyword/attribute
enums) and `~/ymir/ymir-dev/repos/brokkr/ymirc/test_resources/**/*.yr` (worked
examples of current syntax).

## Method

Every Ymir listing in `chapters/**/*.tex` is extracted and compiled with
`brokkr -c`, and the programs of `examples/` are linked too. Listings mix top-level declarations with loose "inside
main" statements, so the harness splits them and synthesises a `main`.

The first pass used throwaway scripts. They have since been rebuilt as
checked-in tools — see §3.4 — so the numbers below are now reproducible:

```
make check          # both checkers
make check-refs     # cross-references only
make check-listings # compile every listing
make check BROKKR=/path/to/brokkr   # override the reference compiler
```

### Current numbers

With brokkr 1.22.0, after Part II *Searching and sorting* (2026-12-25):

```
846/846 plain listings compile; 177/177 error demos fail as intended; 508 skipped.
```

With brokkr 1.22.0, after Part II *The cost of a program* (2026-12-25):

```
827/827 plain listings compile; 177/177 error demos fail as intended; 507 skipped.
```

With brokkr 1.22.0, after Part I *Classes* was reworked with figures and the
representation of an object (2026-12-25):

```
807/807 plain listings compile; 177/177 error demos fail as intended; 507 skipped.
```

With brokkr 1.22.0, after Part I *The standard library* (2026-12-25):

```
804/804 plain listings compile; 177/177 error demos fail as intended; 507 skipped.
```

With brokkr 1.22.0, after Part I *Calling C* (2026-12-25). Its Gyllir projects compile
C files, with `c-sources`:

```
765/765 plain listings compile; 176/176 error demos fail as intended; 507 skipped.
```

With brokkr 1.22.0, after Part I *Testing in depth* was reworked with the code
and the memory of the tests and the mocks (2026-12-25):

```
737/737 plain listings compile; 173/173 error demos fail as intended; 505 skipped.
```

With brokkr 1.22.0, after Part I *Tags* was reworked with the code and the memory
of each tag (2026-12-25):

```
735/735 plain listings compile; 173/173 error demos fail as intended; 504 skipped.
```

With brokkr 1.22.0, after Part I *Resources and entities* was reworked with
lifetime figures (2026-12-25):

```
733/733 plain listings compile; 173/173 error demos fail as intended; 504 skipped.
```

With brokkr 1.22.0, after Part I *Testing in depth* (2026-12-25). The harness now
compiles the unit tests and the mocks of a listing too, with `--funittest`; they
were not checked before:

```
730/730 plain listings compile; 173/173 error demos fail as intended; 503 skipped.
```

With brokkr 1.22.0, after the last fragments were given the prototypes they call
and §2.1 items 11 and 12 were fixed (2026-12-25):

```
706/706 plain listings compile; 172/172 error demos fail as intended; 499 skipped.
```

`make check` passes. The figures below are from before.

With brokkr 1.18.3, after sections 1 to 3 of Part I *Error handling* were
revised (2026-12-14):

```
515/521 plain listings compile; 138/138 error demos fail as intended; 473 skipped.
failures by cause:
     6  undefined-symbol
```

The 6 failures are those of §2.3. After the port of 2026-12-14 (§1.14), the
count was 511/517; the 4 more skipped listings than with gyc 1.17 are those of
the new error code pages. The figures below are from before the port.

With gyc 1.17, after *Methods read as fields* was added to *Records*,
*Composition* and *Traits or parent classes* of *Classes* were reviewed,
*Unions* was split from *Enumerations*, and *Members that carry data* was added
to *Enumerations* (2026-12-08, §1.13):

```
511/517 plain listings compile; 138/138 error demos fail as intended; 469 skipped.
failures by cause:
     6  undefined-symbol
```

The 6 failures are those of §2.3. The figures below are from before it.

With `ymirc` built for 1.16, after chapter 9 was split into *Records*,
*Enumerations and unions* and *Classes*, *Designing with types* dissolved into
them, *Resources and entities* added (2026-12-05), the traits of *Records*
split into one listing per idea, and *Enumerations and unions* reviewed section
by section (2026-12-06):

```
495/501 plain listings compile; 138/138 error demos fail as intended; 467 skipped.
failures by cause:
     6  undefined-symbol
```

The 6 failures are those of §2.3. Every program of `examples/records/`,
`examples/enums/`, `examples/classes/` and `examples/entities/` was also run,
and prints what the book shows. The figures below are from before it.

With `ymirc` built for 1.16, after Part I *Memory, mutability and references*
(2026-12-04, §1.12):

```
304/310 plain listings compile; 109/109 error demos fail as intended; 462 skipped.
failures by cause:
     6  undefined-symbol
```

The chapter added 34 listings, 16 of them read from `examples/`, 5 error demos
and 1 skipped fragment. The 6 failures are those of §2.3. The figures below are
from before it.

With `ymirc` built for 1.16, after the 1.16 port (2026-12-04, §1.11):

```
270/276 plain listings compile; 104/104 error demos fail as intended; 461 skipped.
failures by cause:
     6  undefined-symbol
```

Before the port, the same compiler gave 256/277: 1.11 to 1.16 had broken 15
listings (§1.11). One listing moved to the skipped ones, as it needs a
`foo/` directory on disk, and the regenerated error code pages added 104
skipped examples. The 6 failures are those of §2.3. The figures below
are from before it, with the 1.8 compiler.

With `ymirc`, after Part I *Compound types and collections* (2026-09-28, §1.10):

```
271/277 plain listings compile; 104/104 error demos fail as intended; 356 skipped.
failures by cause:
     6  undefined-symbol
```

*Compound types and collections* added 48 listings, 31 of them read from
`examples/`, 8 error demos and 1 skipped fragment, and the decreasing-range fix
of §1.10 one listing in `spec/compound/section4.tex`. The 6 failures are those of
§2.3. The figures below are from before it.

With `ymirc`, after Part I *Functions* (2026-09-27, §1.9):

```
222/228 plain listings compile; 96/96 error demos fail as intended; 355 skipped.
failures by cause:
     6  undefined-symbol
```

*Functions* added 25 listings, 20 of them read from `examples/`, 9 error demos
and 1 skipped fragment. The 6 failures are those of §2.3. The figures below are
from before it.

With `ymirc`, after the compiler error codes were added (2026-09-27):

```
197/203 plain listings compile; 87/87 error demos fail as intended; 354 skipped.
failures by cause:
     6  undefined-symbol
```

The 340 new skipped listings are those of `chapters/appendix/codes/`, generated
from the compiler's `docs/errors/`. Each is a `test_resources/` case that the
compiler's own suite already checks, and many are not standalone units. The
figures below are from before them.

With `ymirc`, after Part I *Control flow* and the Part II *Control flows*
rewrite (2026-09-26, §1.8):

```
197/203 plain listings compile; 87/87 error demos fail as intended; 14 skipped.
failures by cause:
     6  undefined-symbol
```

Every failure is accounted for:

| Class | Count | What it is | Where |
|---|---|---|---|
| `undefined-symbol` | 6 | narrative fragments, relying on code shown earlier in the prose | §2.3 |

Part I *Control flow* added 31 listings and 7 error demos, and the Part II
rewrite 6 listings and 3 error demos. The rewrite also made the 4
`undefined-symbol` fragments of *Control flows* self-contained, hence 6 failures
where there were 10. The figures below are from the re-audit, before either.

With `ymirc`, re-audited 2026-09-26:

```
156/166 plain listings compile; 77/77 error demos fail as intended; 14 skipped.
failures by cause:
    10  undefined-symbol
```

Before this re-audit the harness reported 98/162 with `ymirc`. The twelve
listings gained were all harness artefacts (§1.7): `ymirc` rejects the
`use std::io;` the harness prepends whenever the listing does not need it. One
listing moved from the error demos to the plain listings, where it belongs
(§1.7), hence 163 and 78. Then the book was brought in line with the
compiler on mutable lazy globals (§2.1 item 6): one error demo became a valid
listing, and one listing was added, hence 165 and 77. Last, every
book-vs-compiler conflict was fixed in the book (§2.1): the listings now read
their variables and assert at compile time what the compiler knows, and 43
failures went (53 to 10), for 156/166.

The last classified run with the old compiler (2026-08-09):

```
89/165 plain listings compile; 71/71 error demos fail as intended; 3 skipped.
failures by cause:
    42  unused
    23  undefined-symbol
     5  const-assert
     3  stale-stdlib
     3  other
```

`tools/check_refs.py`:

```
648 labels, 539 distinct references; 0 broken, 17 pending (unwritten material), 0 duplicated.
```

Measured after *Compound types and collections* (§1.10). After *Functions*
(§1.9), it was:

```
605 labels, 514 distinct references; 0 broken, 17 pending (unwritten material), 0 duplicated.
```

At that point `chap:layout` joined the pending list, cited
for the call stack, and the checker now reads the labels of `\lstinputlisting`
too. The counts below are from before the error-code appendix.

```
202 labels, 141 distinct references; 0 broken, 16 pending (unwritten material), 0 duplicated.
```

`sec:pattern_matching` left the pending list as `sec:flow:pattern_matching`
(§1.8). The paragraphs below describe earlier counts.

`sec:lazy:global_variable` was added with the lazy globals fix (§2.1 item 6).
The §2.1 fixes removed the do-while listing and figure, with the figure's only
reference, and added `sec:flow:loop_at_least_once`, its listing, and
`sec:global:assertions`.
After the Part II split (2026-09-26): `chap:Error_handling` left the pending list
as the new `chap:error`, and `sec:flow:dispose_block` and `sec:flow:thread_sync`
went with their sections. The figures below are from before it.

Measured 2026-09-26, after the `fix/tipos` commits were cherry-picked. The
label count fell with the topic-label sweep (`BOOK_STYLE.md` § Labels), and
`sec:external_decls` left the pending list: chapter 5 now defines
`sec:global:external_decls`.

The totals moved with chapter 1's editorial pass (`BOOK_REVIEW.md`): a duplicate
listing was removed, four were added, and the labels and references of the new
§1.1 came with them. The failure breakdown is unchanged.

On 2026-08-08, the 19 pending labels of the time matched the 19 undefined
references in a real three-pass `make refs` build exactly, so the static
checker is trustworthy — and it is far faster than a build.

**The listing totals are not comparable to the first pass's `101/233` and
`113/233`.** The denominator changed for good reasons: the harness now
recognises every error-demo marker the book actually uses (so 70 listings moved
out of "failing" into "correctly failing"), and it counts only listings in Ymir
styles. What is comparable is the failure breakdown, which is now classified
rather than a flat count of 71 "unexplained".

Progress on the LaTeX side:

| | first pass | now |
|---|---|---|
| LaTeX missing glyphs | ~600 → 4 | **0** *(measured by `make refs`, 2026-09-26)* |
| duplicate labels | 1 → 0 | 0 |
| undefined references | 46 → 37 | **0** (+19 for unwritten material) |

---

## 1. Fixes already applied

### 1.1 Language drift in code listings

These were verified one by one against the compiler before changing.

| What | Was | Now | Sites |
|---|---|---|---|
| Class instantiation | `A::new (x)` | `copy A (x)` | 13 |
| Float literals | `8.f`, `12.f` | `8.0f`, `12.0f` | 16 |
| Record declaration | `struct Range {T}` | `record Range {T}` | 1 |
| Union declaration | `@union struct` | `@overlaid record` | 1 |
| Range field | `.contain` | `.contains` | 6 |
| Option field | `let set : bool` | `let hasValue : bool` | 1 |
| `throws` operand | `&EmptyErrOption` | `EmptyErrOption` | 1 |

Notes:

- `struct` is **no longer a keyword at all**. `record` replaced it.
- Unions are now expressed as an `@overlaid record`; there is no `@union`
  attribute (`Attributes` in `keys.yr` is `abstract, final, field, thread,
  overlaid, packed, unsafe, inline`).
- `throws` takes *class types*, not object-instance types, so the `&` is
  rejected. The book was already correct everywhere else (`throws AssertError`).
- Option field naming now matches the surrounding prose, which already said
  `hasValue`.

### 1.2 Genuine typos

- `spec/global/section5.tex` — `println ("In bar")` was missing its `;`.
- `spec/compound/section7.tex` — `let v : i32? = foo ()` was missing its `;`.
- `spec/flow/section3.tex` — `else if count = 10` used assignment, not `==`.
- `course/types/section6.tex` — the comment `// to import \to\` rendered literally
  as `\to\` in the PDF (the listing's `escapechar` is `@`, so the backslashes
  were never LaTeX). Now `// to import 'to'`.

### 1.3 LaTeX build

- **Missing glyphs (~600 → 4).** `\usepackage{times}` selected the legacy Type1
  `ptm` family, which has no glyph for `’` (U+2019), `—` (U+2014) or `‑`
  (U+2011) — all common in the prose. Replaced with a fontspec-selected
  Unicode-complete Times clone (`\setmainfont{TeX Gyre Termes}`,
  `\setsansfont{TeX Gyre Heros}`).
- **`~` rendered blank in 62 places.** `\mtilde` and the `coloredverbatim`
  listing style mapped `~` to `\texttildelow`, i.e. U+02F7, which the mono font
  lacks. Both now use `\textasciitilde`. This affected every shell prompt
  (`alice@dev:~$`) and every use of Ymir's `~` concatenation operator.
- **Duplicate label.** A stray `\label{tab:integer_ranges}` in
  `course/types/section5.tex` (copy-paste into the float-representation table, which
  already carries `tab:(chap2):float_mem_repr_ex` in its caption).
- **π dropped in prose.** `\tokennolst` sets its argument in `\ttfamily` with no
  `literate` mapping; changed that call site to `\ensuremath{\pi}`.
- **Missing chapter labels.** Added `chap:compound` (ch4), `chap:variables` and
  `chap:memory_management` (ch6), `chap:control_flows` (ch7). These were
  referenced but only `chap:chapN` labels existed.

### 1.4 Second pass — cross-references (was §2.1)

All eight repairs listed as "mid-flight when interrupted" are applied:

| File | Change |
|---|---|
| `spec/compr/section1.tex` | Added `label=lst:(chap7):compr_two_loops` to the "Using two loops" listing |
| `spec/compr/section1.tex` | Caption of `list_compr_tuple_create_yil` now cross-refs `list_compr_tuple_create`, not `..._iter` |
| `spec/flow/section4.tex` | `lst:simple_do_while_loop` → `lst:(chap7):simple_do_while_loop` |
| `spec/flow/section4.tex` | `lst:while_let_rewritten` → `lst:(chap7):while_let_rewritten` |
| `spec/flow/section5.tex` | Added `\label{sec:for_loops}` beside `\label{sec:for_loop}` |
| `spec/memory/section4.tex` | Ref `lst:result_copy_v_ref_array` → `lst:(chap6):...` |
| `spec/memory/figures/ref_param_array.tex` | Def `fig:example_call_ref_array` → `fig:(chap6):...` |
| `spec/compound/section5.tex` | Ref `fig:data_repr_array` → `fig:(chap4):...` |

Also normalised the singular/plural split flagged in the old §3.1:
`chap:custom_type` → `chap:custom_types` (2 sites, `spec/global.tex` and
`spec/compound/section7.tex`). **Plural is now the one true spelling.**

Result: **zero** broken references. The only unresolved ones are the 19 that
point at unwritten chapters and sections, now listed explicitly in
`tools/pending_labels.txt` so the checker can distinguish "not written yet"
from "typo".

### 1.5 Second pass — listing and markup fixes

- **`style=coloredVerbatim` was never defined.** Five listings
  (`course/types/section2.tex` ×2, `course/types/section3.tex`, `course/types/section5.tex`
  ×2) asked for a style with a capital V; only `coloredverbatim` exists in
  `special_header.tex`. Corrected. This was silently costing those five
  listings their syntax highlighting.
- **`@union` in the highlighter.** `special_header.tex` still listed `@union`
  as a keyword after §1.1 removed it from the language. Now `@overlaid`.
- **`spec/error/section1.tex`** — the scope-guard example declared
  `fn foo ()-> i32 throws AssertError` with a body of only `// ...`, so it
  returned void *and* never threw. Body is now
  `throw copy AssertError ("foo failed");`, which satisfies both. Kept to one
  line deliberately: the surrounding prose refers to lines 10, 12 and 14 of that
  listing, so the line count must not shift.
- **`spec/compound/section5.tex`** — `[foo () for i in 0 .. 4]` → `for _ in`. See the
  compiler bug in §2.2 item 5: the unused `i` poisoned the whole expression's
  type to `error`, so the following `a [0]` failed to index. `_` is correct
  current style regardless of whether that bug is fixed.
- **`spec/compound/section7.tex`** — the polymorphic-option example bound
  `Ok (a : &A)` inside `match a`, shadowing the `a` it was matching on. Renamed
  the binding to `x`.
- **`spec/compound/section7.tex`** — one error demo was marked `// no, inner value is
  not mutable`, a spelling nothing else in the book uses. Now `// not allowed,
  ...`, so the harness recognises it.

### 1.6 Second pass — the remaining π glyphs, root-caused

The first pass guessed the listings `literate` mapping for π "is not firing in
every context". The real cause is worse and worth writing down:

**`listings`' `literate` does not fire for *any* non-ASCII character in this
setup.** It was verified with a minimal document (`listings` + `fontspec` only,
no book preamble): with replacements set to plain ASCII text, neither `π` nor
`Ω` is substituted. `Ω` merely *looked* like it worked because Latin Modern Mono
happens to contain Ω, so no "missing character" was ever logged. ASCII literate
entries — including the `~` fix in §1.3 — do work.

Ruled out along the way: entry ordering, `extendedchars=true`, `$\pi$` vs
`\ensuremath{\pi}`, `siunitx`, and a codepoint mismatch (both source and key are
byte-identical `cf 80`).

All three logged π misses came from the single listing at
`spec/scalars/section3.tex:80`; the `\token{'π' + 501u32}` in the prose at l. 232
already rendered fine, because `\lstinline` tokenises its argument in the
surrounding text font, which has π.

The fix uses the convention the book already established for exactly this
problem in `course/types/section6.tex` — an `escapechar` escape:

```latex
\begin{lstlisting}[style=coloredverbatim, escapechar=@]
let d = '@\ensuremath{\pi}@'c32;
```

Verified to render with zero missing characters in isolation, and confirmed by
a full `make refs` rebuild on 2026-09-26. That rebuild also caught a missing
`;` (U+003B) in `nullfont` that was not a font problem at all: a stray `;`
after the `\gearicon` call in `course/basics/figures/compilation_chain.tex`, typeset
as text inside the `tikzpicture`. Removing it brought the count to 0.

`tools/check_listings.py` understands this convention: an escape between single
quotes is replaced with a placeholder character rather than deleted, so
`'@\ensuremath{\pi}@'c32` still extracts as a valid character literal.

**This makes the mono-font question in the old §2.3 more pressing, not less.**
Since `literate` cannot rescue non-ASCII glyphs at all, every such character in
a listing must be hand-escaped forever, or the mono font must be changed. A
global `\setmonofont{DejaVu Sans Mono}` would cover π, Ω *and* the box-drawing
characters in `bashVerb` (currently hand-mapped to `\textSF*`) — but it changes
the look of every listing in the book. That is an aesthetic call for the author.

### 1.7 Re-audit with `ymirc` (2026-09-26)

Harness (`tools/check_listings.py`):

- **Its own `use std::io;` is dropped when unused.** The harness prepends it
  so that listings can call `println` without importing it; `ymirc` rejects a
  `use` that resolves nothing (E3038), which failed 12 listings that print
  nothing. When the compiler reports that line, the unit is rebuilt without it.
  A `use` the listing writes itself is still checked, as class `unused-use`.
- **An escape inside a string literal keeps its text.**
  `"@\korean{\color{...} 안녕하세요 세계}@"` has nested braces, so the escape
  was deleted and the string became `""`, which made
  `assert(utf8_str.len == 22)` fail at compile time (`course/types/section6.tex`
  l. 168). The book's 22 bytes and 8 characters are right.
- **Error demos are recognised by their style only.** See §2.3.

Book:

- `spec/compound/section7.tex` l. 28: a valid listing badged *Invalid Ymir*
  since the 2026-08-09 conversion (commit `cfd1c43`), because its comment
  `// create an error option value` matched the old `// error` marker. Back to
  `style=coloredverbatim`. It compiles once its variables are used.
- `spec/memory/section2.tex` l. 96: `mod foo;` opened a listing meant as the
  module `foo`, which is `in foo;` everywhere else in the book. `mod foo;`
  declares a *child* module, and the compiler rejected the file as importing
  itself, before reaching the shadowing error the listing demonstrates. With
  `in foo;` it gives that error (E4199).
- `spec/lazy/section1.tex` l. 165: the error demo's `fn main() {}` closed
  `main` before its body. Now `fn main() {`; both highlighted lines still fail
  as shown (E4154).
- Mutable lazy globals: §2.1 item 6.

### 1.8 Control flow, both parts (2026-09-26, BOOK-7)

Part I gained *Control flow* (`chapters/course/control`, `chap:control`), and
Part II *Control flows* was rewritten as a specification. Every Part I listing
was compiled **and run** with `ymirc`; the terminal transcripts in the chapter
are its output. Every claim of the Part II rewrite, and every diagnostic code in
its tables, was checked by a direct test.

Harness (`tools/check_listings.py`):

- **A highlight with escaped braces lost its text.** `@\hb{if c \{ 1 \}}@`
  did not match the escape pattern, which allowed no brace in the argument, so
  the whole escape was deleted, and the listing lost the code it highlights. A
  correction such as `@\hcb{else \{ ... \}}@` then made a valid solution fail
  (`course/control/section9.tex`), and an error demo could fail for the wrong
  reason. The argument may now hold `\{`, `\}`, `\%`, `\_`, `\&`, `\#`, `\$`,
  which are unescaped. No other listing changed outcome.

Book:

- New listing style `grammarVerb`, badged *Grammar*, for grammar productions
  (`BOOK_STYLE.md` § Listings). The two productions of
  `spec/memory/section2.tex` moved to it from `bashVerb`.
- `spec/flow/section6.tex` (was `section5.tex`): the prose cited the loops of
  `lst:flow:ref_value_iter_ex` as lines 2, 5, 10 and 13; they are on lines 2,
  6, 11 and 15.
- The 4 `undefined-symbol` fragments of *Control flows* (`cond`, `foo`, `x`)
  now declare what they use.
- `\token` dropped the space after a closing string quote: `"no" \}` printed
  as `"no"}`, and `"zero" - 1` in `spec/flow/section7.tex` as `"zero"- 1`. The
  argument reaches `\lstinline` already tokenized; `keepspaces=true` in the
  macro fixes every occurrence.

Compiler behaviour found while writing, for the compiler's authors. The book
documents each as it is, and none blocks a listing.

- **`[x]` in a pattern is `x`.** Square brackets around a single pattern with
  no comma group it, as parentheses do, so `[x]` binds the whole value and no
  pattern matches an array of exactly one element. `(x,)` exists for tuples;
  arrays have no equivalent. Probably unintended.
- **A single-expression match arm reads into the next arm.** In
  `match t { (0, _) => 0 (x, y) => x + y }` the body `0` and the next pattern
  parse as the call `0(x, y)`; a pattern starting with `-` continues the body as
  a subtraction. The grammar has no separator between arms, so the fix is a
  block or a `;`. Documented in `sec:flow:pattern_matching`.
- **An irrefutable `while let` pattern** reports E4100, "infinite loop with
  always true test", where `if let` reports E4268. Consistent in effect, but the
  message names a test the source does not have.
- **Code after a `loop` with no `break`** is not reported as unreachable, where
  code after `break` or `return` is (E4260).
- **`std::io::read!i32`** returns `0` when the input is not a number, and on end
  of input. A loop that reads until a condition holds then spins forever when
  stdin closes. Part I says the first; the second is only a hazard for anyone
  scripting the chapter's programs.

### 1.9 Part I *Functions* (2026-09-27, BOOK-17)

Part I gained *Functions* (`chapters/course/functions`, `chap:functions`), and
the book gained `examples/`: the complete programs of the course, read by the
book with `\lstinputlisting` and published as a zip archive with each release.
Every listing was compiled **and run** with `ymirc`, and every error demo was
checked to fail on the error its prose names.

Harness:

- `tools/check_listings.py` checks a `\lstinputlisting` with the file it reads,
  reports a missing one as `missing-file`, and compiles each example file that
  no listing shows.
- It honours any `escapechar`, not only `@`. A listing that shows a parameter
  declared `@name` escapes with `|`, since `@name: i32, @` reads as an escape
  (`BOOK_STYLE.md` § Listings). The Part II listings escaped with `$` are now
  stripped as well; no outcome changed.
- `tools/check_refs.py` reads the `label=` of a `\lstinputlisting`.
- `tools/check_listings.py` compiles with `gyc -c` instead of `-fsyntax-only`,
  so the errors raised after validation are caught too, and links each program
  of `examples/`. No outcome changed.

Compiler behaviour found while writing, for the compiler's authors. The book
documents each as it is.

- **A parameter with a default value is passed by name only**, and one declared
  `@name` must be named (`function/test22.yr`, `test23.yr`). Part I says both;
  Part II `sec:global:function_parameters` does not mention `@name`, nor that a
  positional argument never fills a defaulted parameter.
- **A suffixed literal adapts to any parameter.** `describe(12i64)` calls
  `describe(x: i32)`, and `show(12u16)` is ambiguous between `show(x: i64)` and
  `show(x: u64)`, while a variable must have the parameter's type exactly.
  Probably unintended; the book shows only unsuffixed literals.
- **Overloads that differ only by their result type** report E4023, colliding
  definitions, and each call E4280, multiple candidates.
- **Unbounded recursion** is not diagnosed. It ends in a segmentation fault
  (about 130,000 frames for a `println` and a call), and output buffered for a
  pipe is lost; on a terminal the lines printed before the crash are shown.

### 1.10 Part I *Compound types and collections* (2026-09-28, BOOK-20)

Part I gained *Compound types and collections* (`chapters/course/collections`,
`chap:collections`), with its programs in `examples/collections/`. Every listing
was compiled **and run** with `ymirc`, and every error demo was checked to fail
on the error its prose names. It teaches maps, which Part II does not cover yet
(`BOOK_PLAN.md`, friction 2).

**`in` works on slices and arrays** (`7 in primes`), since YMI-175. The first
draft said it did not (E4224, from an older `ymirc`); Part I now teaches it
with ranges and maps. It finds an element, not a sub-slice: `"lo" in "hello"`
is still E4224.

Part II conflicts found while writing, **fixed** (confirmed by the author, and
by the compiler's `RangeType`, `semantic/generator/type/native/compound/range.yr`,
whose bounds and step are integers):

- **A range literal cannot decrease.** Its step is always 1, so `7 .. 0` is
  empty, and a decreasing range is written `(0 .. 7).reverse()`
  (`lit_ranges/test14.yr`). `spec/compound/section4.tex` said a literal whose
  bounds are in decreasing order counts down, with a negative step, and its
  § Range iteration listing iterated `7 .. 0` from 7 down to 1;
  `spec/scalars/section1.tex` gave `34 .. 12` as its example of `..`, and said
  a range can be ascending or descending depending on its operands. Both now
  describe `reverse`, the listing iterates `(0 .. 7).reverse()` and shows
  `7 .. 0` empty, and the example is `12 .. 34`. Part I *Control flow* already
  taught `reverse`.
- **Character ranges do not exist.** `'a' ... 'e'` and `'a'c32 .. 'e'c32` are
  refused with E4224, "undefined operator ... for types c8 and c8". The Range
  item of the character binary operators (`spec/scalars/section3.tex`) is
  removed, and `spec/compound/section4.tex` no longer lists characters among
  the inner types of a range, nor their step type.
- **Floating point ranges do not exist** either: `0.0f .. 1.0f` is refused with
  E4224. The Range item of the float binary operators
  (`spec/scalars/section2.tex`) is removed, and `spec/compound/section4.tex`
  now says that only integer types make a range. Part I never used either.

Compiler behaviour found while writing, for the compiler's authors. The book
documents each as it is.

- **`read!i32` leaves the rest of the line unread**, so a `read!{[c8]}` after
  it returns an empty line at once. The programs of Part I never mix the two;
  the caution box that warned about it was removed in review, as out of place.
- **The slice pattern `[x]` fits any slice** and binds `x` to the whole slice,
  so every arm after it is E4259 (YMI-176). Patterns of two elements or more,
  and `[first, rest...]`, work. Part I avoids `[x]`.
- **`for x in s if c { ... } else { ... }` compiles.** The author's intent is
  that such an `if` takes no `else`; Part I teaches the form without one, and
  does not claim that the compiler refuses it.
- **`expand s[n .. n + 3]` is E4257** although the part always has 3
  elements: only constant bounds are accepted (YMI-177). Part I says the
  bounds must be known while compiling.
- **`[v ; n]` computes `v` once and repeats it**, so
  `copy [copy [0 ; cols] ; rows]` is `rows` times the same row, and writing
  `grid[1][2]` changes every row; `dcopy` gives distinct rows. Part I builds a
  slice of slices with a loop, and warns against the short form in a caution
  box that forwards to the next chapter.
- **A map's value iterator cannot be mutable**: `for _, dmut v in alias m` is
  E4137 and `ref` is E4240. Part I changes values through `m[key]` inside the
  loop, which works.
- **Two arms run together** when an arm is a bare value and the next pattern
  starts with `(` (§1.8). The message, E2009 "read (, but expected {", points
  at the `fn` of the enclosing function, not at the arms (YMI-178). A `;` after the value
  is not a fix, since the arm's value becomes `void`; braces are. By
  convention, a `match` has braces on all its arms or on none.
- **An array index out of bounds** is reported as "slice access, index overflow"
  (E4005), for arrays as well.
- **Assigning to an entry of a map declared `let` or `let mut`** reports E4151,
  "not a lvalue", where an element of such an array or slice reports E4082,
  "left operand of type T is immutable", which names the fix better.
- **`where` cannot name a variable**: `let where = ...` fails to parse (E2007),
  although `where` is not in `keys.yr`.

---

### 1.11 Port to gyc 1.16 (2026-12-04)

`ymirc`, rebuilt from the bootstrap head of 2026-12-04 (it still prints
1.15.0), broke 15 listings that compiled under 1.8. All are fixed, each against
the compiler's `docs/errors/` page and `test_resources/`:

- **9 listings declared `dmut` and never mutated** (E4329, a warning that
  stops the compilation since 1.11). Where the listing shows that `dmut` data
  moves without an explicit `alias` (`spec/flow/section3.tex`,
  `spec/flow/section4.tex`, `spec/memory/section6.tex`,
  `spec/global/section4.tex`, `spec/error/section2.tex`), it now writes through
  the variable. Where the variable is only read (`spec/compr/section1.tex` ×3,
  one in `spec/global/section4.tex`), it is declared with `let`.
- **2 `mod` declarations had no root** (E2019, since 1.11): §2.1 item 8.
- **3 listings used std 3 module paths** (§2.2).
- **1 listing recursed through default values** (E4340, since 1.11): §2.1
  item 10.

The harness also learnt two retries (§3.4). `GYC_VERSION` is now 1.16.0 and
`GYLLIR_VERSION` 1.15.0. The preamble no longer says the standard library
shares the language's version number (Midgard is at 4.x). The error code pages
were regenerated: 100 new codes, 3 retired (E3002, E3013, and E4282, "`await`
not supported"), and five new themes in `tools/error_themes.txt` (versions,
the collector and `@nogc`, tags, pragmas, async).

### 1.12 Part I *Memory, mutability and references* (2026-12-04, BOOK-21)

Drafted on 2026-09-29 against gyc 1.8 (PR #17), merged into master after the
1.16 port. Checked with `ymirc` on the merge: every error demo was compiled and
fails with the code its prose quotes, every code quoted in prose was compared
with the compiler's `docs/errors/` page, and the 16 programs of
`examples/mutability/` were run and their output compared with the
transcripts the chapter prints (`life.yr`'s elides generations 2 and 3 on
purpose). Two fixes:

- The `dcopy cube` listing of `section6.tex` declared `cube` `dmut` and only
  read it (E4329, since 1.11): it is now a `let`.
- `section9.tex` quoted E4247 as "aliasing the value \<\> to create a constant
  borrowing is prohibited"; the message is "aliasing the value **of type** \<\> …".

The chapter does not yet teach what 1.11 adds to its subject (`BOOK_PLAN.md`,
order of work, step 3).

### 1.13 Port to gyc 1.17 (2026-12-08)

The installed `gyc` 1.17.0 (Midgard 4.4.2) is now the reference compiler, and
`GYC_VERSION` is 1.17.0. One listing broke: the array of `Time` objects in
`examples/patterns/clock.yr` built them without `copy`, which E4405 ("creating
an instance of class \<\> on the stack is prohibited") now refuses wherever a
class is constructed. Each element is now a `copy`. The error code pages were
regenerated: E4404 (an operator undefined for a member of a union) and E4405
are new, and the E3012 page explains a `use` of a module declared without `pub`.

### 1.14 Port to brokkr 1.18.3 (2026-12-14)

`brokkr` 1.18.3, the compiler with an LLVM backend that replaces the GCC-based
`gyc`, is now the reference compiler. `YMIR_VERSION` (formerly `GYC_VERSION`)
is 1.18.3, typeset by `\ymirversion`, and `GYLLIR_VERSION` is 1.19.0. The
standard library ships with the compiler, under its version
(`/usr/include/ymir/1.18`). The `brokkr` package removed the Midgard 4.4
runtime that `gyc` 1.17 links with: `gyc` no longer builds a program, and 216
listings failed to link before the switch.

- **Every `match` complete** (YMI-348). E4406 replaces E4123 and E4318,
  whatever the arms produce. The rule is taught with the first `match`
  (Control flow), and in Pattern matching § Handling every case and Part II
  *Control flows* § Value and type, which now lists unions and options. Three
  listings broke: the slice patterns of `examples/collections/sequence.yr` end
  with `_` (the compiler does not count lengths), the extractor of
  `examples/patterns/clock.yr` gets a `_` arm, and the option match of Part II
  *Native compound types* an `Err()` arm. Every quoted E4123 and E4318 message
  is now the E4406 one; the demos highlight `match`, where E4406 points.
- **Options keep their errors** (YMI-347). `"12".to!i32()?` is a
  `(i32 throws CastFailure)?`, so `Ok(v)` and `Err(e: &CastFailure)` cover it,
  and the `_` arms after them in `examples/exceptions/options.yr` and
  `solutions/divide.yr` were refused with E4259. Error handling § From
  exceptions to options names the type. The rest is §3.2.
- **Gyllir 1.19** refuses the manifest key `compiler`: removed from the seven
  manifests of `examples/modules/`, and from the prose of Program structure.
  The harness pins the compiler with a `[compiler]` table holding `bin`.
- **Commands**: `brokkr` wherever the book ran `gyc`, `--funittest` and
  `--nostdinc` as `brokkr --help` spells them. Part II § Unit tests showed a
  test runner older than the one of Part I; its transcript is the current one.
- **Error codes** regenerated: 451 live and 68 retired. New: E2026 and E2027
  (postfix keywords), E2028 and E2029 (`Ok` and `Err` keywords), E4406, E4411
  (canonical `throws` list).
- **Textual YIL.** `brokkr` 1.22.0 writes the text dumps (`.ydump-sem`,
  `.ydump-yil`, `.ydump-decls.*`) with `-fdump-ymir`. Memory layout shows it
  since 2026-12-25. Open: Part III *Global constructions* § Modules still shows
  `gyc -fdump-ymir`.
- **Library issues noticed** (std 1.22.0, 2026-12-25), each with a warning in Part I
  *The standard library* to remove once fixed: `findSorted` panics on an empty slice
  and on a value below the first one (`r = m - 1` with `m == 0`,
  `std/algorithm/searching.yr`, YMI-515); `Duration.allMillis` and `allMicros` leave out the whole
  weeks by design, against an overflow of the `u64` (`std/time/dur.yr`, YMI-514).
- **Compiler issue noticed**: `brokkr x.yr lib.c -o x` passes `x.yr` to the
  linker as a script. Compiling `lib.c` with `-c` first, as Part II does,
  works.
- **Compiler issue noticed** (YMI-406): with `-g`, a stack trace gives line 0
  to the caller when the call takes a variable and is the value of a block
  guarded by `catch`. `examples/exceptions/money.yr` shows it; the book prints
  the trace of `here.yr` instead, whose lines are right.
- **Compiler issues noticed** (brokkr and ymirfmt 1.22.0, macros): a macro whose
  body calls the macro itself without end crashes the compiler with a
  segmentation fault, where a diagnostic is expected; and `ymirfmt` loses the
  indentation of the rules of a `macro` and joins its closing braces (`}}`).
  `tools/format_listings.py` leaves the sources with macros alone.
- **Compiler issue noticed** (brokkr 1.22.0, contracts): with `-g`, the stack
  trace of a broken `requires` gives the line of the clause to the caller,
  where the line of the call is expected (`examples/contracts/share.yr` prints
  `share::main` at line 4, not 11). The book says that the trace names the
  caller, and does not print it.

## 2. Conflicts, drift and non-issues

### 2.1 Book vs. compiler — all resolved (2026-09-26, 2026-12-04)

**The compiler is the source of truth** (author's decision, 2026-09-26): where
the book and `ymirc` disagree, the book is wrong. Every conflict found by the
audits was a case of the book documenting behaviour `ymirc` does not have, each
confirmed by direct test. All are now fixed in the book.

1. **`do`/`while` loops do not exist** (`do` is not a keyword). The do-while
   subsection of `spec/flow/section4.tex` and its figure are gone; a
   subsection *Loops entered at least once* shows the `loop` + `break` form
   instead, and §While loop value no longer mentions do-while. The Part I
   keyword list (`course/types/section1.tex`) is now the compiler's
   `ForbiddenKeys`: `do` removed; `_`, `async`, `await`, `continue`, `self`,
   `super`, `template`, `yield` added.
2. **Brace-less function bodies are rejected.** `spec/global/section2.tex`
   §Body now says a body is a block, braces mandatory.
3. **List comprehension over a tuple** — implemented by the compiler; nothing
   to change.
4. **`assert` on a compile-time constant is an error** (E4269, "useless runtime
   assertion"). The compiler's own advice is `cte assert` for a compile-time
   check. `spec/global/section3.tex` gains §Assertions
   (`sec:global:assertions`), which specifies both, and the 5 listings now use
   `cte assert`, or `println` in Part I, which has not met `cte`. The YIL after
   `spec/compound/section3.tex` l. 218 lost its runtime `abort` lines
   accordingly.
5. **An unused variable is refused** (E4038; without `-g`, a warning with it), and so is a `use` that
   resolves nothing (E3038). The spec already said so
   (`sec:memory:unused_variables`: `_a_`, `_`, or a statement using the
   variable). Part I now says it too, in `course/types/section2.tex`. The 33
   listings read their variables, mostly by printing them; the two `use`
   listings of `spec/global/section1.tex` now use what they import. Where a
   binding was only there to show a pattern, it became `_`
   (`spec/compound/section7.tex`, polymorphic option). One listing prints
   `typeof(x)::typeid` to show the type of a loop value
   (`spec/flow/section3.tex`).
6. **Mutable lazy globals are allowed.** Fixed in the book earlier the same day:
   `spec/lazy/section1.tex`, `spec/global/section5.tex`, `section6.tex`,
   `spec/memory/section2.tex`.
7. **Mutable iterators are allowed in comprehensions.** The error demo of
   `spec/compr/section1.tex` §Mutable and reference value iterators is now a
   valid listing of a mutable iterator, and the rule follows `for` loops.
8. **A `mod` declares where its file is** (1.11, YMI-195): `mod ::bar;` for a
   child, `mod .baz;` for a sibling, and a bare `mod bar;` is E2019.
   `spec/global/section1.tex` § File module said the compiler looked for both
   files and refused the declaration when both existed; it now gives the two
   roots, and its listings use them. Module names are unchanged (`foo::bar`,
   `baz`), checked on a two-file package.
9. **Mutability declared and never used is refused** (1.11, E4329). §1.11.
10. **A default value cannot call its own function**, directly or through the
    default value of another function, even with the parameter given
    (`bar(a-> 1)`): E4340, "used before its prototype is validated".
    `spec/global/section2.tex` § Recursive optional parameter presented
    `bar(a-> 1)` as the fix; it now says the prototypes form a cycle, and shows
    instead a default value calling a function whose body calls back, which
    compiles and prints 14.
11. **Guards count towards a complete `match`** (YMI-405), over an integer, a
    character or a `bool`: comparisons with a value known at compile time, joined
    by `&&`, `||` and `!`. `true` and `false` complete a `match` too. Fixed in
    `course/patterns/section4.tex`, exercise 2 of `section8.tex`, and
    `spec/flow/section7.tex`. Floats, computed guards and calls count for nothing.
12. **Only a range written in the index, with `..`, takes a part of an array or a
    slice** (E4432, E4433). Fixed in `course/collections/section4.tex` and
    `spec/compound/section5.tex`: `a[r.fst .. r.scd]` for a range `r`.
13. **`a = a ~ x` is an append**, compiled as `a ~= x`: it writes in the room left
    in the block. A chain, `a = a ~ x ~ y`, and a concatenation stored elsewhere,
    `let b = a ~ x`, make a new slice each time. Fixed in
    `programming/cost/section3.tex` and exercise 6 of `section7.tex`.

Also a compiler bug (1.22.0): a mock without a body of a function returning a
`dmut` value, such as `__mock Read for std::fs::readFile;`, is refused with E4045
inside the code generated for the mock.

Also suspected compiler bugs (1.22.0), described as they behave in
`course/entities/section4.tex` and `section5.tex`: when the constructor of an
entity throws, the entities already built in its fields are not destroyed; and
`a = f(move a)` destroys the value of `a` before evaluating the right side, so
the destructor of that value runs twice. If either is fixed, remove its caution
box.

Still a compiler bug, reported here for the compiler's authors: an unused
iterator poisons the type of the enclosing expression. In
`let a = copy [foo () for i in 0 .. 4]; a [0]` the unused `i` makes `a`'s type
`error`, and the first error reported is "the index operator is not defined for
type error and {i32}", on the wrong line.

### 2.2 Standard library drift — resolved (2026-09-26)

`ymirc` ships its own standard library, so the stale `/usr/include/ymir/1.2/`
problem of the first audit is gone; the `stale-stdlib` class is still in the
harness but matches nothing.

Std 4 (Midgard 2.0 onward) keeps one type per module and makes those modules
private, the parent re-exporting the type: `std::fs::File`, `std::fs::Path`,
`std::fs::FsError`, `std::conv::CastFailure` (2026-12-04). The exit guard
listing of `spec/error/section1.tex` now writes `use std::fs;`, the `main` of
`spec/global/section2.tex` `use std::{io, conv};`, and the `use` tree of
`spec/global/section1.tex` reads a file through `std::fs` and encodes it with
`std::encoding::{base64, hex}`, whose submodules are still public.

Before that, the one listing using an API that no longer existed, the exit guard closing a
`File` (`spec/error/section1.tex`), imported `std::fs::{file, path, errors}`,
creates the file from a `Path`, and calls `write` and `close` with `:.`, which
the prose introduces in one sentence and defers to Custom types. Run with
`ymirc`: the write after `close` throws `FsError (FILE_CLOSED)`, as the comment
says.

### 2.3 Known non-issues

For future audits, these all *look* like failures but are not:

- **Narrative fragments** referring to symbols defined in the prose fail with
  `undefined symbol`. None is left (2026-12-25): declare the function the fragment
  calls (`fn foo()-> i32;`), or, when that is not possible, write
  `%% check: skip` above it.
- **2 listings need Ymir 1.19** (2026-12-14): the two parts of
  `examples/exceptions/parse.yr` (Error handling § Options that keep their
  errors) build options with `Ok(v)` and `Err(e)`, which `brokkr` 1.18.3 does
  not know (`undefined symbol`, YMI-398). They compile once 1.19 is the
  reference compiler; a twin written with `v?` and a throwing call in place of
  the constructors gives the transcript of the book.
- **An error demo can fail for the wrong reason.** The harness only checks
  that it fails. Each error demo was checked by hand on 2026-09-26: all but
  the following fail on the error they show.
  - `course/types/section6.tex` l. 33: the emoji inside `'...'` is an escape,
    replaced by the placeholder `?`, so the harness sees a valid literal and
    only an unused variable. The real character gives the intended E4115
    "malformed literal, number of c8 is 4".
  - `spec/error/section1.tex` l. 76 fails on the fragment symbol `foo`, and
    once `foo` is declared, on the unused `a`: both stop the compiler before the
    intended error. With `a` used inside the guarded scope, it gives the error
    it shows, `a` undefined in the exit guard.
  - `spec/compr/section1.tex` l. 62 failed only on an unused variable; the
    error it showed no longer exists, and it is now a valid listing (§2.1
    item 7).
- Module examples (`in foo;`) require the file to actually be named `foo.yr`,
  and `in` must precede everything — including any `use` a harness prepends.
  The harness handles this by naming its temp file after the declared module;
  a module in a *subdirectory* (`spec/global/section1.tex` l. 48) still cannot be
  checked and is marked `%% check: skip`.
- **Error-demo markers are standardised** (2026-08-09). A listing whose code
  must not compile carries `style=coloredverbatimError`, which is also what puts
  the *Invalid Ymir* badge on it in the PDF; all 71 were converted. The old
  spellings (`// error`, `// not allowed`, `// forbidden`, the captions
  `Invalid` and `Ymir program with errors`) remain useful on the *line* that is
  at fault. See `BOOK_REVIEW.md`. Since 2026-09-26 the harness no longer reads
  them: the conversion had badged one valid listing whose comment mentions an
  "error option value" (`spec/compound/section7.tex` l. 28), and matching the
  old spellings kept counting it as an error demo.
- The keyword list in `course/types/section1.tex` matches the compiler's
  `ForbiddenKeys` since 2026-09-26 (§2.1 item 1).

### 2.4 YIL listings are not checked

The YIL listings (`lyilVerb`, `myilVerb`) are written in an older form of YIL
than `ymirc` emits (`frame : main::main` where `ymirc` writes mangled names,
e.g. `frame: _Y6test114mainFZv` in the compiler's `global/test11.yil`), and
nothing compares them with the compiler's output. They illustrate the lowering
rather than reproduce it, but a reader who runs `-fdump-ymir` will not find the
same text. Unchanged by this audit.

---

## 3. Roadmap — what the book is missing

### 3.1 Chapters the book already promises but does not contain

**Superseded** 2026-12-23: every chapter below now has a placeholder page, so
its label resolves; `progress.org` lists them. Only the sections at the end are
still pending.

These were live `\ref`s that resolved to nothing, so the book itself named them.
The list is maintained as `tools/pending_labels.txt`; delete a line there when
the material lands and `check_refs.py` starts enforcing it.

| Label | Refs | Subject |
|---|---|---|
| `chap:conditional_compilation` | 3 | `__version`, `cte`, `__pragma` |
| `chap:custom_types` | 4 | user-defined types (spelling now normalised, see §1.4) |
| `chap:structures` | 2 | `record` / `entity` |
| `chap:std_and_core_runtime` | 2 | the standard library and runtime |
| `chap:templates` | 3 | `{T}` templates, `of` / `over` / `impl` specialisation |
| `chap:macros` | 1 | `macro`, the macro rule keys |
| `chap:documentation` | 1 | doc comments, `-fdoc` |
| `chap:layout` | 1 | memory layout and execution: the call stack, cited by Part I *Functions* |
| `chap:type_and_values` | 1 | "all expressions and statements" — ambiguous, may map to an existing chapter |

`chap:Error_handling` (4 refs) left this table on 2026-09-26: the Part II split
created the chapter as `chap:error`, from the scope-guard and exception sections
of *Control flows*.

Unresolved section refs pointing at unwritten material:
`sec:impl_lazy_closure` (3), `sec:pragmas`,
`sec:string_lit`, `sec:function_overloading`, `sec:mutable_parameter`,
`sec:mut_ret_param`, `sec:class_override_for_loop`,
`sec:class_override_lst_compr`.

### 3.2 Language features implemented but undocumented

Found by diffing `keys.yr` against the book's keyword list. The features
added by 1.9 to 1.16 (async, tags, mocks, `let ... else`, extractors, impls
outside the type, …) are placed chapter by chapter in `BOOK_PLAN.md`,
"Ymir 1.16".

- **`async` / `await` / `yield`** — present in the compiler
  (`syntax/expression/control/await_.yr`, `syntax/expression/instruction/yield_.yr`).
  Entirely absent from the book. Needs a concurrency chapter alongside the
  existing `spawn` / `atomic` / `future` keywords, which are also only listed,
  never taught.
- **`:.`** — the alias operator: calls a method that mutates its receiver
  (`file:.write (...)`). Used once (`spec/error/section1.tex`, §2.2) with a
  one-sentence explanation that defers to Custom types, where it belongs.
- **`@name` parameters** — a parameter that can only be passed by name.
  Taught by Part I *Functions* (`sec:functions:named_arguments`) since
  2026-09-27; Part II does not mention it yet.
- **`typeid`** — `T::typeid` names a type as a string. Used once, to show the
  type of a loop value (`spec/flow/section3.tex`); see Compile-time reflection
  below.
- ~~**`continue`**~~ — documented since 2026-09-26: Part I *Control flow*
  § Repeating, Part II *Control flows* § Infinite loop (`sec:flow:continue`).
- **`self` / `super`** — reserved, and needed for the classes/inheritance
  material that chapter 7 already uses (`class B over A`).
- **`template`** — reserved; relates to `chap:templates`.
- **`_`** — reserved (wildcard); used in listings but never introduced. This is
  now more urgent: §1.5 introduced another use of it, and if §2.1 item 5 is
  resolved in the compiler's favour, `_` becomes the standard answer throughout
  the book and *must* be taught early.
- **Attributes** — `abstract`, `final`, `field`, `thread`, `overlaid`, `packed`,
  `inline`. Only `@field` and (now) `@overlaid` appear in examples; none are
  documented.
- **Compile-time reflection** — `field_infos`, `typeinfo`, `typeid`, `size`,
  and the `NativeTypeAttribute` set (`epsilon`, `mant_dig`, `max_10_exp`, …).
  Taught by Part I *Reflection* since 2026-12-24, with the `__pragma` family;
  Part III still only uses them in property tables.

- **1.18 additions** (2026-12-14) — none taught yet:
  - options that keep their errors, `(T throws A, B)?`, rethrown by `try o`;
    a `match` covers their errors one by one, and such an option accepts no
    `none` (YMI-347). Taught by Error handling § Options that keep their
    errors (2026-12-14), with `Ok(x)` and `Err(e)` as expressions (1.19,
    YMI-398); Part II *Native compound types* § Options still types the error
    as `&Exception`.
  - `Ok` and `Err` are keywords (E2028, E2029). The keyword list of
    Fundamental types misses them, and `try`, `mock`, `under`; it still has
    `__version`, which the compiler dropped.
  - ~~postfix `.await`, `.try`, `.copy`, `.dcopy` (E2026, E2027)~~: taught by
    Mutability § Copies, Error handling § Options that keep their errors and
    Async § Async functions; the full rule is in Part III, Global constructions § Functions
    (2026-12-24).
  - ~~a `throws` list in canonical form, each class once and none under
    another of the list (E4411)~~: taught by Error handling § Exceptions of
    your own, with the families of exceptions (2026-12-14).

### 3.3 Chapter status

Chapter status is tracked in `progress.org`, rewritten on 2026-09-26 to follow
the two-part structure of `BOOK_PLAN.md`. The items that concern this audit:

| Part | Chapter | Source | Open item |
|---|---|---|---|
| I | Fundamental types, constants and variables | `course/types` | keyword list still has `do` (§2.3) |
| II | Control flows | `spec/flow` | rewritten as a specification (§1.8); editorial pass still owed |
| II | Global constructions | `spec/global` | §function-body needs the §2.1-item-2 decision |

Possible content duplication, noticed but not investigated: `course/types/section6`
("Character and String types") and `spec/scalars/section3` both cover character
types, and both define a table captioned "Escape characters"
(`tab:types:escape_chars` and `tab:scalars:escape_chars`). Worth a look.

### 3.4 Tooling

**Built** (this pass):

- **`tools/check_listings.py`** — compiles every Ymir listing and classifies
  each failure (`unused`, `unused-use`, `undefined-symbol`, `const-assert`,
  `stale-stdlib`, `other`), so a run says *why* rather than just *how many*. Supports
  `--only SUBSTR`, `--verbose`, and `--dump FILE:LINE` to print the
  reconstructed translation unit for one listing — the fastest way to tell a
  harness artifact from a real defect. Understands two source annotations,
  placed on the line above a listing:

  ```latex
  %% check: skip  -- narrative fragment / not compilable standalone
  %% check: error -- must fail to compile
  ```

  A synthesised `main` declares the exceptions the first compilation reports
  as undeclared. Since std 4 the compiler may name one by a private path
  (`std::fs::fs_error::FsError`); the harness then retries with the short
  name, which the parent module re-exports. The unused `use std::io` retry
  runs again after those, as the warning may only appear once `main` compiles.

- **`tools/check_refs.py`** — undefined references, duplicate labels, and
  (with `--unused`) labels nothing points at. Skips LaTeX comments, so a
  commented-out `\label` no longer reads as a duplicate. Reads
  `tools/pending_labels.txt` to separate "not written yet" from "typo".

- **`make check`** wires both in, ahead of the `main`/`refs` build targets.

**Still worth doing**, in rough priority order:

1. **Run `make check` in CI.** Both tools exit non-zero on failure and are
   already wired up. The listing checker needs the reference compiler on the
   box; `make check BROKKR=...` overrides its path.
2. ~~**Standardise one error-demo marker.**~~ **Done** (2026-08-09), by
   `style=coloredverbatimError` rather than by a comment: it marks the listing
   for the harness *and* badges it as invalid in the PDF, so the two cannot drift
   apart. 71 listings converted; see §2.3.
3. **Annotate the 10 narrative fragments** with `%% check: skip`. Once done,
   every remaining listing failure is real, and the checker can be made
   blocking.
4. **Fail the build on missing glyphs.** The `~` regression was invisible in
   the PDF (blank space) and sat in 62 places; the π one survived a full audit
   pass. `grep -c "Missing character" .build/main.log` is the whole check.
5. **Enforce the `(chapN):` label prefix convention.** §1.4 normalised the
   stragglers; a check in `check_refs.py` would stop it drifting again.
