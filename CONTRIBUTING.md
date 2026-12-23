# Contributing

To report an error, open an issue, give the section or the page, and say what is wrong. A suggested correction helps. Pull requests are welcome too; `make check` must pass before you open one.

## Building

Requirements: TeX Live with `pdflatex`, `latexmk`, `biber` and `makeindex` (tested with TeX Live 2026), and `latexminted`, which minted 3 uses to highlight code. It ships with TeX Live and needs Python. Translated builds also need `po4a` (for example `brew install po4a`) and `upmendex`, part of TeX Live; the English build needs neither.

```bash
make                  # build the book to out/main.pdf
make chapter name=01  # build one chapter to out/chapters/
make watch            # rebuild on every change
make check            # build, then fail on any problem
make clean            # remove temporary files, keep the PDFs
make install-hooks    # enable the pre-commit hook
```

`make check` fails on any error, warning, bad box, biber warning or makeindex warning, and, if po4a is installed, when po4a would lose or change text of the sources. `make help` lists all targets. `latexmk` can also be run directly: its settings are in `latexmkrc`, and the output goes to `out/`.

<details>
<summary>Troubleshooting</summary>

- **`biber: extracting arm64 binary with lipo failed`** (macOS, Xcode 27): replace TeX Live's universal `biber` with its arm64 slice. Redo this after a `tlmgr update` reinstalls biber.

  ```bash
  TL=/usr/local/texlive/2026/bin/universal-darwin
  sudo cp $TL/biber $TL/biber.universal
  sudo lipo $TL/biber.universal -thin arm64 -output $TL/biber
  ```

- **latexmk says "Nothing to do" but reports an old error**: delete `out/main.fdb_latexmk` and build again.

</details>

## Repository layout

```text
main.tex            document root: front matter, the four parts, back matter
chapters/           one file per module, plus a subfolder per module with one file per topic
config/             title, subtitle, author and academic year; the switch that hides solutions
frontmatter/        copyright page, reading guide
figures/            image files; the drawn figures are TikZ code in the chapters
styles/             LaTeX packages: layout, boxes, code, navigation and index, TikZ styles, cover and openers
styles/rule30/      the Rule 30 pattern of the cover and the part pages, written by scripts/gen_rule30.py
styles/lang/        the fixed labels of each language
bibliography/       references.bib
i18n/               po4a definitions; the translations and the glossary of each language
scripts/            check-build.sh, the log checker behind make check; gen_rule30.py (make motif); i18n*.py, the translation scripts
.githooks/          pre-commit hook (enabled with make install-hooks)
Makefile            build targets
latexmkrc           latexmk settings: output directory, search paths, index sorting, language of a translation
```

## Writing conventions

- Each module is a chapter in `chapters/`. A placeholder chapter has the title and the course outcomes, as a comment in the source, and is filled in when the course reaches the module. A larger module has a subfolder with one file per topic, which the chapter file includes with `\input`.
- Use the provided environments: `definition`, `theorem` and `proof`, `example`, `remark`, `warning`, `exercise` and `solution`, `summary`. A warning is for a mistake that breaks security in practice or a classic trap. Sections close with a summary and `\exercises`; each exercise is followed by its solution.
- An addition to a topic the lecture covered opens with "Beyond the slides.". A topic the course did not cover goes in its own section or subsection titled `Deep dive: ...`. The reading guide explains both.
- Draw figures with the shared TikZ styles of `styles/notes-tikz.sty`, not with per-figure styles. The file defines the node and arrow styles, the packet and header layouts, and the colour roles (for example, red is only for the attacker and for whatever is forged, compromised or blocked).
- The cover, the part pages and the chapter openers are in `styles/notes-motif.sty`. The text of the cover comes from `config/config.tex`. The pattern is committed in `styles/rule30/`; `make motif` regenerates it with `scripts/gen_rule30.py`.
- Write accented characters directly in UTF-8, not as LaTeX commands such as `\'e`. The pre-commit hook rejects such commands in `chapters/`, `config/` and `main.tex`.
- Put a comment on a line of its own, not after text: po4a drops it and `make check` fails.
- Do not write a bare `%` in inline code or in a `\url`: `make check` refuses it. Write such code with `\texttt` and `\%` instead of `\mintinline`. In a `\url`, write `\%` too.
- Declare in `i18n/notes.defs` every new environment, every new macro that takes text and every new macro that stands on its own (with a `*`, like `*exercises`).
- Put a new fixed label (a box name, a heading) in every file of `styles/lang/`, not in the style.

