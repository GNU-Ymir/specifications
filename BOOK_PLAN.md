# Ymir book — structural plan

Companion to `BOOK_AUDIT.md` (technical correctness) and `BOOK_REVIEW.md`
(editorial consistency). This file is about **shape**: what the book is, what
order it goes in, and what is still missing. `progress.org` tracks progress
against this plan, section by section; it was rewritten to follow this plan on
2026-09-26.

Drafted 2026-08-09. The two-part split described here **landed the same day**.
On 2026-09-26 the chapter order was revised ("Advanced control flow moved out of
the early chapters") and applied to Part II. Part I chapter 3 landed the same
day, with Part II *Control flows* rewritten as a specification (BOOK-7), and
Part I chapter 4 on 2026-09-27, and chapter 5 on 2026-09-28. Chapter 6 was
drafted on 2026-09-29 in pull request #17 and merged on 2026-12-04; chapters 7
to 14 are still to write. On 2026-12-04 the plan was revised for Ymir 1.16 (the book
still documents 1.8): see "Ymir 1.16", below.

On 2026-12-24 a part on programming in general became Part II, and the
specification Part III. The sections written before that date, and the record of
what they decided, still call the specification Part II.

## Why the book was split

The book used to say three different things about what it is.

| Where | What it said |
|---|---|
| `README.md` | "It's not a specification — but a training course." |
| `main.tex` title | "Ymir language specification 1.2" |
| `chapters/preamble.tex` | light gray pages "are not intended to be read during the initial reading" |

Those can all be true at once, but only if the two kinds of material are
separated. They were interleaved, and the proportions had drifted: chapters 1
and 2 were white with exercises, chapters 3 to 7 all light gray. A reader who
followed the preamble's own instruction read two chapters, was told the
remaining five were not for the initial reading, and found nothing after them.
**71% of the book was marked "come back later", with no later to come back to.**

That is also why chapter 5 did not read like a tutorial: it was not one. It was
specification sitting in a position that implied otherwise.

## Landed

```
Part I  — Learning Ymir           white, course, read in order
Part II — Language specification  light gray, consulted rather than read
```

Part II followed the order of Part I, chapter for chapter, until 2026-09-26,
when the rule was dropped (see "Part III — Language specification").

| Part | # | Chapter | Was | Pairs with |
|---|---|---|---|---|
| I | 1 | Fundamentals | ch. 1 | — |
| I | 2 | Fundamental types, constants and variables | ch. 2 | II-3 |
| II | 3 | Native scalar types | ch. 3 | I-2 |
| II | 4 | Control flows | ch. 7 | I-3 *(missing)* |
| II | 5 | Native compound types | ch. 4 | I-5 *(missing)* |
| II | 6 | Variables and memory management | ch. 6 | I-6 *(missing)* |
| II | 7 | Global constructions | ch. 5 | I-4 and I-9 *(missing)* |

Mechanically, this was:

- `\part{}` in `main.tex`, with the page color set once at each part boundary
  instead of per chapter. Every `\pagecolor`/`\nopagecolor` in
  `chapters/chapter*.tex` is gone.
- **Label prefixes renamed by topic.** 33 labels encoded a chapter number
  (`fig:(chap5):file_hierarchy`), referenced 74 times; they were wrong the
  moment anything moved, and `make check-refs` cannot detect a *stale but
  resolving* prefix. Now `basics`, `types`, `scalars`, `compound`, `memory`,
  `flow`, `global` — immune to future reordering. The chapter labels
  `chap:chapN` went the same way (`chap:scalars`, `chap:global_constructions`),
  and the three that already had a topic alias (`chap:compound`,
  `chap:variables`, `chap:control_flows`) simply lost the numbered duplicate.
- The preamble's color-coding paragraph replaced by two sentences naming the two
  parts, and `chapters/course/basics/structure.tex` §How this book is structured
  rewritten to describe parts rather than interleaved page colors.

Verified after the split: 182 pages, 0 missing glyphs, 0 multiply-defined
labels, 163 labels with 0 broken references, listings unchanged at 113/162 with
80/80 error demos failing as intended.

### Still owed by the split

**Chapter directories were named by number** (`chapters/chapter5/` was chapter
7). Done 2026-09-26: they are named by part and label topic, `chapters/course/`
for Part I and `chapters/spec/` for Part II (`chapters/spec/global/`).

**`main.tex` was still titled "Ymir language specification 1.2"**, which named
only the second half. Done: the title page now reads "The Ymir Programming
Language: A Guided Tour", and the PDF title is "The Ymir Book".

## Part I — Learning Ymir

For readers with no computer science background (`README.md`). Narrative prose,
concrete examples, exercises with solutions at the end of every chapter.

| # | Chapter | Status | Covers | Payoff |
|---|---|---|---|---|
| 1 | Fundamentals | **drafted, reviewed** | toolchain, source layout, Gyllir, first program | a program that runs |
| 2 | Fundamental types, constants and variables | **drafted, reviewed** | identifiers, variables, operators, int/bool/float/char | computing with values |
| 3 | Control flow | **drafted, reviewed** | `if`/`else`, `loop`, `break`, `continue`, `while`, `for` over ranges, blocks as values, a first look at `match` on scalars | programs that decide and repeat |
| 4 | Functions | **drafted**, not reviewed; lambdas and function pointers still to add | declaration, parameters, return, named, optional and `@` parameters, UCS, recursion (infinite recursion, stack overflow, Ackermann), overloading, a calendar; lambdas and function pointers | code that can be reused |
| 5 | Compound types and collections | **drafted**, not reviewed; owes 1.16 additions | tuples, arrays, slices and strings, ranges as values, options, maps, `mut` against `dmut`, `for` over each, `match` on tuples, options and slices, a gradebook; *since 1.8:* `let ... else` on options and slices, several indices and range assignment (`a[i, j]`, `a[0 .. 3] = ...`) | looping over real data |
| 6 | Memory, mutability and references | **drafted**, not reviewed; owes 1.16 additions | where values are kept (stack and heap), two names for the same elements, the two levels of mutability, `alias`, functions that change their arguments, `copy` and `dcopy`, references, loops and patterns that change what they go through, a game of life; *since 1.8:* the least mutability that works, now enforced by warning E4329 (declared mutable, never mutated), and the fix the compiler offers for a missing `ref` or `alias` at a call site | changing data in place |
| 7 | Program structure | *missing* | modules, packages, visibility, global variables, unit tests, Gyllir; *since 1.8:* `mod` paths rooted with `::` (child) or `.` (sibling), named uses (`use X = A::_;`, `pub use` re-exports), mocks (`__mock`) in unit tests | a multi-file project with tests |
| 8 | Comprehensions | *missing* | list comprehension, filters, nested `for`, `ref`/`mut` iterators, map comprehension | one expression instead of a loop |
| 9 | Records | **drafted** 2026-12-05, split from *Structures and custom types* | the ideas of object-oriented programming on values: records, constructors (named, generated, `@data`), methods (`mut self`); privacy (private fields, constructors and companion modules); contracts (invariants kept by constructors, preconditions checked with `assert`, traits as the contract a type signs with the code that uses it, `impl Trait for Type`); first design patterns (smart constructors returning an option, wrapper types); a till receipt | your own values, which keep their promises |
| 10 | Classes | **drafted** 2026-12-05, reworked 2026-12-25 with figures, split from *Structures and custom types* and *Designing with types* | classes, objects and identity; records against classes, point by point; inheritance, abstract classes, overriding (template method), the order of a construction; how an object is represented: header, method table, virtual call, `of`; polymorphism (observer, strategy); the substitution principle, `@final`, `prot`; composition; traits or parent classes | things with an identity, and code that works with types it does not know |
| 11 | Enumerations | **drafted** 2026-12-05, after *Classes* since 2026-12-08 | enumerations, `members`, `__valueOf__`; state machines over an enumeration; a game of cards with records, classes and an enumeration | a closed list of values, checked by the compiler |
| 12 | Unions | **drafted**, split 2026-12-08 from *Enumerations and unions* and *Classes* | unions of records, `match` over them, methods the members share; states that carry data, messages and commands as sealed unions of immutable records; open hierarchies against sealed unions (composite); a calculator | a closed list of types, checked by the compiler |
| 13 | Pattern matching | **drafted** | patterns reviewed and completed, places, refutability, completeness, references, extractors (`opMatch`) | |
| 14 | Operator overloading | **drafted** | arithmetic, comparison, indexing and `in`, making a type iterable (`begin`/`end`/`next`) | your own types work in `for`, in comprehensions and in `match` |
| 15 | Error handling | **drafted** | exceptions, `throws`, `catch`, scope guards, options revisited | failure handled, cleanup guaranteed |
| 16 | Resources and entities | **drafted** 2026-12-05, reworked 2026-12-25 with lifetime figures | entities and their destructor (`__dtor`), run at the end of the block, on an exception too; why a class cannot give back what it took at a known time; nested entities; `move`, lending with `ref`, assignment, the reset constructor, `move (args)` and `move::name`, `@no_move` and `@only_move`; what an entity cannot be embedded in (E4029); a cursor that gives back what it took (the logbook, moved from *Operator overloading*) | a resource given back exactly when its owner disappears |
| 17 | Laziness and generators | **drafted** | `lazy` values, parameters and globals, how they are built as closures, `yield` functions | values computed only when needed |
| 18 | Memory layout and execution | **drafted** | YIL, stack and heap, call frames, what a function call does, where each type lives, the garbage collector, size and alignment (`size`, `@packed`), what a closure, a lazy value and a generator keep in memory, read through YIL | knowing what the machine does with your program |
| 19 | Asynchronous programming | **drafted** | `async` functions, lambdas and methods, `async-> T`, `await` and `await;`, `run`, `poll` and wakers, awaiting a class with a `poll` method; std 4.2's async files, TCP and the IO reactor | waiting without blocking: an echo server |
| 20 | Concurrency | **drafted** | threads: `spawn`, `future`, `.value`, `.finished`, `await` on a future; shared data: `atomic` blocks, `@thread` globals, synchronization; threads against coroutines | work done in parallel |
| 21 | Templates | **drafted** 2026-12-23 | `{T}` functions and explicit types, `impl` / `of` / `over`, overloaded templates, `template!{}{}` as a condition (`fn if`) and in a body (`cte if`), records and classes with parameters, value parameters, traits with parameters or implemented for `[T]`, variadic functions, templates of the std (`to` and `Into`, `sqrt`, `PriorityQueue`, `println`); a priority queue | code written once for many types, checked at the call |
| 22 | Compile-time execution | **drafted** 2026-12-24 | known values, functions run by the compiler (`cte f()`, `cte { }`), `cte assert` with a message and on string parameters, `cte if` on constants and around methods, `cte for` over ranges, arrays and tuples, `t.i`, what the compiler cannot run (E4256, E4364 to E4366); conditional compilation, a chapter of its own until 2026-12-24 (`#if`, `-fversion`, valued versions, Gyllir targets, `PACKAGE_VERSION`); a text with holes | mistakes found before the program runs |
| 23 | Advanced functions | **drafted** 2026-12-24 | function values (`&` on methods and templates, `&?`), higher-order functions, functions as template parameters, composition, callbacks, pure functions and memoization, `reduce` in place of a loop, streams with `std::algorithm::iteration`; a log reader. Lambdas and closures are in *Functions* | a program as functions put together |
| 24 | Reflection | **drafted** 2026-12-24 | `typeof`, `typeid`, the fields of a record and `__pragma!field`, a function for any record, `__pragma!compile`, signatures and `{fn F}`, methods called by name and their comments, `__typeinfo__`, the place of a line; settings read from a text | a function that adapts to a type it has never seen |
| 25 | Contract programming | **drafted** 2026-12-24, before *Tags* | `requires`, `ensures`, `old`, clauses refused by the compiler (E5014), integer overflow revisited; contracts of methods, constructors and overrides; what a clause may contain (`@nogc`); `invariant` of a loop, binary search; `-freport-obligations`, `gyllir verify`; contracts against options and exceptions; a waiting line | promises the compiler reads, and sometimes proves |
| 26 | Tags | **drafted** 2026-12-24 | `tag` declarations and `#[...]` on fields, methods and types, their arguments read by reflection, functions registered at program start, code around a function, members added to a type, the tags of `std::config` and `std::pack`; a form that checks itself | a declaration that says more than its type |
| 27 | Macros | **drafted** 2026-12-24 | `macro`, its body and its rules, expansion as pasted text (names that meet and `__uid`, priorities, code run twice), a notation for durations, repetitions and `#(for)`, named and recursive rules, `json#{}`, when to write a macro; a table of checks | a program that reads a notation of its own |
| 28 | Testing in depth | **drafted** 2026-12-25 | `@parameters`, tests over intervals and their samples (`@cases`, `@limit`, the seed, the minimal case), testing a refusal, `__mock` on functions, classes and modules, `returns` and `calls`, coverage; the game of pig | tests that try more than their author thought of, and code that depends on the outside |
| 29 | Calling C | **drafted** 2026-12-25 | `extern (C)` and the table of types, linking (C files, `c-sources`, `libraries`, `static`), pointers and `null`, `unsafe`, texts (`toStringZ`, `fromStringZ`), buffers, records with the shape of a `struct`, callbacks, the two heaps and the collector, an entity around a C library; regular expressions | a C library used through a Ymir type that hides it |
| 30 | The standard library | **drafted** 2026-12-25 | a visit of `std` by need: `format`, collections, `std::algorithm`, random numbers, time and dates, files, the command line, JSON and TOML, logs, regular expressions, encodings and digests, zip, UDP | a program that finds which files of a directory have changed |

Two ordering notes from the first version of this plan still hold:

- `progress.org` used to put *Compound types and basic collections* before
  *Fundamental control flow*. This plan reverses them: `if` and `while` over
  scalars let a reader write something that does anything, whereas an array you
  cannot loop over is inert. Iterating a collection is then the payoff for `for`.
- Memory and mutability (6) lands after collections (5), because borrowing
  cannot be motivated before there is something worth borrowing — but before
  custom types (9), which lean on it heavily.

Chapters 7 to 14 were reordered on 2026-09-26; the reasons are in "Advanced
control flow moved out of the early chapters", below.

## Chapter 9 split in three, and *Designing with types* dissolved

Decided 2026-12-05. *Structures and custom types* declared records, methods,
classes, inheritance, traits, enumerations and unions in one chapter, and
*Designing with types*, three chapters later, came back to the same types to say
how to choose between them. A reader met every kind of type in a row, without
the time to use one before the next, and met the reasons for each only after
two unrelated chapters.

The material is now in three chapters, each with its design questions next to
the declarations they are about:

| Chapter | Takes from *Structures and custom types* | Takes from *Designing with types* | New |
|---|---|---|---|
| 9 *Records* | Records, Methods (with Private fields), Traits, the companion note of Classes | Types that keep their promises | privacy as a section, contracts (preconditions with `assert`, against options), named and smart constructors, wrapper types, a till receipt |
| 10 *Enumerations and unions* | Enumerations, Unions (less "Unions or inheritance") | Records in unions | state machines, states that carry data, a calculator |
| 11 *Classes* | Classes, Inheritance, A game of cards | Values and identities, Code that works with types it does not know, When inheritance misleads, Composition, Traits or parent classes, Open hierarchies and sealed unions | records against classes point by point, and the design patterns named where the code already shows them (template method, observer, strategy, composite) |

Traits go with records rather than classes: they are the second half of a
contract, and records and native types implement them as well as classes do.

Entities get a chapter of their own, after *Error handling*. An entity is what
a class cannot be: a value whose destructor runs at a known time. That is a
scope guard carried by a value, so the chapter needs the guards of
*Error handling* first; and the move semantics an entity brings (`move`, reset
constructors, E4088, E4029) are too much for a subsection. The logbook cursor
of *Operator overloading* § Making a type iterable moves there, since it was
the only place the book declared an entity.

Labels move with their sections, from `custom` and `design` to `records`,
`enums` and `classes`; the example files move from `examples/custom/` and
`examples/design/` to the directories of those topics.

## Enumerations after *Classes*, and *Unions* a chapter of its own

Decided 2026-12-08. *Enumerations and unions* is split in two. *Enumerations*
comes after *Classes*, so that an enumeration can hold values of any type,
records and objects included, and closes on the game of cards that ended
*Classes*, the first place where records, classes and enumerations are all
known. *Unions* follows it, and takes the unions, the states that carry data and
the calculator of the old chapter, with *Open hierarchies and sealed unions* of
*Classes*: a recursive union needs classes as members, since a record member
that holds the union has no size (E4172), even through an option. Labels and
example files moved to the `enums` and `unions` topics.

## Part III — Language specification

Judged on template uniformity and completeness, not on how it reads
(`BOOK_REVIEW.md`, "What is left" item 2). Each chapter pairs with a Part I
chapter, but Part II is ordered by the language, not by the course: a chapter
comes after the ones it relies on. *Control flows* therefore follows *Native
compound types*, whose types its `for` iterates over, although Part I teaches
control flow first. Part II opens with *Notation*, the conventions of the whole
part, and ends with reference chapters that have no Part I counterpart.
Mirroring Part I was the rule until 2026-09-26 (BOOK-7 review), and was dropped
because the course order, set by what a newcomer needs first, is not the
order of the language.

| Chapter | Directory | Pairs with | Status |
|---|---|---|---|
| Notation | `spec/notation` | — | drafted, **not reviewed** |
| Native scalar types | `spec/scalars` | I-2 | **drafted, reviewed** |
| Native compound types | `spec/compound` | I-5 | **drafted, reviewed**; owes several indices and range assignment (1.11) |
| Control flows | `spec/flow` | I-3 | rewritten as a specification, **not reviewed**; owes `let ... else`, extractor patterns, a comma ending a match arm, and `match` over an option complete without `_` (1.9–1.16) |
| Variables and memory management | `spec/memory` | I-6 | drafted, **not reviewed** |
| Global constructions | `spec/global` | I-4 and I-7 | **drafted, reviewed**; §Modules is out of date: `mod` rooting (breaks 2 listings), named uses, mocks (1.11–1.15) |
| Comprehensions | `spec/compr` | I-8 | drafted, **not reviewed**; filters and map comprehension missing |
| Custom types | — | I-9 | *missing* — promised by `chap:custom_types` (4 sites); holds `sec:class_override_for_loop` and `sec:class_override_lst_compr`; 1.13–1.16 add impls outside the type, blanket impls, companion modules, `__valueOf__` |
| Error handling | `spec/error` | I-10 | drafted, **not reviewed** |
| Laziness | `spec/lazy` | I-11 | drafted, **not reviewed**; generators missing |
| Memory layout and execution | — | I-12 | *missing* — holds `sec:impl_lazy_closure`; *Native compound types* §Pointers may move here |
| Asynchronous programming | — | I-13 | *missing*; `await` validates since 1.11 |
| Concurrency | — | I-14 | *missing* |
| Templates | — | — | *missing* — promised by `chap:templates`; 1.11–1.16 add construction of a template class without its arguments, and compile-time bitwise operators and `std::conv` |
| Tags | — | — | *missing*, new in 1.11–1.14: `tag` declarations, `#[...]` on symbols, fields and methods, `apply` overloads merged into a type, template parameters, the `__pragma!tag` family |
| Macros | — | — | *missing* — promised by `chap:macros` |
| Conditional compilation and pragmas | — | — | *missing* — promised by `chap:conditional_compilation` (3 sites), `sec:pragmas`; 1.11–1.15: `#if` on `(A \| B) & !C`, valued versions (`-fversion=FOO=12`, `__pragma!version_value`, `__pragma!has_version`), `__version` removed; the reflection pragmas (`doc`, `method_infos`, `vtable`, …) |
| Documentation | — | — | *missing* — promised by `chap:documentation` |
| Standard library and runtime | — | — | *missing* — promised by `chap:std_and_core_runtime` |
| Types and values | — | — | *missing* — promised by `chap:type_and_values`, the exhaustive expression/statement list |

`make check-refs` reports **17 pending references**: 9 chapter labels
(`chap:structures`, and `chap:layout` for Part I *Memory layout and execution*,
besides the chapters above) and 8 sections inside chapters
that are themselves unwritten (`sec:function_overloading`, `sec:string_lit`, `sec:pragmas`,
`sec:impl_lazy_closure`, `sec:mutable_parameter`, `sec:mut_ret_param`,
`sec:class_override_for_loop`, `sec:class_override_lst_compr`).

## Advanced control flow moved out of the early chapters

Decided 2026-09-26. Applied to Part II the same day: the chapter directories
were renamed by topic, the `with` section deleted, and *Comprehensions*,
*Error handling* and *Laziness* split out of *Control flows* and *Variables and
memory management*. Listings unchanged at 98/162 with `ymirc`; 79/79 error
demos, one fewer with `with`.

### The problem

Part II *Control flows* is the counterpart of Part I ch. 3, the reader's first
contact with loops. It held five sections that a ch. 3 reader cannot use yet:

| Section | Needs first | Now |
|---|---|---|
| §6 List comprehension | collections (I-5); `ref`/`mut` iterators (I-6); functions for the element expression (I-4) | *Comprehensions* |
| §7 Scope guards | exceptions (I-10) | *Error handling* §1 |
| §8 Handling exceptions | exception *classes* (I-9) | *Error handling* §2 |
| §9 Threads synchronization | threads, which the book never introduces (it was a heading and a label) | deleted; comes back with *Concurrency* |
| §10 Disposing scope declaration | nothing: the `with` scope is a relic the compiler no longer has (`with` survives only in constructors, `self (x: i32) with x = x`) | deleted |

Part II *Variables and memory management* §5 Laziness had the same problem. It
lived in the memory chapter because `lazy` is a variable modifier, but it cites
`sec:impl_lazy_closure`, how lazy values are built as closures. Closures are
functions, not memory. It is now *Laziness* §1.

The compiler also has features the book never mentions that belong with these
chapters (checked against `~/ymir/ymir-dev/repos/bootstrap/test_resources`,
2026-09-26):

- `yield` functions (generators), consumed by `for` and by comprehensions
  (`generators/`)
- filtered comprehensions `[f (x) for x in r if p (x)]` and map comprehensions
  `[x => f (x) for x in r]` (`for_loops/lst_compr/test24.yr`, `for_loops/map_compr/`)
- `spawn`, `future-> T`, `.value`, `.finished` (`concurrency/`)
- `async` functions and lambdas, of type `async-> T`: stackless coroutines
  (`src/ymirc/semantic/generator/type/native/scalar/async_.yr`). `await` parses
  but is rejected in 1.6 with E4282 "not supported" (`docs/errors/E4282.md`,
  `syntax/test15.yr`)
- `atomic { }` blocks (`control_flow/test23.yr`) and `@thread` globals
  (`global/test8.yr`)

### The principle

Each chapter uses only what an earlier chapter taught, and ends on something
the reader could not do before. A feature goes in the first chapter where the
reader can both write it and see why it exists. It does not go in the first
chapter where it merely parses.

### Why this order

- **Comprehensions come right after the reader has had enough loops.** In
  ch. 3–6 a reader writes the same shape over and over: create an empty array,
  loop, append. Ch. 8 turns that shape into one expression. Taught in ch. 3, a
  comprehension is only syntax. By ch. 8 it replaces code the reader has
  already written by hand.
- **Comprehensions come before custom types** because ch. 9's best payoff is
  "make your class iterable, and `for` *and* comprehensions accept it". The
  pending labels `sec:class_override_for_loop` and `sec:class_override_lst_compr`
  already say this; they only make sense if both constructs are known.
- **Program structure comes before comprehensions**, so that every topic moved
  out of the early chapters arrives after it. This reverses the plan's earlier
  reasoning, which put modules after custom types and error handling ("a reader
  needs modules only once they have a program big enough to split"). After six
  chapters, the reader has such a program. From ch. 7 on,
  every exercise can be a Gyllir project whose unit tests check the solution.
  Module visibility also comes before member visibility in ch. 9, which is the
  natural order.
- **Error handling stays after custom types**: exceptions are classes. Scope
  guards go with it because their main use is cleanup when an exception is
  thrown.
- **Laziness gets its own chapter, with `yield`**: both describe computation
  that is deferred. A `lazy` value is computed once, the first time it is read.
  A generator produces a sequence one element at a time, as the consumer asks
  for it. The chapter needs closures (4), `dmut` lazy values (6), lazy globals
  (7), and generators that feed comprehensions (8) and yield records (9).
- **Memory layout comes after laziness and before async and concurrency.** Until
  ch. 12 the book explains memory in terms of values: copy, alias, mutable or
  not (ch. 6). Ch. 12 explains it in terms of the machine. It has to come after
  ch. 11, because its best examples are the ones that looked like magic: where a
  closure's captured variables live, what a lazy value stores before it is
  computed, how a generator resumes after `yield`. It has to come before
  ch. 13 and 14: a stackless coroutine only means something to a reader who
  knows what a stack is, and every thread has its own stack and shares one
  heap. That shared heap is what makes synchronization necessary.
- **Asynchronous programming comes before concurrency**, in a chapter of its
  own, because it is the simpler of the two. An `async` function is a stackless
  coroutine: it suspends like a generator (11) and keeps no stack of its own
  (12). Everything still runs on one thread, so there is no data race and
  nothing to synchronize. The reader learns to reason about work that is
  interleaved before dealing with work that happens at the same time.
- **Concurrency is last**, because it is the hardest: several threads, one
  heap, and races the reader must prevent. It follows from laziness, layout and
  async. A `future` is a value computed on another thread, where a `lazy` value
  is computed later on the same one. `await` is already known from ch. 13 and
  now applies to a future. `@thread` globals need ch. 7, and synchronization
  needs mutation (6) and error handling (10). The chapter closes by comparing
  threads with the coroutines of ch. 13.

### Frictions to settle before writing

1. ~~**`throws AssertError` appears from ch. 2 on**~~ **Settled** 2026-09-26:
   `course/types/section7.tex` now says what `assert` does, and tells the
   reader to treat `throws AssertError` as part of the formula until
   *Error handling* (`chap:error`) explains it.
2. ~~**Maps are taught nowhere.**~~ **Settled** 2026-09-28: Part I ch. 5
   teaches them (`sec:collections:maps`). Part II *Native compound types* still
   has no map section.
3. **Part I label topics.** A topic names one chapter and one directory
   (`BOOK_STYLE.md` § Labels), and Part II already uses `flow`, `compound`,
   `memory`, `compr`, `error` and `lazy`. Part I chapters 3 to 14 need topics of
   their own, chosen before the first of them is written. Ch. 3 is `control`
   (2026-09-26), ch. 4 `functions` (2026-09-27) and ch. 5 `collections`
   (2026-09-28); ch. 6 is `mutability` (PR #17, 2026-09-29); ch. 7 to 14 are
   still to choose. If Part II *Global constructions* is split, its *Functions* chapter
   needs a topic other than `functions`.
4. **Part I must follow `ymirc`, as Part II now does** (`BOOK_AUDIT.md`
   § 2.1). No do-while; braces around every function body; a variable or `use`
   that is never read does not compile, so listings print what they declare;
   `assert` on a value the compiler knows does not compile either. Mutable
   lazy globals and mutable comprehension iterators are allowed.
5. ~~**Pattern matching** is still unplaced.~~ **Settled** 2026-09-26: the full
   treatment is Part II *Control flows* § Pattern matching
   (`sec:flow:pattern_matching`). Part I teaches it in steps: integers in 3
   (`sec:control:match`), tuples and options in 5, classes in 9.
6. ~~**The earlier YIL listings.**~~ **Settled**: YIL is presented by the first
   section of *Memory layout and execution*, and no earlier chapter shows it.
7. ~~**Ch. 13 depends on the compiler.**~~ **Settled** by 1.11 (2026-10-23):
   `await` validates, on an async value, on a future and on a class with a
   `poll` method (`test_resources/async/`, 91 tests). Ch. 13 and 14 keep their
   order.

## Ymir 1.16

Surveyed 2026-12-04. The book documents gyc 1.8.0 (`GYC_VERSION` in the
`Makefile`). Since then the compiler went through 1.9 to 1.16 (about 1,230
commits in `repos/bootstrap`) and its standard library from Midgard 1.16 to
4.2. `ymirc` is built from the bootstrap head of 2026-12-04, with the 1.16
features in, but `ymirc --version` still prints 1.15.0, from before the version
bump. Gyllir is at 1.15.0.

### What broke

**Fixed** the same day (`BOOK_AUDIT.md` § 1.11): 270/276 compile again, and the
items below are kept as the record of what 1.16 changed in the book.

With `ymirc`, 256/277 plain listings compiled (271/277 under 1.8), and 104/104
error demos still fail as intended. The 6 failures of `BOOK_AUDIT.md` § 2.3 are
unchanged. The other 15 are new:

| Cause | Since | Listings |
|---|---|---|
| Warning E4329, "declared mutable but never mutated", stops the compilation | 1.11 (YMI-64) | 9: `spec/compr/section1.tex` (61, 78, 90), `spec/flow/section3.tex:210`, `spec/flow/section4.tex:170`, `spec/memory/section6.tex:20`, `spec/global/section4.tex` (192, 210), `spec/error/section2.tex:145` |
| E2019, a `mod` declared neither a child (`::`) nor a sibling (`.`) | 1.11 (YMI-195, breaking) | 2: `spec/global/section1.tex` (135, 362) |
| std 4: `std::fs::file` and `std::fs::path` moved, `std::conv::errors` gone (one type per module) | Midgard 2.0 to 4.0 | 3: `spec/error/section1.tex:127`, `spec/global/section1.tex:317`, `spec/global/section2.tex:641` |
| E4340, a function used before its prototype is validated: a default value cannot call its own function, even through another one | 1.11 | 1: `spec/global/section2.tex:268` |

Most of the E4329 listings declare `dmut` to show that a value is moved or
aliased without an explicit `alias`; they need a mutation that makes the point,
not just a weaker declaration. The book also has to bump `GYC_VERSION` and
`GYLLIR_VERSION`, and regenerate `chapters/appendix/codes/` (`make
gen-error-codes`): 100 codes of `docs/errors/` have no page yet (E1026–E1028,
E2016–E2025, E3041–E3047, E4321–E4403 with gaps, E5012), those of async, tags,
versions, mocks, `@nogc`, `let ... else`, extractors and impls among them, and
`tools/error_themes.txt` needs themes for them.

### What is new, and where it goes

A feature lands in the chapter the plan already gives its topic. Nothing below
needs a new Part I chapter. Tags need a new Part II chapter. Two ch. 5 items
land in a chapter that is already drafted.

| Feature | Since | Part I | Part II |
|---|---|---|---|
| `async` functions, lambdas and methods, `async-> T`, `await`, `await;`, `run`, `poll` and wakers, `await` on a class with `poll` | 1.11 | 13 | *Asynchronous programming* |
| `await` on a `future`, woken when its thread finishes | 1.11 | 14 | *Concurrency* |
| Async IO in std 4.2: the epoll reactor, `FileHandle`, `TcpListener` accepting as an async, `SubProcess` | Midgard 4.2 | 13, the payoff | — |
| `let PATTERN = VALUE else { ... }` for refutable patterns | 1.16 | 5 (options) | *Control flows* § Pattern matching |
| `match` over an option complete without `_`; a comma ends a match arm; `if let` as the filter of a `for` | 1.9–1.16 | 3, 5 (check the listings) | *Control flows* |
| Extractor patterns: `Even ()` in a pattern calls `Even::opMatch` | 1.16 | 9 | *Control flows* § Pattern matching |
| Several indices and range assignment on arrays and slices | 1.11 | 5 | *Native compound types* |
| E4329, mutability declared and never used; the fix inserting a missing `ref` or `alias` | 1.11 | 6 | *Variables and memory management* |
| `mod` rooting, named uses and `pub use` re-exports | 1.11–1.15 | 7 | *Global constructions* § Modules |
| Mocks (`__mock`) of functions, records, classes and modules in unit tests | 1.15 | 7 | *Global constructions* § Unit tests |
| `impl Trait for Type` outside the type, blanket impls, companion modules accessing private members | 1.15–1.16 | 9 | *Custom types* |
| Enum `__valueOf__`: the field named by a string | 1.13 | 9 | *Custom types* |
| Template classes constructed without their arguments, inferred from the first method call; templates fixed by their declaration | 1.11–1.16 | — | *Templates* |
| Compile-time execution of bitwise operators and `std::conv` | 1.13 | — | *Templates* (compile-time execution) |
| Tags: `tag` declarations, `#[...]` on symbols, fields and methods, `apply` merged into a type, `__pragma!tag`, `hasTag`, … | 1.11–1.14 | — (open decision) | *Tags*, new |
| `#if` on version conditions, valued versions; `__version` removed (breaking) | 1.13 | 7 (a mention) | *Conditional compilation and pragmas* |
| Reflection pragmas: `doc`, `field_doc`, `method_doc`, `method_infos`, `vtable` | 1.11–1.15 | — | *Conditional compilation and pragmas* (`sec:pragmas`) |
| Concurrent collector and write barriers, `@nogc`; generator frames off the heap; `@packed` records laid out packed | 1.11–1.16 | 12 | *Memory layout and execution* |
| `std::option` combinators | Midgard 3.0 | 5 or 8 | *Standard library and runtime* |

### Sources

`git log 15397b9a..HEAD` in `~/ymir/ymir-dev/repos/bootstrap` (15397b9a is the
1.7 → 1.8 bump), one squashed PR per feature (`[YMI-nnn] ... (#nnn)`), and the
test directories of each feature in `test_resources/`: `async/`, `tag/`,
`mock/`, `extractor/`, `named_use/`, `version/`, `nogc/`, `implement/`,
`pattern_match/` (`let ... else`: `test39.yr`). The error pages are in
`docs/errors/`.

## Part II — Programming

Proposed by the author on 2026-09-26, decided and laid out on 2026-12-24. The
book has three parts, and the specification, Part II until then, is Part III:

```
Part I   — Learning Ymir               course, chapters/course/
Part II  — Programming                 course, chapters/programming/
Part III — Language specification      consulted, chapters/spec/
```

It teaches what a reader needs whatever language they write in, with Ymir and
its standard library for the examples. Each chapter has its introduction and one
file per section; a section only says what it will cover. Exercises and their
solutions come with the text.

| Chapter | Topic | Program at the end |
|---|---|---|
| The cost of a program | `cost` | finding duplicates, three ways |
| Searching and sorting | `sorting` | a race between sorts |
| Data structures | `data_structures` | an autocomplete |
| Recursion and problem solving | `problem_solving` | a sudoku solver, a text diff |
| Graphs | `graphs` | a route planner |
| Hard problems | `heuristics` | the travelling salesman |
| Design principles | `design` | a messy program put in order |
| Design patterns | `design_patterns` | an editor with undo |
| Text and languages | `parsing` | a small interpreter |
| Files and data formats | `formats` | a key-value store on disk |
| Concurrent designs | `parallelism` | a parallel word count |
| Networks | `networks` | a chat |
| Distributed programs | `distributed` | the key-value store, on several machines |

- **Order.** Costs come first, since every algorithm is judged by them. Graphs
  need the queues and heaps of *Data structures*. *Distributed programs* closes
  the part: it uses the store of *Files and data formats*.
- **Against Part I.** *Design patterns* refers to the patterns Part I shows
  (smart constructor, wrapper type, template method, observer, strategy, state
  machine, composite) and presents the others. *Concurrent designs* assumes the
  tools of *Concurrency*, and is about arranging a program around them.
- **Written by hand, then the standard library.** `std::algorithm`,
  `std::collection`, `std::syntax`, `std::config` and `std::net` each follow a
  small version of what they do. The standard library has no HTTP module:
  *Networks* writes a minimal server.
- **Left out**: operating systems, databases and SQL, cryptography, graphics,
  machine learning.
- **Pages.** White, without thumb tabs, like Part I: both are courses.
- **Drafted**: `cost` and `sorting` (2026-12-25).
- **To write first**: `data_structures`, `graphs`, which
  depend only on drafted chapters of Part I.

## Proposed: a chapter on debugging with GDB

Proposed by the author on 2026-12-05. **Idea only**: no chapter is written, no
directory or label exists, and nothing below is scheduled.

A Part I chapter on following a Ymir program in GDB. Ch. 7 § Gyllir already
says a debug build (`-g`) "keeps in the executable what a debugger needs to
follow the program line by line", and nothing in the book uses it. Candidate
content:

- starting a debug build under GDB, `run` with arguments, a crash from an
  uncaught exception or a stack overflow (the Ackermann of ch. 4);
- breakpoints on a line or a function, `step`, `next`, `finish`, `continue`;
- reading values: `print`, `info locals`, `display`, watchpoints;
- the call stack: `backtrace`, `frame`, `up`, `down`;
- why a release build (`-O3`) no longer follows the source.

### What it would take

- **Placement.** It needs debug builds (ch. 7). Two places fit: right after
  ch. 7, so the reader has a debugger for every later chapter, or after ch. 12,
  whose call frames and stack explain what `backtrace` shows. A Part I chapter
  inserted renumbers those that follow it; labels are not affected.
- **What GDB shows of Ymir.** How symbols, slices, options, classes and
  exceptions appear in GDB (mangled names, `catch throw`) must be checked
  against `ymirc` before writing; `gymir` accepts `-ggdb`.
- **Listings.** GDB sessions are transcripts (`bashVerb`), not checked by the
  harness; the programs they debug are files of `examples/`.
- **Pairing.** Like the reference chapters at the end of Part II, it has no
  counterpart on the other side.

## Proposed: a chapter on building without Gyllir

Proposed by the author on 2026-12-05. **Idea only**: no chapter is written, no
directory or label exists, and nothing below is scheduled.

A Part I chapter on what Gyllir does for the reader, done by hand with `gyc`.
Ch. 1 shows the chain from source files to object files to executable, and
says the linker is never invoked by hand; ch. 7 shows `gyc main.yr -o ...` and
Gyllir's `Compiling object file temperature.a from YIL bytecodes` line without
explaining it. Candidate content:

- what an object file is: machine code, symbols defined and symbols missing,
  read with `nm` (mangled Ymir names, `-fdump-syms`);
- compiling each module apart (`-c`), then linking the object files, and the
  linker errors a missing file or library produces;
- where the compiler finds modules and the standard library (`-I`, `-nostdinc`,
  `-nomidgardlib`), and what `-fdump-deps` reports;
- the YIL step: `-fyil`, and compiling from YIL to machine code, as Gyllir does;
- static libraries (`ar`, the `.a` Gyllir produces) and linking with a C
  library (`-l`, the manifest's `libraries`);
- a Makefile that rebuilds only what changed, to compare with ch. 7's
  incremental builds.

### What it would take

- **Placement.** It needs modules and Gyllir (ch. 7). Right after ch. 7 fits,
  and the GDB chapter proposed above could follow it, the two forming a short
  run on tools. Linking a C library leans on calling C, taught by
  ch. 29 (`sec:interop:linking`).
- **Checking the commands.** The Ymir options above are listed in `gymir`'s
  `lang.opt` (`-c` and `-l` are GCC's), but what Gyllir actually runs (the YIL step, the archive, the
  link line) must be read from Gyllir's sources and checked with `ymirc`.
- **Listings.** Shell transcripts (`bashVerb`, not checked); the programs built
  are files of `examples/`, a multi-module one at least.
- **Pairing.** No Part II counterpart; the compiler options might later get a
  reference chapter of their own.

## Open decisions

- **Is Part II's *Global constructions* one chapter or two?** Its §Modules and
  §Global variables are program-structure topics pairing with Part I ch. 7,
  while §Functions is 45% of the chapter and pairs with Part I ch. 4. Splitting
  it into *Functions* and *Modules and packages* would give each of the two
  Part I chapters a counterpart of its own. This is the one place a Part II
  chapter pairs with two Part I chapters.
- **Does `chap:structures` mean *Custom types*, or a separate chapter on
  records?** Referenced from the scalar and compound type chapters.
- **Should Part I gain a chapter on debugging with GDB**, and where: right
  after ch. 7 or after ch. 12? See "Proposed: a chapter on debugging with GDB".
- **Should Part I gain a chapter on building without Gyllir** (object files,
  linking, libraries), and does it come with the GDB chapter, after ch. 7? See
  "Proposed: a chapter on building without Gyllir".
- **Does Part I teach compile-time programming?** No Part I chapter covers
  templates, `cte`, macros or, since 1.11, tags, although Part II will have a
  chapter on each. One option is a Part I chapter after *Structures and custom
  types* (9), where generic records and traits give templates a reason to exist
  and tags have fields and methods to annotate. Without it, Part I readers meet
  templates only through the standard library (`to!{i32}`).
- **Mocks are split across two chapters.** Ch. 7 can mock functions and
  modules, but mocking a record or a class needs ch. 9. Either ch. 7 shows
  function mocks and ch. 9 returns to them, or all of mocking waits for ch. 9.

## Suggested order of work

Revised 2026-12-04 for 1.16. Items done before that date are in the history of
this file.

1. ~~**Bring the book to 1.16** (one branch).~~ **Done** 2026-12-04
   (`BOOK_AUDIT.md` § 1.11). Fix the 15 listings that 1.11 to
   1.16 broke ("Ymir 1.16" § What broke), set `GYC_VERSION` to 1.16.0 and
   `GYLLIR_VERSION` to 1.15.0, regenerate the error code pages with themes for
   the new codes, and bring `BOOK_AUDIT.md`'s numbers back to 271/277. Rewrite
   *Global constructions* § Modules for `mod` rooting while doing so: it is the
   one section 1.16 makes wrong rather than incomplete.
2. **Finish Part I ch. 4 and 5.** Ch. 4 still owes lambdas and function
   pointers, which ch. 11 (closures) and ch. 13 (async lambdas) build on. Ch. 5
   gains `let ... else` (section 5, options) and several indices and range
   assignment (sections 2 and 3). Then the editorial pass on both.
3. **Finish Part I ch. 6** (*Memory, mutability and references*), merged
   from PR #17 on 2026-12-04. Checked against `ymirc` the same day: its 34
   listings compile, its 5 error demos fail with the codes the prose quotes,
   and its 16 programs run and print what the chapter shows, once the
   `dcopy cube` listing declared `cube` with `let` (E4329) and the quote of
   E4247 gained its "of type" (`BOOK_AUDIT.md` § 1.12). What it owes:
   - The 1.11 material: the chapter never says that mutability declared and
     never used is refused (E4329), which is its lesson in the compiler's
     words, and the missing-`alias` demo of `section5.tex` should show the
     help the compiler now prints, `discount(alias prices, 10)`.
   - The editorial pass. The PR also edits ch. 5 (sections 3 and 6) and
     redraws six Part II figures in the chapter's style.
4. **Decide the *Global constructions* split, then write Part I ch. 7**
   (*Program structure*). It is the chapter 1.16 changes most: `mod` rooting,
   named uses, mocks, `#if` on versions.
5. **Write Part II *Custom types***, the most-referenced missing chapter. It
   blocks Part I ch. 9, and 1.13 to 1.16 add impls outside the type, blanket
   impls and extractor patterns to it. Ch. 8 (*Comprehensions*) can be written
   in parallel.
6. Editorial pass on Part II's unreviewed chapters (*Notation*, *Control
   flows*, *Variables and memory management*, *Comprehensions*, *Error
   handling*, *Laziness*), each adding its 1.16 material.
7. Everything else, in Part I order. Ch. 13 is no longer blocked, but it needs
   ch. 11 and 12 first. Part II *Tags* can be written at any point: nothing in
   Part I depends on it.
