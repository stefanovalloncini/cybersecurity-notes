#!/usr/bin/env python3
"""Says what is out of date in a translation. Run it from the repository root; it writes only under
out/<lang>/status/."""
import argparse
import collections
import pathlib
import re
import shutil

import i18n_po
import i18n_po4a
from i18n_report import (counts, entries_in, labelled, listed, lost_report, lost_translations,
                         number)

STATES = ["current", "outdated", "untranslated"]
HEADINGS = ["current", "out of date", "untranslated"]
FRONT = "main.tex, config/, frontmatter/"


def committed_dir(lang):
    return pathlib.Path("i18n", lang, "po")


def entries_of(lang):
    """The PO entries of each source file, brought up to date on a copy of i18n/<lang>/po."""
    work = pathlib.Path("out", lang, "status")
    shutil.rmtree(work, ignore_errors=True)
    committed = committed_dir(lang)
    i18n_po.check_syntax(i18n_po.po_files(committed))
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


def describe(entry):
    english = " ".join(entry.msgid.split())
    names = entry.conflict
    if names is not None:
        text = f"(translated differently in {' and '.join(names)}: make them agree) {english}"
    elif entry.previous is None:
        text = f"(the previous English was not kept) {english}"
    elif entry.previous == entry.msgid:
        # edited and then put back, after make po had marked it
        text = f"(the English is as translated, but still marked fuzzy) {english}"
    else:
        text = i18n_po.word_diff(entry.previous, entry.msgid)
    return labelled(entry, text)


def table(files):
    """The counts of each file, then of each module and of the book."""
    by_file = {src: counts(entries) for src, entries in files.items()}
    modules = {}
    for src, count in by_file.items():
        modules.setdefault(module(src), collections.Counter()).update(count)

    width = max(map(len, [*by_file, *modules]))

    def row(name, cells):
        return f"{name:<{width}}" + "".join(f"  {cell:>{len(h)}}" for h, cell in zip(HEADINGS, cells))

    def counted(name, count):
        return row(name, [count[state] for state in STATES])

    return [row("File", HEADINGS), *(counted(*item) for item in by_file.items()),
            "", row("Module", HEADINGS), *(counted(*item) for item in modules.items()),
            counted("book", sum(modules.values(), collections.Counter()))]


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
        lines, count = lost_report(lost)
        report += lines
        closing.append(count)
    return report + ["", " ".join(closing) or "Nothing is out of date."]


def built(lang):
    """One line for the book, from the PO files that a build has updated in out/<lang>/po."""
    files = entries_in(pathlib.Path("out", lang, "po"), i18n_po4a.sources())
    count = counts(e for entries in files.values() for e in entries)
    return (f"Translation ({lang}): {count['current']} current, {count['outdated']} out of date,"
            f" {count['untranslated']} untranslated.")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    p.add_argument("--built", action="store_true", help="only count what the last build used")
    a = p.parse_args()
    if a.built:
        print(built(a.lang))
        return
    files = entries_of(a.lang)
    lost = lost_translations(entries_in(committed_dir(a.lang), files), files)
    # last, so that it is what stays on screen, below the sixty lines of counts
    print("\n".join(table(files) + out_of_date(files, lost)))


if __name__ == "__main__":
    main()
