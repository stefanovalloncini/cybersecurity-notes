MAIN  = main
SHELL = /bin/sh

PROJECT_ROOT := $(shell pwd)

TEXLIVE_BIN := $(shell ls -d /usr/local/texlive/20*/bin/universal-darwin 2>/dev/null | sort -r | head -1)
ifneq ($(TEXLIVE_BIN),)
export PATH := $(TEXLIVE_BIN):$(PATH)
endif

OUTROOT = out
OUTDIR  = $(OUTROOT)
LATEXMK = latexmk
CHECK_BUILD = sh scripts/check-build.sh

# lang=xx builds a translation in out/xx, from the sources that po4a generates in out/xx/src.
ifneq ($(lang),)
TRANSLATIONS := $(filter-out en,$(patsubst styles/lang/notes-lang-%.tex,%,$(wildcard styles/lang/notes-lang-*.tex)))
ifeq ($(lang),en)
$(error English is the source: build it without lang)
endif
ifneq ($(words $(lang)) $(filter $(lang),$(TRANSLATIONS)),1 $(lang))
$(error Unknown language '$(lang)'; available: $(TRANSLATIONS))
endif
OUTDIR := $(OUTROOT)/$(lang)
SRCPREFIX = $(OUTDIR)/src/
PREPARE = translate
# the name is checked before the translation, which takes half a minute
CHAPTER_PREPARE = check-chapter translate
CHECK_BUILD += --translation
# fails in seconds, before a build that takes minutes
CHECK_PO = check-po
# the last line of a build, so that a partly English PDF is not taken for a finished one
COUNT = @python3 scripts/i18n-status.py --lang $(lang) --built
I18N_PO4A = python3 scripts/i18n_po4a.py --lang $(lang) --pot-dir $(OUTDIR)/pot --out-dir $(OUTDIR)/src
export NOTES_LANG := $(lang)
export NOTES_TREE := $(PROJECT_ROOT)/$(OUTDIR)/src
endif

.PHONY: all watch chapter check check-tools check-chapter translate check-po4a check-upmendex po status check-po glossary motif clean distclean install-hooks help

all: check-tools $(PREPARE)
	@mkdir -p $(OUTDIR)
	$(LATEXMK) -outdir=$(OUTDIR) $(SRCPREFIX)$(MAIN).tex
	$(COUNT)

ifeq ($(lang),)
watch: check-tools
	@mkdir -p $(OUTDIR)
	$(LATEXMK) -outdir=$(OUTDIR) -pvc $(MAIN).tex
else
watch:
	@echo "Error: make watch does not support lang: latexmk would watch the generated files, not the sources."; exit 1
endif

FIND_CHAPTER = find chapters -maxdepth 1 -name "*$(name)*.tex" | sort | head -n 1
NO_NAME = echo "Usage: make chapter name=01"; exit 1
NO_CHAPTER = echo "Error: chapter '$(name)' not found in chapters/"; exit 1

chapter: check-tools $(CHAPTER_PREPARE)
	@if [ -z "$(name)" ]; then $(NO_NAME); fi; \
	CHAPTER_FILE=$$($(FIND_CHAPTER)); \
	if [ -z "$$CHAPTER_FILE" ]; then $(NO_CHAPTER); fi; \
	mkdir -p $(OUTDIR)/chapters; \
	$(LATEXMK) -cd -outdir=$(PROJECT_ROOT)/$(OUTDIR)/chapters "$(SRCPREFIX)$$CHAPTER_FILE"
	$(COUNT)

check-chapter:
	@if [ -z "$(name)" ]; then $(NO_NAME); fi; \
	if [ -z "$$($(FIND_CHAPTER))" ]; then $(NO_CHAPTER); fi

check: $(CHECK_PO) all
	@$(CHECK_BUILD) $(OUTDIR)/$(MAIN)
ifeq ($(lang),)
	@if command -v po4a >/dev/null 2>&1; then python3 scripts/i18n-roundtrip.py; \
	else echo "po4a not installed: translation round-trip check skipped."; fi
endif

check-tools:
	@biber --version >/dev/null 2>&1 || { echo "Error: biber does not run (see 'biber --version' and Troubleshooting in README.md)."; exit 1; }
	@latexminted --version >/dev/null 2>&1 || { echo "Error: latexminted does not run; minted needs it to highlight code."; exit 1; }

