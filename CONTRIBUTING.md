# Contributing

To report an error, open an issue, give the section or the page, and say what is wrong. A suggested correction helps. Pull requests are welcome too; `make check` must pass before you open one.

## Building

Requirements: TeX Live with `pdflatex`, `latexmk`, `biber` and `makeindex` (tested with TeX Live 2026), and `latexminted`, which minted 3 uses to highlight code. It ships with TeX Live and needs Python.

```bash
make                  # build the book to out/main.pdf
make chapter name=01  # build one chapter to out/chapters/
make watch            # rebuild on every change
make check            # build, then fail on any problem
make clean            # remove temporary files, keep the PDFs
make install-hooks    # enable the pre-commit hook
```

`make check` fails on any error, warning, bad box, biber warning or makeindex warning. `make help` lists all targets. `latexmk` can also be run directly: its settings are in `latexmkrc`, and the output goes to `out/`.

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
styles/             LaTeX packages: layout, boxes, code, navigation and index, TikZ styles, cover and openers
styles/rule30/      the Rule 30 pattern of the cover and the part pages, written by scripts/gen_rule30.py
bibliography/       references.bib
scripts/            check-build.sh, the log checker behind make check; gen_rule30.py (make motif)
.githooks/          pre-commit hook (enabled with make install-hooks)
Makefile            build targets
latexmkrc           latexmk settings: output directory, search paths, makeindex style
```

## Writing conventions

- Each module is a chapter in `chapters/`. A placeholder chapter has the title and the course outcomes, as a comment in the source, and is filled in when the course reaches the module. A larger module has a subfolder with one file per topic, which the chapter file includes with `\input`.
- Use the provided environments: `definition`, `theorem` and `proof`, `example`, `remark`, `warning`, `exercise` and `solution`, `summary`. A warning is for a mistake that breaks security in practice or a classic trap. Sections close with a summary and `\exercises`; each exercise is followed by its solution.
- An addition to a topic the lecture covered opens with "Beyond the slides.". A topic the course did not cover goes in its own section or subsection titled `Deep dive: ...`. The reading guide explains both.
- Draw figures with the shared TikZ styles of `styles/notes-tikz.sty`, not with per-figure styles. The file defines the node and arrow styles, the packet and header layouts, and the colour roles (for example, red is only for the attacker and for whatever is forged, compromised or blocked).
- The cover, the part pages and the chapter openers are in `styles/notes-motif.sty`. The text of the cover comes from `config/config.tex`. The pattern is committed in `styles/rule30/`; `make motif` regenerates it with `scripts/gen_rule30.py`.
- Write accented characters directly in UTF-8, not as LaTeX commands such as `\'e`. The pre-commit hook rejects such commands in `chapters/`, `config/` and `main.tex`.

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
