#!/usr/bin/env python3
"""Says what is out of date in a translation. Run it from the repository root; it writes only under
out/<lang>/status/."""
import argparse
import collections
import difflib
import pathlib
import re
import shutil

import i18n_po
import i18n_po4a

STATES = ["current", "outdated", "untranslated"]
HEADINGS = ["current", "out of date", "untranslated"]
CONTEXT = 6                  # unchanged words kept on each side of a change
FRONT = "main.tex + frontmatter/"
CONFLICT = "#-#-#-#-#"


def entries_of(lang):
    """The PO entries of each source file, brought up to date on a copy of i18n/<lang>/po."""
    work = pathlib.Path("out", lang, "status")
    shutil.rmtree(work, ignore_errors=True)
    committed = pathlib.Path("i18n", lang, "po")
    if committed.is_dir():
        shutil.copytree(committed, work / "po")
    sources = i18n_po4a.run(lang, str(work / "po"), str(work / "pot"), str(work / "src"))

    found = {}
    for src in sorted(sources, key=lambda name: (module(name) != FRONT, name)):
        po = work / "po" / pathlib.Path(src).with_suffix(".po")
        # po4a writes no PO file for a source with nothing to translate
        found[src] = i18n_po.read(po) if po.is_file() else []
    return found


def module(src):
    chapter = re.match(r"chapters/(\d+)", src)
    return f"chapter {chapter.group(1)}" if chapter else FRONT


def kind(po4a_type):
    """What to call an entry that is not a plain paragraph, or None."""
    name = re.split(r"[\[{]", po4a_type)[0]
    if name in ("Plain text", ""):
        return None
    if name in ("part", "chapter", "section", "subsection", "subsubsection", "paragraph"):
        return f"{name} title"
    if po4a_type.endswith("[#1]"):
        return f"{name} title"
    if name.startswith("tabular"):
        return "table cell"
    return {"tikzpicture": "figure", "itemize": "list item", "enumerate": "list item"}.get(name, name)


def word_diff(old, new):
    """old and new on one line, as [-removed-] {+added+} among the words around the changes."""
    a, b = old.split(), new.split()
    opcodes = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    if all(op[0] == "equal" for op in opcodes):
        return "(only spaces or line breaks changed) " + shortened(b, True, False)

    pieces = []
    for n, (op, a1, a2, b1, b2) in enumerate(opcodes):
        if op == "equal":
            pieces.append(shortened(a[a1:a2], n > 0, n < len(opcodes) - 1))
            continue
        if a2 > a1:
            pieces.append(f"[-{' '.join(a[a1:a2])}-]")
        if b2 > b1:
            pieces.append(f"{{+{' '.join(b[b1:b2])}+}}")
    return " ".join(pieces)


def shortened(words, after_change, before_change):
    head = CONTEXT if after_change else 0
    tail = CONTEXT if before_change else 0
    if len(words) > head + tail + 1:
        words = words[:head] + ["…"] + words[len(words) - tail:]
    return " ".join(words)


def describe(entry):
    english = " ".join(entry.msgid.split())
    # po4a shares translations between files; where two differ, msgcat puts both in the msgstr,
    # each under a line naming its PO file
    if entry.msgstr.startswith(CONFLICT):
        names = re.findall(re.escape(CONFLICT) + r"  (\S+\.po)\b", entry.msgstr)
        text = f"(translated differently in {' and '.join(names)}: make them agree) {english}"
    elif entry.previous is None:
        text = f"(the previous English was not kept) {english}"
    else:
        text = word_diff(entry.previous, entry.msgid)
    label = kind(entry.type)
    return f"[{label}] {text}" if label else text


def table(files):
    """The counts of each file, then of each module and of the book."""
    counts = {src: collections.Counter(e.state for e in entries) for src, entries in files.items()}
    modules = {}
    for src, count in counts.items():
        modules.setdefault(module(src), collections.Counter()).update(count)

    width = max(map(len, [*counts, *modules]))

    def row(name, cells):
        return f"{name:<{width}}" + "".join(f"  {cell:>{len(h)}}" for h, cell in zip(HEADINGS, cells))

    def counted(name, count):
        return row(name, [count[state] for state in STATES])

    return [row("File", HEADINGS), *(counted(*item) for item in counts.items()),
            "", row("Module", HEADINGS), *(counted(*item) for item in modules.items()),
            counted("book", sum(modules.values(), collections.Counter()))]


def out_of_date(files):
    """The out-of-date entries of each file that has any, and a closing line."""
    lines, total, affected = [], 0, 0
    for src, entries in files.items():
        stale = [e for e in entries if e.state == "outdated"]
        if stale:
            lines += ["", src, *(f"  {describe(e)}" for e in stale)]
            total += len(stale)
            affected += 1
    if not total:
        return ["", "Nothing is out of date."]
    return ["", "Out of date ([-old English-] {+new English+}):", *lines, "",
            f"Out of date: {total} {'entry' if total == 1 else 'entries'}"
            f" in {affected} {'file' if affected == 1 else 'files'}."]


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    files = entries_of(p.parse_args().lang)
    # last, so that it is what stays on screen, below the sixty lines of counts
    print("\n".join(table(files) + out_of_date(files)))


if __name__ == "__main__":
    main()
