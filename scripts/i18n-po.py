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


def save(file, lost):
    """Appends the entries to file, which is not a PO file that anything reads."""
    new = not file.is_file()
    with open(file, "a", encoding="utf-8") as out:
        if new:
            out.write(HEADER)
        for src, entries in lost.items():
            for entry in entries:
                out.write("\n" + i18n_po.written(entry, src))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    lang = p.parse_args().lang
    po_dir, work = pathlib.Path("i18n", lang, "po"), pathlib.Path("out", lang)
    i18n_po.check_syntax(i18n_po.po_files(po_dir))
    before = i18n_report.entries_in(po_dir, i18n_po4a.sources())
    sources = i18n_po4a.run(lang, str(po_dir), str(work / "pot"), str(work / "src"))
    lost = i18n_report.lost_translations(before, i18n_report.entries_in(po_dir, sources))
    if lost:
        lines, count = i18n_report.lost_report(lost)
        file = work / "lost-translations.po"
        save(file, lost)
        print("\n".join([*lines, "", f"{count} Added to {file}."]))


if __name__ == "__main__":
    main()
