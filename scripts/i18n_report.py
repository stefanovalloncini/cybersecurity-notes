"""Counts the entries of the PO files and lists the translations that are no longer used, for
make status, make po, make check-po and the builds of a translation."""
import collections
import pathlib
import re

import i18n_po

LOST_WORDS = 20              # enough of a lost translation's English to recognise it


def entries_in(po_dir, sources):
    """The entries of the PO file of each source that has one, by source."""
    found = {}
    for src in sources:
        po = pathlib.Path(po_dir, src).with_suffix(".po")
        if po.is_file():
            found[src] = i18n_po.read(po)
    return found


def counts(entries):
    """How many entries are current, outdated and untranslated."""
    return collections.Counter(e.state for e in entries)


def number(count, one, many):
    return f"{count} {one if count == 1 else many}"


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


def labelled(entry, text):
    label = kind(entry.type)
    return f"[{label}] {text}" if label else text


def listed(by_file, describe_one):
    """The lines that name each file and its entries, and how many of them there are."""
    lines = []
    for src, entries in by_file.items():
        lines += ["", src, *(f"  {describe_one(e)}" for e in entries)]
    total = sum(map(len, by_file.values()))
    return lines, total


def lost_translations(committed, updated):
    """The translated entries of committed that nothing uses in updated, the entries after po4a
    has brought them up to date; both are {source: entries}."""
    used = [e for entries in updated.values() for e in entries if e.msgstr]
    english = {e.msgid for e in used} | {e.previous for e in used}
    # an entry already fuzzy keeps its previous English when its English changes again
    fuzzy = {(e.previous, e.msgstr) for e in used if e.fuzzy}

    lost = {}
    for src, entries in committed.items():
        gone = [e for e in entries if e.msgstr and e.msgid not in english
                and not (e.fuzzy and (e.previous, e.msgstr) in fuzzy)]
        if gone:
            lost[src] = gone
    return lost


def describe_lost(entry):
    words = (entry.previous or entry.msgid).split()
    if len(words) > LOST_WORDS:
        words = words[:LOST_WORDS] + ["…"]
    return labelled(entry, " ".join(words))


def lost_report(lost):
    """The lines that list the lost translations, and the line that counts them."""
    lines, total = listed(lost, describe_lost)
    heading = ["", "Translations no longer used, because their English was rewritten or removed"
                   " (old English):"]
    closing = (f"No longer used: {number(total, 'translation', 'translations')}"
               f" in {number(len(lost), 'file', 'files')}.")
    return heading + lines, closing
