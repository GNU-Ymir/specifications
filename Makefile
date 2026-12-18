# Versions of the tools the book documents, typeset through \ymirversion and
# \gyllirversion. Override on the command line, e.g. `make refs YMIR_VERSION=1.3`.
YMIR_VERSION ?= 1.18.3
GYLLIR_VERSION ?= 1.19.0

main: build
	cd .build ; lualatex main
	cp .build/main.pdf .

# Reruns lualatex only until the auxiliary files kept in .build/ settle.
refs: build
	cd .build ; latexmk -lualatex -interaction=nonstopmode main
	cp .build/main.pdf .

# Keeps the auxiliary files of earlier runs, so cross-references start resolved.
build:
	mkdir -p ./.build
	rsync -a --delete --exclude='.build' --filter='P main.*' \
		--filter='P error_codes.*' --filter='P luatex.*' ./* .build/
	printf '%s\n' '\newcommand{\ymirversion}{$(YMIR_VERSION)}' \
		'\newcommand{\gyllirversion}{$(GYLLIR_VERSION)}' > .build/versions.tex

clean:
	rm -rf .build .build-html site

# Consistency checks over the sources; see BOOK_AUDIT.md.
# BROKKR overrides the reference compiler, e.g. `make check BROKKR=/path/to/brokkr`.
check: check-refs check-listings

check-refs:
	python3 tools/check_refs.py

check-listings:
	python3 tools/check_listings.py $(if $(BROKKR),--compiler $(BROKKR),)

# The compiler error codes, a separate PDF: one page per code.
error-codes: build
	cd .build ; latexmk -lualatex -interaction=nonstopmode error_codes
	cp .build/error_codes.pdf .

# The PDF copies of icons/*.svg that the book includes.
icons:
	for f in icons/*.svg; do inkscape "$$f" --export-type=pdf --export-filename="$${f%.svg}.pdf"; done

# The programs of examples/, zipped to be downloaded alongside the book.
examples:
	rm -f examples.zip
	python3 -m zipfile -c examples.zip examples

# The book as a static website in site/, one page per section; see tools/html/.
# PLAY_BROKKR, a brokkr able to target wasm32-wasip1 (with WASI_SDK_PATH set), gives the listings a Try
# button running their program in the page; an edited one is compiled by the service at PLAY_URL, see
# tools/playground/README.md.
PLAY_BROKKR ?=
PLAY_URL ?= https://play.ymir-lang.org/compile
html:
	python3 tools/html/export_html.py --ymir-version $(YMIR_VERSION) \
		--gyllir-version $(GYLLIR_VERSION) \
		$(if $(PLAY_BROKKR),--play-brokkr $(PLAY_BROKKR) --play-url "$(PLAY_URL)",)


# Publishes site/ to VPS_DIR on the server VPS (an ssh host), in place of what
# it holds; the previous version is kept beside it as VPS_DIR.prev.
VPS ?= vps
VPS_DIR ?= /var/www/ymir-lang/en
deploy-html: html
	test -n "$(VPS_DIR)" && test "$(VPS_DIR)" != /
	ssh $(VPS) 'if [ -d $(VPS_DIR) ]; then rm -rf $(VPS_DIR).prev && cp -a $(VPS_DIR) $(VPS_DIR).prev; fi'
	rsync -rlt --delete --chmod=D775,F664 site/ $(VPS):$(VPS_DIR)/

# Regenerates its sources from the compiler's docs/errors/. BOOTSTRAP overrides
# the compiler repository, see tools/gen_error_codes.py.
gen-error-codes:
	python3 tools/gen_error_codes.py $(if $(BOOTSTRAP),--bootstrap $(BOOTSTRAP),)

.PHONY: main refs build clean check check-refs check-listings error-codes examples icons gen-error-codes html deploy-html
