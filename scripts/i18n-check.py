#!/usr/bin/env python3
"""Checks the translations for what reading them would not show. Run it from the repository root;
it writes nothing."""
import argparse
import collections
import os
import pathlib
import re
import sys

import i18n_markup
import i18n_po
import i18n_po4a
import i18n_report
import i18n_terms
import i18n_tex
from i18n_markup import AROUND, WIDTH, difference


def without_spaces(formula):
    """formula without the spaces that TeX ignores in it: all but the one that ends the name of a
    command before a letter."""
    def kept(match):
        word, symbol = match.groups()
        if word:
            return word + " "
        # a backslash before a space or a line break is the command "\\ "
        return re.sub(r"\s", " ", symbol) if symbol else ""

    return re.sub(r"(\\[A-Za-z]+)\s+(?=[A-Za-z])|(\\.)|\s+", kept, formula, flags=re.DOTALL)


def without_separators(formula):
    """formula with one mark for the separators inside its numbers: 15{,}000 and 0.04 may become
    15{.}000 and 0{,}04. A plain comma separates items, as in (3,5), and stays."""
    return re.sub(r"(?<=\d)(?:\{[.,]\}|\.)(?=\d)", "{sep}", formula)


def formulas(found):
    """The formulas without spaces, separators and the words of \\text, and each as written."""
    written = {}
    counted = collections.Counter()
    for formula in found.maths:
        pieces, i = [], 0
        for text in re.finditer(r"\\text(?![A-Za-z])", formula):
            argument, end = i18n_tex.group(formula, text.end())
            if argument is not None and text.start() >= i:
                pieces += [formula[i:text.end()], "{}"]
                i = end
        bare = without_separators(without_spaces("".join([*pieces, formula[i:]])))
        counted[bare] += 1
        written[bare] = i18n_tex.collapse(formula)
    return counted, written


def index_differences(english, translated, glossary, missing):
    expected, source, unknown = collections.Counter(), {}, 0
    for entry, page_format in english.index:
        item, undecided = i18n_terms.translate_index(entry, page_format, glossary)
        missing.update(undecided)
        if undecided:
            unknown += 1
        else:
            expected[item] += 1
            source[item] = entry

    def show(item):
        text = "|".join(part for part in item if part)
        return f"{text}  (for {source[item]})" if item in source else text

    yield difference("index entries differ from the glossary", expected,
                     collections.Counter(translated.index), unknown, show,
                     ("missing", "not expected"))


def acronym_differences(english, translated, glossary, missing):
    expected, unknown = collections.Counter(), 0
    for acronym, form, expansion in english.acronyms:
        undecided = []
        if form:
            form, undecided = i18n_terms.translate_entry(form, glossary)
        translation = glossary.get(("acronym", expansion))
        if not translation:
            undecided = undecided + [("acronym", expansion)]
        missing.update(undecided)
        if undecided:
            unknown += 1
        else:
            expected[acronym, form, translation] += 1

    def show(item):
        acronym, form, expansion = item
        return f"\\acro{f'[{form}]' if form else ''}{{{acronym}}}{{{expansion}}}"

    yield difference("\\acro differs from the glossary", expected,
                     collections.Counter(translated.acronyms), unknown, show,
                     ("missing", "not expected"))
    # an acronym that the glossary cannot be asked about yet must still be there
    if unknown:
        yield difference("acronyms differ", collections.Counter(a[0] for a in english.acronyms),
                         collections.Counter(a[0] for a in translated.acronyms))


def opening_difference(msgid, msgstr, glossary, missing):
    english, translation = i18n_tex.collapse(msgid), i18n_tex.collapse(msgstr)
    openings = {*i18n_terms.OPENINGS, *(name for kind, name in glossary if kind == "opening")}
    for opening in openings:
        if re.match(i18n_terms.opening_pattern(opening), english):
            wanted = glossary.get(("opening", opening))
            if not wanted:
                missing["opening", opening] += 1
            elif not re.match(re.escape(wanted) + r"(?!\w)", translation):
                return (f"should open with \"{wanted}\" ({opening})\n"
                        f"  opens with: {translation[:len(wanted) + AROUND]}…")
    return None


