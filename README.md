# Cybersecurity Notes

[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/stefanovalloncini/cybersecurity-notes)](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest)

LaTeX study notes for the University of Bologna master's programme **Cybersecurity: From Design to Operations** (A.Y. 2026/27). One book, with definitions, worked examples, figures and exercises with solutions, written as the lectures go.

These are personal notes. They are not official course material and are not endorsed by the University of Bologna or the instructors.

## Download

Get the PDF from the [latest release](https://github.com/stefanovalloncini/cybersecurity-notes/releases/latest). Releases trail `main`, so for the newest material build from source.

## Contents

| Part | Module | Status |
|---|---|---|
| I. Foundations and Infrastructure Security | 1. Fundamentals of Security and Cryptography | Complete |
| | 2. Network Security and Administration | In progress |
| | 3. Computer Security and Administration | In progress |
| II. Security Engineering | 4–8. Secure Coding, SAST, Web and Mobile Security, Industrial Control Systems | Not started |
| III. Monitoring, Incident Response and Forensics | 9–12. Malware Analysis, Information Correlation, Incident Response, Cyber Forensics | Not started |
| IV. Governance and Regulation | 13. NIS2 and CRA Regulations | Not started |

## Build

You need TeX Live (tested with 2026) with `latexmk`, `biber` and `latexminted`, which needs Python.

```bash
make        # build the book to out/main.pdf
make check  # build, then fail on any warning
```

To get a self-test copy without solutions, uncomment `\showsolutionsfalse` in `config/config.tex`.

## Contributing

Found a mistake? Open an issue with the section or page. Pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[CC BY-NC-SA 4.0](LICENSE). Lecture slides, recordings and handouts belong to their authors and the University of Bologna and are not covered by it.

Large language models were used in preparing these notes.
