"""Reads the PO files that po4a and msgmerge write. It is not a general PO parser: it has no
plurals and no msgctxt, which po4a never writes, and it stops on a line it does not know."""
import dataclasses
import difflib
import os
import pathlib
import re
import subprocess
import sys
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


def po_files(po_dir):
    return sorted(pathlib.Path(po_dir).rglob("*.po"))


def check_syntax(files):
    """Stops with the messages of msgfmt if it cannot read one of the PO files."""
    errors = []
    for po in files:
        try:
            msgfmt = subprocess.run(["msgfmt", "-o", os.devnull, str(po)],
                                    capture_output=True, text=True, errors="replace")
        except FileNotFoundError:
            sys.exit("msgfmt is not installed; it is part of gettext, which po4a needs.")
        if msgfmt.returncode:
            # not every message of msgfmt names the file
            message = msgfmt.stderr.strip()
            errors.append(message if str(po) in message else f"{po}:\n{message}")
    if errors:
        sys.exit("\n".join([*errors, "msgfmt cannot read these PO files; correct the lines named."]))


def written(entry, src):
    """entry, of the source src, as the text of a PO file."""
    def quoted(text):
        controls = [(char, f"\\{letter}") for letter, char in ESCAPES.items()]
        # the backslash first: the others add some
        for char, escape in [("\\", "\\\\"), ('"', '\\"'), *controls]:
            text = text.replace(char, escape)
        return f'"{text}"'

    lines = [f"#: {src}", f"#. type: {entry.type}"]
    if entry.fuzzy:
        lines.append("#, fuzzy")
    if entry.previous is not None:
        lines.append(f"#| msgid {quoted(entry.previous)}")
    lines += [f"msgid {quoted(entry.msgid)}", f"msgstr {quoted(entry.msgstr)}"]
    return "\n".join(lines) + "\n"


def read(path) -> List[Entry]:
    """The entries of a PO file in its order, without the header and the obsolete (#~) ones."""
    try:
        with open(path, encoding="utf-8") as po:
            lines = po.read().split("\n")
    except UnicodeDecodeError as error:
        sys.exit(f"{path}: not UTF-8: {error.reason} at byte {error.start}")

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
        sys.exit(f"{path}:{number}: not a line this PO reader knows: {lines[number - 1]!r}")

    for number, text in enumerate(lines, 1):
        text = text.strip()
        previous = text.startswith("#| ")
        if not text:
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
            word, text = re.match(r'([^\s"]*)\s*(.*)', text).groups()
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