def brace_difference(english, translation):
    expected, found = (i18n_tex.unmatched_braces(text) for text in (english, translation))
    if [len(side) for side in expected] == [len(side) for side in found]:
        return None
    lines = ["braces do not pair up as in the English"]
    for title, wanted, places in zip(("{ never closed", "} closes nothing"), expected, found):
        if len(places) != len(wanted):
            lines.append(f"  {title}: {len(places)}, in the English {len(wanted)}")
            lines += [f"    …{i18n_tex.collapse(translation[max(i - AROUND, 0):i + AROUND])}…"
                      for i in places]
    return "\n".join(lines)


def problems_of(entry, glossary, missing):
    """What is wrong in the translation of one entry; adds to missing the terms it cannot check."""
    yield i18n_markup.control_characters(entry.msgid, entry.msgstr)
    msgid, msgstr = compared(entry)
    allowed = i18n_tex.comments(msgid)
    bare = i18n_tex.comments(msgstr) - allowed
    if bare:
        lines = []
        for comment in bare:
            line = next(line for line in msgstr.split("\n") if line.rstrip().endswith(comment))
            start = len(line.rstrip()) - len(comment)
            lines.append(f"  …{line[max(start - AROUND, 0):start + AROUND]}…")
        yield "\n".join(["% without a backslash (write \\%): TeX drops what follows it", *lines])

    source = i18n_tex.without_comments(msgid)
    target = i18n_tex.without_comments(msgstr, allowed)
    yield brace_difference(source, target)
    english, translated = i18n_tex.find(source), i18n_tex.find(target)

    def key(item):
        return f"{item[0]}{{{item[1]}}}"

    yield difference("references differ", collections.Counter(english.refs),
                     collections.Counter(translated.refs), show=key)
    (expected, written), (found, rewritten) = formulas(english), formulas(translated)
    yield difference("maths differs", expected, found,
                     show=lambda bare: written.get(bare) or rewritten[bare])
    yield difference("code differs", collections.Counter(english.code),
                     collections.Counter(translated.code))
    yield difference("\\idxcmd differs", collections.Counter(english.commands),
                     collections.Counter(translated.commands))
    figure = entry.type == "tikzpicture"
    yield i18n_markup.command_difference(english.rest, translated.rest, figure)
    if figure:
        yield i18n_markup.figure_difference(english.rest, translated.rest)
    else:
        yield i18n_markup.number_difference(english.rest, translated.rest)
    yield from index_differences(english, translated, glossary, missing)
    yield from acronym_differences(english, translated, glossary, missing)
    yield opening_difference(msgid, msgstr, glossary, missing)


def compared(entry):
    """The English and the translation as the rules read them. Where the English has comments on
    lines of their own, as figures do, those of either text do not count: they may be translated."""
    if i18n_tex.has_comment_lines(entry.msgid):
        return tuple(map(i18n_tex.without_comment_lines, (entry.msgid, entry.msgstr)))
    return entry.msgid, entry.msgstr


def doubt(entry):
    if entry.type == "tikzpicture":
        return None
    msgid, msgstr = compared(entry)
    return i18n_markup.worth_a_look(msgid, msgstr,
                                    i18n_tex.find(i18n_tex.without_comments(msgid)).rest)


