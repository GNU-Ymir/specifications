# Versions of the tools the book documents, typeset through \ymirversion and
# \gyllirversion. Override on the command line, e.g. `make refs YMIR_VERSION=1.3`.
YMIR_VERSION ?= 1.19.1
GYLLIR_VERSION ?= 1.20.0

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
# The listings get their Run and Open buttons from the latest brokkr release, downloaded with the wasi-sdk
# into PLAY_TOOLCHAIN by tools/playground/fetch-brokkr.sh; the site goes without the buttons, with a warning,
# when that release does not compile for wasm32-wasip1. With them, the same release is first deployed to the
# compile service of the playground (play-service), and the site is not updated if that fails. The
# playground is then published to PLAY_SITE_DIR on the VPS.
PLAY_TOOLCHAIN ?= .build-html/toolchain
WASI_SDK_VERSION ?= 35
PLAY_HOST ?= nuc
PLAY_DIR ?= /opt/ymir-play
PLAY_BIND ?= 10.8.0.2
PLAY_PORT ?= 8790
PLAY_PROXY ?= 10.8.0.1
PLAY_SITE_DIR ?= /var/www/ymir-lang/play
deploy-html:
	test -n "$(VPS_DIR)" && test "$(VPS_DIR)" != /
	test -n "$(PLAY_SITE_DIR)" && test "$(PLAY_SITE_DIR)" != /
	brokkr=$$(tools/playground/fetch-brokkr.sh $(PLAY_TOOLCHAIN) $(WASI_SDK_VERSION)) || { \
		echo "deploy-html: WARNING: the site is published without its Run and Open buttons" >&2; brokkr=; }; \
	WASI_SDK_PATH=$(abspath $(PLAY_TOOLCHAIN))/wasi-sdk-$(WASI_SDK_VERSION) $(MAKE) html PLAY_BROKKR=$$brokkr \
		|| exit 1; \
	if [ -n "$$brokkr" ]; then \
		tag=$${brokkr%/brokkr}; tag=$${tag##*/brokkr-}; \
		$(MAKE) play-service PLAY_TAG=$$tag \
		|| { echo "deploy-html: the compile service is not deployed: the site is not updated" >&2; exit 1; }; \
		$(MAKE) play-page \
		&& rsync -rlt --delete --chmod=D775,F664 $(PLAY_PAGE)/ $(VPS):$(PLAY_SITE_DIR)/ || exit 1; \
	fi
	ssh $(VPS) 'if [ -d $(VPS_DIR) ]; then rm -rf $(VPS_DIR).prev && cp -a $(VPS_DIR) $(VPS_DIR).prev; fi'
	rsync -rlt --delete --chmod=D775,F664 site/ $(VPS):$(VPS_DIR)/

# Serves the book at http://localhost:SERVE_PORT/ and the playground at SERVE_PLAY_PORT, built as deploy-html
# builds them, from the brokkr release PLAY_TAG (the latest by default); the compile service runs on
# SERVE_SERVICE_PORT, its cache in .build-html/play-cache (tools/playground/serve.py). Ctrl+C stops them.
SERVE_PORT ?= 8000
SERVE_PLAY_PORT ?= 8001
SERVE_SERVICE_PORT ?= 8790
serve:
	brokkr=$$(tools/playground/fetch-brokkr.sh $(PLAY_TOOLCHAIN) $(WASI_SDK_VERSION) $(PLAY_TAG)) || { \
		echo "serve: WARNING: the site is served without its Run and Open buttons" >&2; brokkr=; }; \
	sdk=$(abspath $(PLAY_TOOLCHAIN))/wasi-sdk-$(WASI_SDK_VERSION); \
	WASI_SDK_PATH=$$sdk $(MAKE) html PLAY_BROKKR=$$brokkr PLAYGROUND=http://localhost:$(SERVE_PLAY_PORT)/ \
		|| exit 1; \
	if [ -n "$$brokkr" ]; then \
		$(MAKE) play-page || exit 1; \
		exec python3 tools/playground/serve.py --site site --site-port $(SERVE_PORT) --page $(PLAY_PAGE) \
			--page-port $(SERVE_PLAY_PORT) --service-port $(SERVE_SERVICE_PORT) \
			-- --brokkr $$brokkr --wasi-sdk $$sdk --cache .build-html/play-cache; \
	fi; \
	exec python3 tools/playground/serve.py --site site --site-port $(SERVE_PORT)

# Sets up, once, the compile service of the playground on PLAY_HOST (an ssh host) as the system unit ymir-play,
# reading PLAY_DIR, on PLAY_BIND:PLAY_PORT behind the reverse proxy of play.ymir-lang.org at PLAY_PROXY: it asks
# the sudo password of PLAY_HOST (tools/playground/setup-service.sh). Then deploys the service.
play-setup:
	rsync -t tools/playground/setup-service.sh $(PLAY_HOST):.ymir-play-setup.sh
	ssh -t $(PLAY_HOST) sh .ymir-play-setup.sh $(PLAY_DIR) $(PLAY_BIND) $(PLAY_PORT) $(PLAY_PROXY)
	$(MAKE) play-service

# Deploys the brokkr release PLAY_TAG (the latest by default) to the compile service on PLAY_HOST
# (tools/playground/install-service.sh), and checks that the VPS reaches it and that it compiles a program. The
# VPS reaches the NUC over WireGuard, as for GitLab and Plane.
PLAY_TAG ?=
play-service:
	brokkr=$$(tools/playground/fetch-brokkr.sh $(PLAY_TOOLCHAIN) $(WASI_SDK_VERSION) $(PLAY_TAG)) || exit 1; \
	tag=$${brokkr%/brokkr}; tag=$${tag##*/brokkr-}; \
	ssh $(PLAY_HOST) test -f /etc/systemd/system/ymir-play.service \
	|| { echo "play-service: the unit ymir-play is not set up on $(PLAY_HOST): run make play-setup once" >&2; \
		exit 1; }; \
	rsync -rlt --exclude=__pycache__ --exclude=/toolchain tools/playground/ $(PLAY_HOST):$(PLAY_DIR)/ \
	&& ssh $(PLAY_HOST) "$(PLAY_DIR)/install-service.sh $$tag $(WASI_SDK_VERSION)" \
	&& ssh $(VPS) sh -s $(PLAY_BIND) $(PLAY_PORT) < tools/playground/check-service.sh

# Regenerates its sources from the compiler's docs/errors/. BOOTSTRAP overrides
# the compiler repository, see tools/gen_error_codes.py.
gen-error-codes:
	python3 tools/gen_error_codes.py $(if $(BOOTSTRAP),--bootstrap $(BOOTSTRAP),)

.PHONY: main refs build clean check check-refs check-listings error-codes examples icons gen-error-codes html play-page deploy-html serve play-setup play-service