## Index and navigation macros

Mark index entries with the macros of `styles/notes-nav.sty`. Place them directly after the word, with no space before them.

| Macro | Effect | Example |
|---|---|---|
| `\term{...}` | prints the term in bold and indexes it, with a bold page number for the definition | `\term{broadcast storm}` |
| `\acro{...}{...}` | prints nothing; adds the acronym to the list of acronyms and to the index | `\acro{STP}{Spanning Tree Protocol}` |
| `\idxcmd{...}` | prints nothing; adds a command or tool to the index in typewriter | `\idxcmd{iptables}` |
| `\index{...}` | prints nothing; adds any other entry, with `!` for sub-entries | `\index{packet!fragmentation}` |
| `\exercises` | the Exercises heading that closes a section, with a bookmark | `\exercises` |
| `\chaptercontents` | the contents list at the start of a chapter | `\chaptercontents` |
| `\chapterepigraph{...}{...}` | a quotation under the chapter title, after `\label` and before `\chaptercontents` | `\chapterepigraph{text}{source}` |

The comment at the top of `styles/notes-nav.sty` has the full rules, for instance how to write the characters `!`, `@` and `|` in an entry.

## Translations

English is the source. Each source file has a `.po` file per language in `i18n/<lang>/po/`, from which po4a generates the translated `.tex` in `out/<lang>/src/`. Do not edit the generated files. What is not translated, or is out of date, comes out in English, and a build ends by counting it.

```bash
make lang=it                  # build the translation to out/it/main.pdf
make chapter name=01 lang=it  # build one chapter to out/it/chapters/
make check lang=it            # check-po, then build and check; bad boxes are only listed
make status lang=it           # show what is out of date, and the counts of each file
make po lang=it               # create or update the .po files
make glossary lang=it         # create the glossary, or add the terms it lacks
make check-po lang=it         # check the translations against the English and the glossary
```

To check a single file: `python3 scripts/i18n-check.py --lang it i18n/it/po/frontmatter/guide.po`.

To translate or to update a translation:

1. `make po lang=it`. It removes the translations whose English was rewritten or removed, lists them, and adds them to `out/it/lost-translations.txt`. `make distclean` deletes that file.
2. `make glossary lang=it`, and fill in the empty translations in `i18n/it/glossary.tsv` that the entries you translate need.
3. Fill in the empty `msgstr` of the `.po` files. An entry with nothing to translate (`\toprule`, `$2^n$`) gets a copy of its English, or it stays untranslated for ever.
4. In an entry marked `fuzzy` the English has changed: correct the `msgstr` and delete the word `fuzzy`. A `msgstr` with `#-#-#-#-#` is a string translated differently in two files: `make check-po` names them, make the two agree.
5. `make check-po lang=it`.
6. `make check lang=it`.

What `make check-po` wants of a translation:

- Every backslash is written twice in a `.po` file: `\\textbf`.
- The LaTeX commands, `\\,` and `\\` of the English, each as many times (a figure may add `\\`).
- The numbers of the English, in digits, in any order. `.` and `,` between digits are interchangeable.
- In a figure, the numbers in the same order and written the same.
- Index entries, acronyms and the openings as in the glossary.
- Keys (of `\label`, `\cref`, `\cite`), code and maths unchanged. The words in `\text` are translated. The numbers of a formula may take the separators of the language: `15{,}000` and `0.04` become `15{.}000` and `0{,}04`.

It also lists, without failing, the paragraphs that are the same as the English or much shorter.

What else to know:

- One English string has one translation in the whole book. If two files translate it differently, both come out in English.
- When a source file is renamed or moved, rename its `.po` files the same way, with `git mv`.
- Apart from such renames, a commit that changes the English does not touch `i18n/`. A translation pass is a commit of its own.

To add a language, for example `es`, copy `styles/lang/notes-lang-en.tex` to `notes-lang-es.tex` and translate it, including the babel language and the PDF language at the top. Then follow the steps above with `lang=es`: they create `i18n/es/`.
