#!/usr/bin/env python3
"""Checks that po4a loses no text: with empty PO files, every file it writes must be its source."""
import os
import pathlib
import re
import shutil
import subprocess
import sys

WORK = pathlib.Path("out/i18n-roundtrip")
LANG = "it"                  # any language: the PO files are empty
MINTED = re.compile(r"\\begin\{minted\}(.*?)\\end\{minted\}", re.DOTALL)


# Two spaces that po4a drops and TeX ignores: after a control word before a brace (`\smallskip {'),
# and between the two arguments of \chapterepigraph, written on two lines.
IGNORED_SPACES = (
    re.compile(r"(?<!\\)((?:\\\\)*\\[A-Za-z]+) (?=\{)"),
    re.compile(r"(\\chapterepigraph\{(?:[^{}]|\{[^{}]*\})*\}) (?=\{)"),
)


def strip_comments(text):
    """Drops whole-line comments, which po4a moves to the PO file. Code is left as it is."""
    lines, in_code = [], False
    for line in text.split("\n"):
        if in_code or not line.lstrip().startswith("%"):
            lines.append(line)
            if r"\begin{minted}" in line:
                in_code = True
            if r"\end{minted}" in line:
                in_code = False
    return "\n".join(lines)


def collapse(text):
    text = " ".join(text.split())
    for space in IGNORED_SPACES:
        text = space.sub(r"\1", text)
    return text


def around(a, b):
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    start = max(0, i - 60)
    return i, f"    source: {a[start:i + 80]!r}\n    po4a:   {b[start:i + 80]!r}"


def line_of(text, piece):
    """Line of the source on which the first appearance of `piece' ends, or None."""
    words = r"\s+".join(map(re.escape, piece.split()))
    found = re.search(words, text)
    return text.count("\n", 0, found.end()) + 1 if found else None


def compare(source, output):
    """The first difference between a source and what po4a wrote, or None."""
    a, b = strip_comments(source), strip_comments(output)
    if collapse(a) != collapse(b):
        i, context = around(collapse(a), collapse(b))
        line = line_of(source, collapse(a)[max(0, i - 30):i])
        where = f"text differs near line {line}" if line else "text differs"
        return f"{where}\n{context}"
    code_a, code_b = MINTED.findall(a), MINTED.findall(b)
    for n, (x, y) in enumerate(zip(code_a, code_b), 1):
        if x != y:
            return f"minted block {n} differs\n{around(x, y)[1]}"
    if len(code_a) != len(code_b):
        return f"{len(code_a)} minted blocks in the source, {len(code_b)} from po4a"
    return None


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    out = WORK / "tex"
    cfg = subprocess.run(
        [sys.executable, "scripts/i18n-cfg.py", "--lang", LANG, "--po-dir", str(WORK / "po"),
         "--pot-dir", str(WORK / "pot"), "--out-dir", str(out)],
        check=True, capture_output=True, text=True).stdout
    sources = [line.split()[2] for line in cfg.splitlines() if line.startswith("[type:")]
    # po4a creates the PO files, but not all the folders it writes to
    for src in sources:
        for kind in ("po", "pot", "tex"):
            (WORK / kind / src).parent.mkdir(parents=True, exist_ok=True)
    (WORK / "po4a.cfg").write_text(cfg)

    env = dict(os.environ, PERL5OPT=f"{os.environ.get('PERL5OPT', '')} -Ii18n/lib".strip())
    run = subprocess.run(["po4a", str(WORK / "po4a.cfg")], env=env, capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"po4a failed with status {run.returncode}:\n{(run.stdout + run.stderr)[-2000:]}")

    failures = []
    for src in sources:
        if not (out / src).is_file():
            failures.append(f"{src}: po4a wrote no file")
            continue
        difference = compare(pathlib.Path(src).read_text(encoding="utf-8"),
                             (out / src).read_text(encoding="utf-8"))
        if difference:
            failures.append(f"{src}: {difference}")

    if failures:
        print("\n".join(failures))
        sys.exit(f"Round trip failed for {len(failures)} of {len(sources)} files: po4a would lose"
                 " or change text in them.\nLook for a bare % (write \\%, also in inline code) and"
                 " for a comment after text (move it to a line of its own);\nfor a new box or"
                 " macro, declare it in i18n/notes.defs.")
    print(f"Round trip passed: po4a keeps the text of all {len(sources)} source files.")


if __name__ == "__main__":
    main()