def shared_problems(files):
    """The English that has two translations, in entries of {PO file: entries}."""
    translations, conflicts = {}, {}
    for po, entries in files.items():
        for e in entries:
            if e.conflict is not None:
                conflicts.setdefault(e.msgid, []).append((po, e))
            elif e.msgstr and not e.fuzzy:
                translations.setdefault(e.msgid, {}).setdefault(e.msgstr, (po, e))

    for found in translations.values():
        (first, (po, entry)), *others = found.items()
        for other, (other_po, other_entry) in others:
            yield (f"{other_po}:{other_entry.line}: the same English is translated differently at"
                   f" {po}:{entry.line}, and po4a would drop both\n"
                   f"  {i18n_po.word_diff(first, other)}")
    for msgid, found in conflicts.items():
        places = " and ".join(f"{po}:{e.line}" for po, e in found)
        english = i18n_tex.collapse(msgid)
        yield (f"{places}: translated differently in {' and '.join(found[0][1].conflict)}:"
               f" make them agree\n  {english[:WIDTH]}{'…' * (len(english) > WIDTH)}")


def chosen(names, po_dir, files, orphans):
    """The PO files named on the command line, among files. The orphans are left out: they are
    reported whether named or not."""
    found = []
    for name in names:
        po = po_dir / os.path.relpath(name, po_dir)
        if po.is_file() and po.relative_to(po_dir) in orphans:
            continue
        if po not in files:
            sys.exit(f"{name}: not a PO file of a source under {po_dir}")
        found.append(po)
    return found


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    p.add_argument("files", nargs="*", metavar="PO-FILE", help="check only these")
    a = p.parse_args()
    po_dir = pathlib.Path("i18n", a.lang, "po")
    if not po_dir.is_dir():
        print(f"Nothing to check: there is no {po_dir}.")
        return

    sources = i18n_po4a.sources()
    orphans = i18n_po4a.orphans(po_dir, sources)
    # po4a does not read the orphans, so they share nothing with the other files
    used = [po for po in i18n_po.po_files(po_dir) if po.relative_to(po_dir) not in orphans]
    named = chosen(a.files, po_dir, used, orphans) if a.files else used
    i18n_po.check_syntax(named if a.files else i18n_po.po_files(po_dir))

    files, unread = {}, []
    for po in used:
        try:
            if po not in named:
                i18n_po.check_syntax([po])
            files[po] = i18n_po.read(po)
        except SystemExit:
            if po in named:
                raise
            # it may be half written by whoever translates it
            unread.append(po)

    glossary = i18n_terms.read(a.lang)
    missing = collections.Counter()
    problems, doubts, checked = [], [], 0
    for po in named:
        for entry in files[po]:
            if entry.state != "current":
                continue
            checked += 1
            problems += [f"{po}:{entry.line}: {problem}"
                         for problem in problems_of(entry, glossary, missing) if problem]
            why = doubt(entry)
            if why:
                doubts.append(f"{po}:{entry.line}: {why}")

    for (kind, english), places in sorted(missing.items()):
        state, advice = (("not decided", "") if (kind, english) in glossary
                         else ("not in the glossary", f": run make glossary lang={a.lang}"))
        problems.append(f"{i18n_terms.path(a.lang)}: {kind} \"{english}\" is {state}"
                        f" ({places} {'place' if places == 1 else 'places'}){advice}")
    problems += shared_problems(files)
    problems += [f"{po_dir / po}: {i18n_po4a.orphan_advice(po)}" for po in orphans]

    for po in unread:
        print(f"{po}: cannot be read, so it is not compared with the other files")
    if problems:
        print("\n\n".join(problems), end="\n\n")
    if doubts:
        print("\n".join(["To look at (not problems):", *doubts]), end="\n\n")
    if problems:
        summary = (f"{i18n_report.number(len(problems), 'problem', 'problems')}"
                   f" ({checked} translated entries checked).")
    else:
        summary = f"No problems in {checked} translated entries."
    counts = i18n_report.counts(entry for po in named for entry in files[po])
    if counts["outdated"] or counts["untranslated"]:
        summary += (f"\n{counts['outdated']} out of date, {counts['untranslated']} untranslated,"
                    " not checked")
    # in one write, so that nothing comes between the lines
    if problems:
        sys.stdout.flush()
        sys.exit(summary)
    print(summary)


if __name__ == "__main__":
    main()