# A build copies the PO files because po4a updates the ones it is given: only `make po' writes
# under i18n/.
translate: check-po4a check-upmendex
	@rm -rf $(OUTDIR)/po $(OUTDIR)/pot $(OUTDIR)/src
	@mkdir -p $(OUTDIR)
	@if [ -d i18n/$(lang)/po ]; then cp -R i18n/$(lang)/po $(OUTDIR)/po; fi
	$(I18N_PO4A) --po-dir $(OUTDIR)/po

ifeq ($(lang),)
po:
	@echo "Usage: make po lang=it"; exit 1
else
po: check-po4a
	@rm -rf $(OUTDIR)/pot $(OUTDIR)/src
	@mkdir -p $(OUTDIR)
	python3 scripts/i18n-po.py --lang $(lang)
endif

# Works on a copy of the PO files, in out/XX/status/.
ifeq ($(lang),)
status:
	@echo "Usage: make status lang=it"; exit 1
else
status: check-po4a
	@python3 scripts/i18n-status.py --lang $(lang)
endif

ifeq ($(lang),)
check-po:
	@echo "Usage: make check-po lang=it"; exit 1

glossary:
	@echo "Usage: make glossary lang=it"; exit 1
else
check-po:
	@python3 scripts/i18n-check.py --lang $(lang)

glossary:
	@python3 scripts/i18n-glossary.py --lang $(lang)
endif

check-po4a:
	@command -v po4a >/dev/null 2>&1 || { echo "Error: po4a is not installed; make po, make status and builds with lang need it."; exit 1; }

check-upmendex:
	@command -v upmendex >/dev/null 2>&1 || { echo "Error: upmendex is not installed; a build with lang needs it to sort the index (it is part of TeX Live)."; exit 1; }

# The Rule 30 pattern of the cover and the part pages. The files are committed: the build only
# reads them.
motif:
	python3 scripts/gen_rule30.py styles/rule30

clean:
	find . -path ./.git -prune -o -type f \( -name "*.aux" -o -name "*.log" -o -name "*.out" \
		-o -name "*.toc" -o -name "*.lof" -o -name "*.lot" \
		-o -name "*.fls" -o -name "*.fdb_latexmk" \
		-o -name "*.synctex.gz" -o -name "*.synctex(busy)" -o -name "*.xdv" \
		-o -name "*.bbl" -o -name "*.blg" -o -name "*.bcf" -o -name "*.run.xml" \
		-o -name "*.idx" -o -name "*.ind" -o -name "*.ilg" -o -name "*.loe" \
		-o -name "*.pyg" -o -name "*.data.minted" \) -print -delete
	find . -type d -name "_minted*" -exec rm -rf {} + 2>/dev/null || true

distclean: clean
	rm -rf $(OUTROOT)

install-hooks:
	git config core.hooksPath .githooks
	@echo "Hooks installed (.githooks/pre-commit will run on every commit)."

help:
	@echo "Targets:"
	@echo "  all              build out/main.pdf"
	@echo "  watch            rebuild on every change"
	@echo "  chapter name=XX  build a single chapter -> out/chapters/ (e.g. name=01)"
	@echo "  check            build, then fail on errors, warnings, bad boxes, biber or makeindex warnings;"
	@echo "                   then, if po4a is installed, check that po4a loses no text"
	@echo "  lang=XX          with all, chapter or check: the translation, in out/XX/ (e.g. lang=it);"
	@echo "                   check then runs check-po first and lists bad boxes without"
	@echo "                   failing on them"
	@echo "  po lang=XX       create or update the PO files in i18n/XX/po/"
	@echo "  status lang=XX   what is out of date in a translation, and the counts of each file"
	@echo "  check-po lang=XX check the translations for lost references, maths, index entries and more"
	@echo "  glossary lang=XX create i18n/XX/glossary.tsv, or add the terms it does not have"
	@echo "  check-tools      verify that biber and latexminted run"
	@echo "  motif            regenerate the Rule 30 pattern of the cover and part pages (styles/rule30/)"
	@echo "  clean            remove temp files (keep PDFs)"
	@echo "  distclean        remove out/ entirely"
	@echo "  install-hooks    use .githooks/ as the git hooks dir"
