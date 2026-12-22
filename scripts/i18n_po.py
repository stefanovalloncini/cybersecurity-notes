"""Reads the PO files that po4a and msgmerge write. It is not a general PO parser: it has no
plurals and no msgctxt, which po4a never writes, and it stops on a line it does not know."""
import dataclasses
import difflib
import re
from typing import List, Optional

STRING = re.compile(r'"((?:[^"\\]|\\.)*)"$')
ESCAPE = re.compile(r"\\([0-7]{1,3}|x[0-9a-fA-F]{2}|.)")
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}
CONFLICT = "#-#-#-#-#"
CONTEXT = 6                  # unchanged words kept on each side of a change


@dataclasses.dataclass
class Entry:
    msgid: str                # the English
    msgstr: str               # the translation, empty if there is none
    previous: Optional[str]   # the English the translation was made from, kept when fuzzy
    fuzzy: bool
    type: str                 # po4a's, such as "Plain text", "section{#2}" or "tabularx"
    line: int                 # of the msgid in the PO file

    @property
    def state(self):
        """"untranslated", "outdated" or "current", counted as msgfmt --statistics counts."""
        if not self.msgstr:
            return "untranslated"
        return "outdated" if self.fuzzy else "current"

    @property
    def conflict(self):
        """The names of the PO files that translate this English differently, or None. po4a shares
        translations between files; where two differ, msgcat puts both in the msgstr, each under a
        line naming its PO file."""
        if not self.msgstr.startswith(CONFLICT):
            return None
        return re.findall(re.escape(CONFLICT) + r"  (\S+\.po)\b", self.msgstr)


def _unescape(match):
    code = match.group(1)
    if code[0] in "01234567":
        return chr(int(code, 8))
    if code[0] == "x" and len(code) == 3:
        return chr(int(code[1:], 16))
    return ESCAPES.get(code, code)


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


def read(path) -> List[Entry]:
    """The entries of a PO file in its order, without the header and the obsolete (#~) ones."""
    with open(path, encoding="utf-8") as po:
        lines = po.read().split("\n")

    entries = []
    strings, comments, keyword, line = {}, [], None, 0

    def end_entry():
        nonlocal strings, comments, keyword
        # obsolete entries have only comments here; the header is the one with an empty msgid
        if strings.get("msgid"):
            flags = {flag.strip() for c in comments if c.startswith("#,") for flag in c[2:].split(",")}
            types = [c[len("#. type: "):] for c in comments if c.startswith("#. type: ")]
            entries.append(Entry(strings["msgid"], strings.get("msgstr", ""), strings.get("previous"),
                                 "fuzzy" in flags, types[0] if types else "", line))
        strings, comments, keyword = {}, [], None

    def fail(number):
        raise ValueError(f"{path}:{number}: not a line this PO reader knows: {lines[number - 1]!r}")

    for number, text in enumerate(lines, 1):
        previous = text.startswith("#| ")
        if not text.strip():
            end_entry()
            continue
        if text.startswith("#") and not previous:
            # a comment after a msgstr starts the next entry, even without a blank line
            if "msgstr" in strings:
                end_entry()
            comments.append(text)
            continue
        if previous:
            if "msgstr" in strings:
                end_entry()
            text = text[3:]
        if not text.startswith('"'):
            word, _, text = text.partition(" ")
            if word == "msgid":
                if "msgstr" in strings:
                    end_entry()
                keyword = "previous" if previous else "msgid"
                if not previous:
                    line = number
            elif word == "msgstr" and not previous:
                keyword = "msgstr"
            else:
                fail(number)
            strings[keyword] = ""
        quoted = STRING.match(text)
        if keyword is None or not quoted:
            fail(number)
        strings[keyword] += ESCAPE.sub(_unescape, quoted.group(1))
    end_entry()
    return entries
