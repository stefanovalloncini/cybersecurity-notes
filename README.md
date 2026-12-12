# Cybersecurity Notes

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/stefanovalloncini/cybersecurity-notes)](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest)

LaTeX study notes for the Master's Program in **Cybersecurity: From Design to Operations** (A.Y. 2026/2027), with definitions, worked examples and exam-style exercises.

> [!NOTE]
> These are personal notes, not official course material. Lecture slides and handouts are not included.

## Download

Get the latest PDF from the [Releases page](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest).

## Contents

| Part | Modules |
|---|---|
| **I. Foundations and Infrastructure Security** | 01 Fundamentals of Security and Cryptography · 02 Network Security and Administration · 03 Computer Security and Administration |
| **II. Security Engineering** | 04 Secure Coding · 05 SAST Workshop · 06 Web App Security and Testing · 07 Mobile Security and Testing · 08 Industrial Control Systems |
| **III. Monitoring, Incident Response, and Forensics** | 09 Malware Analysis and Detection · 10 Information Correlation · 11 Incident Response · 12 Cyber Forensics |
| **IV. Governance and Regulation** | 13 NIS2 and CRA Regulations |

## Building from source

Requirements: TeX Live 2026 (with `biber`) and `latexminted` or Python Pygments.

```bash
make all             # build the full book -> out/main.pdf
make chapter name=01 # build a single chapter
make watch           # rebuild on changes
make check           # build and fail on any warning
```

Run `make help` for all targets. Running `latexmk` directly works too, since settings live in `latexmkrc`.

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

## Contributing

Corrections and suggestions are welcome via issues or pull requests.

- Each module is a chapter in `chapters/`; larger modules are split into one file per topic in a subfolder.
- Use the provided environments: `definition`, `theorem`/`proof`, `example`, `remark`, `warning`, `exercise`/`solution`, `summary`.
- Draw figures with the shared TikZ styles of `styles/notes-tikz.sty` (boxes, arrows, colour roles, packet and header layouts), not with per-figure styles.
- Write accented characters directly in UTF-8. Run `make install-hooks` to enable the pre-commit check.

## License

- **Notes** (text, figures, exercises): [CC BY-NC-SA 4.0](LICENSE)
- **LaTeX template and build files** (`styles/`, `Makefile`, `latexmkrc`, `scripts/`, `.githooks/`): [MIT](LICENSE-CODE)

Course slides, recordings and handouts belong to their authors and the University of Bologna and are not covered by these licenses.

Large language models were used in preparing these notes.
