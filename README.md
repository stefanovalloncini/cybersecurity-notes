# Cybersecurity Notes

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/stefanovalloncini/cybersecurity-notes)](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest)

LaTeX study notes for the University of Bologna master's programme **Cybersecurity: From Design to Operations** (A.Y. 2026/2027). The repository holds one book, built to a single PDF, with definitions, theorems, worked examples, figures, and exercises with solutions. The notes grow as the lectures take place.

> [!NOTE]
> These are personal notes, not official course material, and they are not endorsed by the University of Bologna or by the instructors. Lecture slides and recordings are not in this repository.

## Download

The PDF of the latest release is on the [Releases page](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest).

Releases lag behind `main`. The latest one, v0.4 (21 December 2026), covers modules 1 to 3. To read newer material, [build from source](#building-from-source).

## What is inside

The book has 13 modules in 4 parts, following the programme. Each module is one chapter.

| Part | Module | Status |
|---|---|---|
| I. Foundations and Infrastructure Security | 1. Fundamentals of Security and Cryptography | Complete |
| | 2. Network Security and Administration | In progress |
| | 3. Computer Security and Administration | In progress |
| II. Security Engineering | 4. Secure Coding | Placeholder |
| | 5. Static Application Security Testing (workshop) | Placeholder |
| | 6. Web App Security and Testing | Placeholder |
| | 7. Mobile Security and Testing | Placeholder |
| | 8. Industrial Control Systems | Placeholder |
| III. Security Monitoring, Incident Response, and Forensics | 9. Malware Analysis and Detection | Placeholder |
| | 10. Information Correlation | Placeholder |
| | 11. Incident Response | Placeholder |
| | 12. Cyber Forensics | Placeholder |
| IV. Governance and Regulation | 13. NIS2 and CRA Regulations | Placeholder |

A placeholder has the chapter title and the course outcomes, as a comment in the source, and no text yet. It is filled in when the course reaches the module.

## What the PDF offers

Boxes mark the kinds of content, each with its own colour: definitions, theorems (with proofs), examples, remarks, and warnings. A warning is for a mistake that breaks security in practice or a classic trap.

Sections close with a summary box and an **Exercises** heading. Exercises are numbered by chapter, and each is followed by its solution. The solutions can be hidden for self-testing (see [Building from source](#building-from-source)).

To find things quickly:

- a short main contents, and a contents list at the start of each chapter;
- PDF bookmarks down to paragraph titles, including the Summary and Exercises entries;
- clickable running heads;
- at the back, a list of definitions and theorems, a list of acronyms, and an index.

## Building from source

Requirements:

- TeX Live with `pdflatex`, `latexmk`, `biber` and `makeindex` (tested with TeX Live 2026);
- `latexminted`, which minted 3 uses to highlight code. It ships with TeX Live and needs Python.

```bash
git clone https://github.com/stefanovalloncini/cybersecurity-notes.git
cd cybersecurity-notes
make all             # build the book to out/main.pdf
```

The other targets:

```bash
make chapter name=01 # build one chapter to out/chapters/
make watch           # rebuild on every change
make check           # build, then fail on any problem
make clean           # remove temporary files, keep the PDFs
```

`make check` fails on any error, warning, bad box, biber warning or makeindex warning. `make help` lists all targets. `latexmk` can also be run directly: its settings are in `latexmkrc`, and the output goes to `out/`.

To build a self-test version without solutions, uncomment `\showsolutionsfalse` in `config/config.tex`.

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

## Contributing

To report an error, open an issue and give the section or the page, and say what is wrong. A suggested correction helps. Pull requests are welcome too.

Conventions for writing:

- Each module is a chapter in `chapters/`. A larger module has a subfolder with one file per topic, which the chapter file includes with `\input`.
- Use the provided environments: `definition`, `theorem` and `proof`, `example`, `remark`, `warning`, `exercise` and `solution`, `summary`.
- An addition to a topic the lecture covered opens with "Beyond the slides.". A topic the course did not cover goes in its own section or subsection titled `Deep dive: ...`. The reading guide explains both.
- Draw figures with the shared TikZ styles of `styles/notes-tikz.sty`, not with per-figure styles. The file defines the node and arrow styles, the packet and header layouts, and the colour roles (for example, red is only for the attacker and for whatever is forged, compromised or blocked).
- The cover, the part pages and the chapter openers are in `styles/notes-motif.sty`. The text of the cover comes from `config/config.tex`. The pattern is committed in `styles/rule30/`; `make motif` regenerates it with `scripts/gen_rule30.py`.
- Write accented characters directly in UTF-8, not as LaTeX commands such as `\'e`. Run `make install-hooks` to enable the pre-commit hook, which rejects such commands in `chapters/`, `config/` and `main.tex`.
- Mark index entries with the macros of `styles/notes-nav.sty`. Place them directly after the word, with no space before them.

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

`make check` must pass before you open a pull request.

## Licence

- **Notes** (text, figures, exercises): [CC BY-NC-SA 4.0](LICENSE)
- **LaTeX template and build files** (`styles/`, `scripts/`, `Makefile`, `latexmkrc`, `.githooks/`): [MIT](LICENSE-CODE)

Lecture slides, recordings and handouts belong to their authors and the University of Bologna, and are not covered by these licences.

Large language models were used in preparing these notes.
