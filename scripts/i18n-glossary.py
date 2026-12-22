#!/usr/bin/env python3
"""Adds to the glossary of a language the English terms of the sources that it does not have. Run
it from the repository root."""
import argparse
import pathlib

import i18n_po4a
import i18n_terms
import i18n_tex


def english_terms(openings):
    """The terms of the sources that need a line, and all those that may have one. openings are
    those of the glossary, which may be more than the two it starts with."""
    needed = {("opening", opening) for opening in i18n_terms.OPENINGS}
    present = set(needed)
    for src in i18n_po4a.sources():
        text = i18n_tex.source_text(pathlib.Path(src).read_text(encoding="utf-8"))
        present |= {("opening", name) for name in openings if i18n_terms.opens_in(name, text)}
        more_needed, more_present = i18n_terms.terms(i18n_tex.find(text))
        needed |= more_needed
        present |= more_present
    return needed, present


def order(term):
    kind, english = term
    return i18n_terms.KINDS.index(kind), english.casefold(), english


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    file = i18n_terms.path(p.parse_args().lang)
    rows = i18n_terms.rows(file) if file.is_file() else []
    needed, present = english_terms([english for (kind, english), _, _ in rows if kind == "opening"])
    new = needed - {term for term, _, _ in rows}

    stale = [line for term, _, line in rows if term not in present]
    if stale:
        print(f"No longer in the sources (delete them from {file} if they are not coming back):")
        print("\n".join(f"  {line.rstrip()}" for line in stale))
    if new:
        lines = [(term, line) for term, _, line in rows]
        lines += [(term, "\t".join([*term, ""])) for term in new]
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join([i18n_terms.HEADER, *(line for _, line in sorted(
            lines, key=lambda item: order(item[0])))]) + "\n", encoding="utf-8")
    undecided = len(new) + sum(1 for _, translation, _ in rows if not translation)
    print(f"Added {len(new)} {'line' if len(new) == 1 else 'lines'} to {file};"
          f" {undecided} not decided.")


if __name__ == "__main__":
    main()
