"""The rules of make check-po that need no glossary: what a translation keeps of the markup and of
the numbers, and how its problems are written."""
import collections
import os
import re

import i18n_po
import i18n_tex

WIDTH = 100                  # of a part that differs, before only its middle is shown
AROUND = 30                  # unchanged characters kept around it

CONTROL_WORD = re.compile(r"\\(?:[A-Za-z@]+|.)", re.DOTALL)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
CENTURY = re.compile(r"\b[IVX]+(?=(?:--[IVX]+)? secolo\b)")
# in a figure a comma separates coordinates, and a minus belongs to the number
FIGURE_NUMBER = re.compile(r"(?:(?<![\w.-])-)?\d+(?:\.\d+)*")
CONTROL_NAMES = {"\t": "tab", "\r": "\\r", "\a": "\\a", "\b": "\\b", "\f": "\\f", "\v": "\\v"}

# Italian runs longer than English, so a translation under three quarters of it has likely lost a
# sentence. Below LONG characters a short translation is too often just a shorter wording.
SHORT = 0.75
LONG = 200
SENTENCE = 8                 # words: fewer may well be a name or a title that stays as it is


def clipped(items, others):
    """The items, each cut down to where it differs from the other side if it is long."""
    if len(items) == 1 and len(others) == 1 and len(items[0]) > WIDTH:
        a, b = items[0], others[0]
        start = len(os.path.commonprefix([a, b]))
        end = len(os.path.commonprefix([a[start:][::-1], b[start:][::-1]]))
        head = max(start - AROUND, 0)
        tail = min(len(a) - end + AROUND, len(a))
        return ["…" * (head > 0) + a[head:tail] + "…" * (tail < len(a))]
    return [item if len(item) <= WIDTH else item[:WIDTH] + "…" for item in items]


def difference(title, expected, found, unknown=0, show=str, labels=("lost", "added")):
    """A problem if the two Counters differ, else None. unknown counts the items expected besides
    those of expected, which nobody can name because the glossary does not have them."""
    lost, added = expected - found, found - expected
    if not lost and sum(added.values()) == unknown:
        return None
    one, other = ([show(item) for item in counter.elements()] for counter in (lost, added))
    short = unknown - len(other)
    if not one and unknown and short > 0:
        # which of those found are the ones that cannot be named is anybody's guess
        lines = [f"  {short} fewer than in the English"]
    else:
        lines = [f"  {labels[0]}: {item}" for item in clipped(one, other)]
        lines += [f"  {labels[1]}: {item}" for item in clipped(other, one)]
    return "\n".join([title, *lines])


def control_characters(msgid, msgstr):
    """A problem if the translation has a control character that the English does not have: what
    a PO file makes of \\textbf written with one backslash is a tab and extbf."""
    def controls(text):
        return collections.Counter(c for c in text if c < " " and c != "\n")

    added = controls(msgstr) - controls(msgid)
    if not added:
        return None
    lines = []
    for char in added:
        name = CONTROL_NAMES.get(char, f"code {ord(char)}")
        at = msgstr.index(char)
        around = msgstr[max(at - AROUND, 0):at + AROUND]
        lines.append(f"  {name}: …{i18n_tex.collapse(around.replace(char, f'<{name}>'))}…")
    return "\n".join(["control character that the English does not have: in a PO file every"
                      " backslash is written twice (\\\\textbf, not \\textbf)", *lines])


def command_difference(english, translated, figure):
    """english and translated are the rest of an i18n_tex.Found. A figure may add \\\\: a longer
    label has to be wrapped."""
    def commands(text):
        return collections.Counter(c for c in CONTROL_WORD.findall(text)
                                   if c[1].isalpha() or c[1] in "@,\\")

    expected, found = commands(english), commands(translated)
    if figure:
        found["\\\\"] = min(found["\\\\"], expected["\\\\"])
    return difference("LaTeX commands differ", expected, found)


def _century(match):
    """XIX before "secolo" as 19: Italian writes centuries in Roman numerals."""
    values = [dict(I=1, V=5, X=10)[letter] for letter in match.group()]
    return str(sum(-a if a < b else a for a, b in zip(values, values[1:] + [0])))


def number_difference(english, translated):
    """The same numbers, in any order and with either decimal or thousands separator."""
    written = {}

    def numbers(text):
        counted = collections.Counter()
        for number in NUMBER.findall(CENTURY.sub(_century, text)):
            key = number.replace(".", ",")
            written.setdefault(key, number)
            counted[key] += 1
        return counted

    return difference("numbers differ", numbers(english), numbers(translated),
                      show=written.__getitem__)


def figure_difference(english, translated):
    """The same numbers, in the same order and written the same: they are mostly coordinates."""
    one, other = (" ".join(FIGURE_NUMBER.findall(text)) for text in (english, translated))
    if one == other:
        return None
    return f"numbers of the figure differ\n  {i18n_po.word_diff(one, other)}"


def worth_a_look(msgid, msgstr, rest):
    """Why a translated paragraph may not be a translation, or None. rest is that of the
    English."""
    english, translation = i18n_tex.collapse(msgid), i18n_tex.collapse(msgstr)
    if english == translation:
        words = re.findall(r"\b[^\W\d_]{2,}\b", CONTROL_WORD.sub(" ", rest))
        return "the same as the English" if len(words) >= SENTENCE else None
    if len(english) >= LONG and len(translation) < SHORT * len(english):
        return (f"much shorter than the English ({len(translation)} characters for"
                f" {len(english)})")
    return None
