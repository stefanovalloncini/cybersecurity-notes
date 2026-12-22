#!/usr/bin/env python3
"""Checks that po4a loses no text: with empty PO files, every file it writes must be its source."""
import itertools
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
# and between the two arguments of \chapterepigraph, written on two lines. Inside inline code the
# first one is printed, so there it counts.
CONTROL_WORD_SPACE = re.compile(r"(?<!\\)((?:\\\\)*\\[A-Za-z]+) (?=\{)")
EPIGRAPH_SPACE = re.compile(r"(\\chapterepigraph\{(?:[^{}]|\{[^{}]*\})*\}) (?=\{)")
INLINE_CODE = re.compile(r"\\mintinline(?:\[[^]]*\])?\{[^{}]*\}"
                         r"(?:\{(?:\\.|[^{}\\]|\{(?:\\.|[^{}\\])*\})*\}|([^{\s]).*?\1)")


def uncommented(text):
    """The lines of a text with their numbers, without the whole-line comments, which po4a moves to
    the PO file. Code is left as it is."""
    lines, in_code = [], False
    for number, line in enumerate(text.split("\n"), 1):
        if in_code or not line.lstrip().startswith("%"):
            lines.append((number, line))
            if r"\begin{minted}" in line:
                in_code = True
            if r"\end{minted}" in line:
                in_code = False
    return lines


def collapse(text):
    text = " ".join(text.split())
    pieces, end = [], 0
    for code in INLINE_CODE.finditer(text):
        pieces += [CONTROL_WORD_SPACE.sub(r"\1", text[end:code.start()]), code.group()]
        end = code.end()
    pieces.append(CONTROL_WORD_SPACE.sub(r"\1", text[end:]))
    return EPIGRAPH_SPACE.sub(r"\1", "".join(pieces))


def paragraphs(lines):
    """Each paragraph, collapsed, with the number of its first line."""
    found = []
    for blank, group in itertools.groupby(lines, lambda line: not line[1].strip()):
        if not blank:
            group = list(group)
            found.append((group[0][0], collapse("\n".join(line for _, line in group))))
    return found


def around(a, b):
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    start = max(0, i - 60)
    return i, f"    source: {a[start:i + 80]!r}\n    po4a:   {b[start:i + 80]!r}"


def compare(source, output):
    """The first difference between a source and what po4a wrote, or None."""
    a, b = uncommented(source), uncommented(output)
    par_a, par_b = paragraphs(a), paragraphs(b)
    for (line, x), (_, y) in zip(par_a, par_b):
        if x != y:
            if y.startswith(x):
                what = "po4a drops the paragraph break after"
            elif x.startswith(y):
                what = "po4a adds a paragraph break in"
            else:
                what = "text differs in"
            return f"{what} the paragraph at line {line}\n{around(x, y)[1]}"
    if len(par_a) != len(par_b):
        return f"{len(par_a)} paragraphs in the source, {len(par_b)} from po4a"
    code_a, code_b = (MINTED.findall("\n".join(line for _, line in lines)) for lines in (a, b))
    for n, (x, y) in enumerate(zip(code_a, code_b), 1):
        if x != y:
            return f"minted block {n} differs\n{around(x, y)[1]}"
    if len(code_a) != len(code_b):
        return f"{len(code_a)} minted blocks in the source, {len(code_b)} from po4a"
    return None


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    out = WORK / "tex"
    generator = subprocess.run(
        [sys.executable, "scripts/i18n-cfg.py", "--lang", LANG, "--po-dir", str(WORK / "po"),
         "--pot-dir", str(WORK / "pot"), "--out-dir", str(out)],
        capture_output=True, text=True)
    if generator.returncode:
        sys.exit(f"The po4a configuration cannot be generated:\n{generator.stderr}")
    cfg = generator.stdout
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
