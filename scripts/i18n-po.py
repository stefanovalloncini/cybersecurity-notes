#!/usr/bin/env python3
"""Creates or updates the PO files of a language, and saves the translations that this drops. Run
it from the repository root."""
import argparse
import pathlib

import i18n_po
import i18n_po4a
import i18n_report

HEADER = '''msgid ""
msgstr "Content-Type: text/plain; charset=UTF-8\\n"
'''


def saved(file):
    """The (English, translation) pairs that file already has."""
    try:
        return {(e.msgid, e.msgstr) for e in i18n_po.read(file)}
    except SystemExit:          # edited by hand: better twice than not at all
        return set()


def save(file, lost):
    """Appends the entries that file does not have. It reads like a PO file but is none: the same
    English can be in it with two translations."""
    new = not file.is_file()
    known = set() if new else saved(file)
    with open(file, "a", encoding="utf-8") as out:
        if new:
            out.write(HEADER)
        for src, entries in lost.items():
            for entry in entries:
                if (entry.msgid, entry.msgstr) not in known:
                    known.add((entry.msgid, entry.msgstr))
                    out.write("\n" + i18n_po.written(entry, src))


def readable(po_dir, sources):
    """entries_in, without the files that an interrupted po4a has left half written."""
    found = {}
    for src in sources:
        try:
            found.update(i18n_report.entries_in(po_dir, [src]))
        except SystemExit:
            pass
    return found


def report_lost(lang, before, after):
    lost = i18n_report.lost_translations(before, after)
    if lost:
        lines, count = i18n_report.lost_report(lost)
        file = pathlib.Path("out", lang, "lost-translations.txt")
        save(file, lost)
        print("\n".join([*lines, "", f"{count} Saved in {file}."]), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    lang = p.parse_args().lang
    po_dir, work = pathlib.Path("i18n", lang, "po"), pathlib.Path("out", lang)
    i18n_po.check_syntax(i18n_po.po_files(po_dir))
    sources = i18n_po4a.sources()
    before = i18n_report.entries_in(po_dir, sources)
    try:
        i18n_po4a.run(lang, str(po_dir), str(work / "pot"), str(work / "src"))
    finally:
        # po4a rewrites the PO files well before it ends: they may have changed even if it fails
        report_lost(lang, before, readable(po_dir, sources))


if __name__ == "__main__":
    main()
