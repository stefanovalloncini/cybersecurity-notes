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
LOST_WORDS = 20              # enough of a lost translation's English to recognise it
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


def lost_translations(lang, files):
    """The translated entries of i18n/<lang>/po that nothing uses after the update, by source file.
    The PO files of sources that are gone are not read."""
    used = [e for entries in files.values() for e in entries if e.msgstr]
    english = {e.msgid for e in used} | {e.previous for e in used}
    # an entry already fuzzy keeps its previous English when its English changes again
    fuzzy = {(e.previous, e.msgstr) for e in used if e.fuzzy}

    lost = {}
    for src in files:
        po = pathlib.Path("i18n", lang, "po", src).with_suffix(".po")
        if not po.is_file():
            continue
        gone = [e for e in i18n_po.read(po) if e.msgstr and e.msgid not in english
                and not (e.fuzzy and (e.previous, e.msgstr) in fuzzy)]
        if gone:
            lost[src] = gone
    return lost


def module(src):
    chapter = re.match(r"chapters/(\d+)", src)
    return f"chapter {chapter.group(1)}" if chapter else FRONT


def kind(po4a_type):
    """What to call an entry that is not a plain paragraph, or None."""
    name = re.split(r"[\[{]", po4a_type)[0]
    if name in ("Plain text", ""):
        return None
    if name == "item":
        return "list item"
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


def labelled(entry, text):
    label = kind(entry.type)
    return f"[{label}] {text}" if label else text


def describe(entry):
    english = " ".join(entry.msgid.split())
    # po4a shares translations between files; where two differ, msgcat puts both in the msgstr,
    # each under a line naming its PO file
    if entry.msgstr.startswith(CONFLICT):
        names = re.findall(re.escape(CONFLICT) + r"  (\S+\.po)\b", entry.msgstr)
        text = f"(translated differently in {' and '.join(names)}: make them agree) {english}"
    elif entry.previous is None:
        text = f"(the previous English was not kept) {english}"
    elif entry.previous == entry.msgid:
        # edited and then put back, after make po had marked it
        text = f"(the English is as translated, but still marked fuzzy) {english}"
    else:
        text = word_diff(entry.previous, entry.msgid)
    return labelled(entry, text)


def describe_lost(entry):
    words = (entry.previous or entry.msgid).split()
    if len(words) > LOST_WORDS:
        words = words[:LOST_WORDS] + ["…"]
    return labelled(entry, " ".join(words))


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


def listed(by_file, describe_one):
    """The lines that name each file and its entries, and how many of them there are."""
    lines = []
    for src, entries in by_file.items():
        lines += ["", src, *(f"  {describe_one(e)}" for e in entries)]
    total = sum(map(len, by_file.values()))
    return lines, total


def number(count, one, many):
    return f"{count} {one if count == 1 else many}"


def out_of_date(files, lost):
    """The out-of-date entries, then the lost translations, then a closing line."""
    stale = {src: [e for e in entries if e.state == "outdated"] for src, entries in files.items()}
    stale = {src: entries for src, entries in stale.items() if entries}
    report, closing = [], []

    if stale:
        lines, total = listed(stale, describe)
        report += ["", "Out of date ([-old English-] {+new English+}):", *lines]
        closing.append(f"Out of date: {number(total, 'entry', 'entries')}"
                       f" in {number(len(stale), 'file', 'files')}.")
    if lost:
        lines, total = listed(lost, describe_lost)
        report += ["", "Translations no longer used, because their English was rewritten or removed"
                       " (old English):", *lines]
        closing.append(f"No longer used: {number(total, 'translation', 'translations')}"
                       f" in {number(len(lost), 'file', 'files')}.")
    return report + ["", " ".join(closing) or "Nothing is out of date."]


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    lang = p.parse_args().lang
    files = entries_of(lang)
    # last, so that it is what stays on screen, below the sixty lines of counts
    print("\n".join(table(files) + out_of_date(files, lost_translations(lang, files))))


if __name__ == "__main__":
    main()
