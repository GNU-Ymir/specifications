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
# PLAY_BROKKR, a brokkr able to target wasm32-wasip1 (with WASI_SDK_PATH set), gives the listings a Run
# button running their program in the page, and an Open button opening it in the playground at PLAYGROUND, see
# tools/playground/README.md.
PLAY_BROKKR ?=
PLAYGROUND ?= https://play.ymir-lang.org/
html:
	python3 tools/html/export_html.py --ymir-version $(YMIR_VERSION) \
		--gyllir-version $(GYLLIR_VERSION) \
		$(if $(PLAY_BROKKR),--play-brokkr $(PLAY_BROKKR) --playground "$(PLAYGROUND)",)

# The playground of play.ymir-lang.org in PLAY_PAGE; see tools/playground/README.md.
PLAY_PAGE ?= .build-html/play-page
play-page:
	python3 tools/playground/build_page.py $(PLAY_PAGE)

# Publishes site/ to VPS_DIR on the server VPS (an ssh host), in place of what
# it holds; the previous version is kept beside it as VPS_DIR.prev.
VPS ?= vps
VPS_DIR ?= /var/www/ymir-lang/en
#
# The listings get their Try button from the latest brokkr release, downloaded with the wasi-sdk into
# PLAY_TOOLCHAIN by tools/playground/fetch-brokkr.sh; the site goes without the buttons, with a warning, when
# that release does not compile for wasm32-wasip1. With them, the compile service of the edited programs is
# installed first on PLAY_HOST (an ssh host), in PLAY_DIR (from its home), with the same release, on
# PLAY_BIND:PLAY_PORT, behind the reverse proxy of play.ymir-lang.org at PLAY_PROXY, for the pages of
# PLAY_ORIGINS (tools/playground/install-service.sh), then reached from the VPS: the site is not updated if
# either fails. The VPS reaches the NUC over WireGuard, as for GitLab and Plane. The playground is then
# published to PLAY_SITE_DIR on the VPS.
PLAY_TOOLCHAIN ?= .build-html/toolchain
WASI_SDK_VERSION ?= 35
PLAY_HOST ?= nuc
PLAY_DIR ?= ymir-play
PLAY_BIND ?= 10.8.0.2
PLAY_PORT ?= 8790
PLAY_PROXY ?= 10.8.0.1
PLAY_ORIGINS ?= https://ymir-lang.org https://www.ymir-lang.org
PLAY_SITE_DIR ?= /var/www/ymir-lang/play
deploy-html:
	test -n "$(VPS_DIR)" && test "$(VPS_DIR)" != /
	test -n "$(PLAY_SITE_DIR)" && test "$(PLAY_SITE_DIR)" != /
	brokkr=$$(tools/playground/fetch-brokkr.sh $(PLAY_TOOLCHAIN) $(WASI_SDK_VERSION)) || { \
		echo "deploy-html: WARNING: the site is published without its Try buttons" >&2; brokkr=; }; \
	WASI_SDK_PATH=$(abspath $(PLAY_TOOLCHAIN))/wasi-sdk-$(WASI_SDK_VERSION) $(MAKE) html PLAY_BROKKR=$$brokkr \
		|| exit 1; \
	if [ -n "$$brokkr" ]; then \
		tag=$${brokkr%/brokkr}; tag=$${tag##*/brokkr-}; \
		rsync -rlt --exclude=__pycache__ tools/playground/ $(PLAY_HOST):$(PLAY_DIR)/ \
		&& ssh $(PLAY_HOST) "$(PLAY_DIR)/install-service.sh $$tag $(WASI_SDK_VERSION) $(PLAY_BIND) $(PLAY_PORT) \
			$(PLAY_PROXY) $(PLAY_ORIGINS)" \
		&& ssh $(VPS) "curl -fs -o /dev/null http://$(PLAY_BIND):$(PLAY_PORT)/health" \
		|| { echo "deploy-html: the compile service is not installed on $(PLAY_HOST), or the VPS does not" \
			"reach it on $(PLAY_BIND):$(PLAY_PORT): the site is not updated" >&2; \
			exit 1; }; \
		$(MAKE) play-page \
		&& rsync -rlt --delete --chmod=D775,F664 $(PLAY_PAGE)/ $(VPS):$(PLAY_SITE_DIR)/ || exit 1; \
	fi
	ssh $(VPS) 'if [ -d $(VPS_DIR) ]; then rm -rf $(VPS_DIR).prev && cp -a $(VPS_DIR) $(VPS_DIR).prev; fi'
	rsync -rlt --delete --chmod=D775,F664 site/ $(VPS):$(VPS_DIR)/

# Regenerates its sources from the compiler's docs/errors/. BOOTSTRAP overrides
# the compiler repository, see tools/gen_error_codes.py.
gen-error-codes:
	python3 tools/gen_error_codes.py $(if $(BOOTSTRAP),--bootstrap $(BOOTSTRAP),)

.PHONY: main refs build clean check check-refs check-listings error-codes examples icons gen-error-codes html play-page deploy-html
