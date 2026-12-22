"""The glossary of a language, i18n/<lang>/glossary.tsv, and the terms it has to decide."""
import pathlib
import re
import sys

import i18n_tex

HEADER = "kind\tenglish\ttranslation"
KINDS = ("opening", "index", "acronym")
OPENINGS = ["Beyond the slides", "Deep dive"]
SEE = ("see{", "seealso{")
# what a paragraph, a title, a list item or a table cell of a source comes after
START = (r"(?:\A|\n[ \t]*\n|\\item(?:\s*\[[^]]*\])?|&|\\\\(?:\[[^]]*\])?"
         r"|\\(?:begin|end)\{[^{}]*\}(?:\s*\[[^]]*\]|\s*\{[^{}]*\})*(?:\s*\[)?"
         r"|\\(?:part|chapter|(?:sub)*section|paragraph|caption)\*?(?:\[[^]]*\])?\{"
         r"(?:(?:[^{}]|\{[^{}]*\})*\})?"
         r"|\\chapterepigraph\{(?:(?:[^{}]|\{[^{}]*\})*\}\s*\{)?"
         r"|\\label\{[^{}]*\})\s*")


def opening_pattern(opening):
    """Matches opening where a text starts with it: not in "Beyond the slides' detail"."""
    return r"\s+".join(map(re.escape, opening.split())) + r"(?![\w'’])"


def opens_in(opening, text):
    """Whether a paragraph or a title of a source without comments opens with opening."""
    return re.search(START + opening_pattern(opening), text) is not None


def path(lang):
    return pathlib.Path("i18n", lang, "glossary.tsv")


def rows(file):
    """The lines of a glossary as ((kind, english), translation, the line as written)."""
    lines = file.read_text(encoding="utf-8-sig").split("\n")
    if lines[0].rstrip() != HEADER:
        sys.exit(f"{file}:1: the first line must be {HEADER!r}")
    found, seen = [], {}
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        cells = [cell.strip() for cell in line.split("\t")]
        if len(cells) not in (2, 3) or cells[0] not in KINDS:
            sys.exit(f"{file}:{number}: not a line of a glossary (kind, english and translation"
                     f" between tabs; kind one of {', '.join(KINDS)}): {line!r}")
        term = (cells[0], i18n_tex.collapse(cells[1]))
        if term in seen:
            sys.exit(f"{file}:{number}: {term[1]!r} is already at line {seen[term]}")
        seen[term] = number
        found.append((term, i18n_tex.collapse("".join(cells[2:])), line))
    return found


def read(lang):
    """{(kind, english): translation}; empty without a glossary."""
    file = path(lang)
    return {term: translation for term, translation, _ in rows(file)} if file.is_file() else {}


def see_target(page_format):
    """The entry that a see{...} page format points to, or None."""
    for see in SEE:
        if page_format.startswith(see) and page_format.endswith("}"):
            return page_format[len(see):-1]
    return None


def translate_entry(entry, glossary):
    """The index entry in the other language and no terms, or None and the terms not decided."""
    whole = glossary.get(("index", entry))
    if whole:
        return whole, []
    translated, missing = [], []
    for level in i18n_tex.levels(entry):
        translation = glossary.get(("index", level))
        translated.append(translation)
        if not translation:
            missing.append(("index", level))
    return (None, missing) if missing else ("!".join(translated), [])


def translate_index(entry, page_format, glossary):
    """translate_entry for an entry and its page format, which may name another entry."""
    translated, missing = translate_entry(entry, glossary)
    target = see_target(page_format)
    if target is not None:
        other, more = translate_entry(target, glossary)
        missing = missing + more
        page_format = f"{page_format.split('{')[0]}{{{other}}}"
    return (None, missing) if missing else ((translated, page_format), [])


def terms(found):
    """The terms of an i18n_tex.Found: those a glossary needs a line for, and all those it may
    have one for, which include the whole sub-entries."""
    entries = [entry for entry, _ in found.index]
    entries += [see_target(f) for _, f in found.index if see_target(f) is not None]
    entries += [form for _, form, _ in found.acronyms if form]
    needed = {("index", level) for entry in entries for level in i18n_tex.levels(entry)}
    needed |= {("acronym", expansion) for _, _, expansion in found.acronyms}
    return needed, needed | {("index", entry) for entry in entries}
