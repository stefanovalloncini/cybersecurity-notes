"""Finds in a piece of LaTeX what a translation must keep, and the entries it puts in the index.
Both the glossary and the check of the translations read the macros of the notes here; how an
entry is made of their arguments is told in styles/notes-nav.sty."""
import collections
import dataclasses
import re

TOKEN = re.compile(r"\\(?:[A-Za-z@]+|.)|\$\$?", re.DOTALL)
# a backslash pair first: \" is an accent, not makeindex's escape
INDEX_TOKEN = re.compile(r'\\.|".|.', re.DOTALL)
KEYS = {"\\label": "\\label", "\\cref": "\\cref", "\\Cref": "\\cref", "\\ref": "\\ref",
        "\\cite": "\\cite"}
ARGUMENT = ("\\input", "\\subfile", "\\noteslabel")
CODE_ENVIRONMENT = re.compile(r"\\(begin|end)\{(?:minted|verbatim)\}")


@dataclasses.dataclass
class Found:
    refs: list = dataclasses.field(default_factory=list)      # (macro, key)
    maths: list = dataclasses.field(default_factory=list)     # as written, delimiters included
    code: list = dataclasses.field(default_factory=list)      # \texttt and \mintinline, rewritten
    commands: list = dataclasses.field(default_factory=list)  # \idxcmd, rewritten
    index: list = dataclasses.field(default_factory=list)     # (entry, page format)
    acronyms: list = dataclasses.field(default_factory=list)  # (acronym, index form or None, expansion)
    rest: str = ""      # the text without all the above, which is compared by other rules


def collapse(text):
    return " ".join(text.split())


def _join_lines(text):
    # the spaces inside code count, the places where a paragraph is wrapped do not
    return re.sub(r"[ \t]*\n\s*", " ", text)


def group(text, i, opening="{", closing="}"):
    """The argument that starts at i, after any spaces, and where it ends; (None, i) if none does."""
    start = i
    while start < len(text) and text[start].isspace():
        start += 1
    if not text.startswith(opening, start):
        return None, i
    depth, j = 0, start + 1
    while j < len(text):
        char = text[j]
        if char == "\\":
            j += 2
            continue
        if char == closing and depth == 0:
            return text[start + 1:j], j + 1
        depth += {"{": 1, "}": -1}.get(char, 0)
        j += 1
    return None, i


def _math_end(text, i, closing):
    """Where the formula whose content starts at i ends: (end of content, end of formula)."""
    depth = 0
    for token in re.compile(r"\\.|\$\$?|[{}]", re.DOTALL).finditer(text, i):
        t = token.group()
        if t == "{":
            depth += 1
        elif t == "}":
            depth -= 1
        # a $ inside braces belongs to the text of a \text
        elif t.startswith(closing) and (depth <= 0 or not closing.startswith("$")):
            return token.start(), token.start() + len(closing)
    return len(text), len(text)


def split_format(argument):
    """The argument of \\index as (entry, page format without its |)."""
    for token in INDEX_TOKEN.finditer(argument):
        if token.group() == "|":
            return collapse(argument[:token.start()]), collapse(argument[token.end():])
    return collapse(argument), ""


def levels(entry):
    """packet!fragmentation as ["packet", "fragmentation"]."""
    found = [""]
    for token in INDEX_TOKEN.findall(entry):
        if token == "!":
            found.append("")
        else:
            found[-1] += token
    return [level.strip() for level in found]


def find(text):
    """What is in a text without comments. The index entries are not searched for formulas or
    code: a translation may write them in an optional argument that the English does not have."""
    found = Found()
    found.rest = _scan(text, found)
    return found


def _words_of_text(formula):
    """What is left of the arguments of \\text in a formula: they are translated."""
    words = []
    for text in re.finditer(r"\\text(?![A-Za-z])", formula):
        argument, _ = group(formula, text.end())
        if argument is not None:
            words.append(find(argument).rest)
    return " ".join(words)


def _scan(text, found):
    """Adds to found what is in text, and returns the rest of it."""
    i = last = 0
    rest = []

    def drop(start, end, left=""):
        nonlocal last
        rest.extend([text[last:start], f" {left} "])
        last = end

    while True:
        token = TOKEN.search(text, i)
        if not token:
            return "".join(rest) + text[last:]
        name, i = token.group(), token.end()

        if name in ("$", "$$", "\\(", "\\["):
            closing = {"\\(": "\\)", "\\[": "\\]"}.get(name, name)
            inner_end, end = _math_end(text, i, closing)
            found.maths.append(text[token.start():end])
            _scan(text[i:inner_end], found)
            drop(token.start(), end, _words_of_text(text[i:inner_end]))
            i = end
        elif name in KEYS or name in ARGUMENT:
            i += text.startswith("*", i)
            option = ""
            while option is not None:       # \cite[see][page]{key}
                option, i = group(text, i, "[", "]")
            argument, end = group(text, i)
            if argument is None:
                continue
            drop(token.start(), end)
            i = end
            if name in ARGUMENT:
                found.refs.append((name, collapse(argument)))
            else:
                found.refs += [(KEYS[name], key.strip()) for key in argument.split(",")]
        elif name == "\\texttt":
            argument, end = group(text, i)
            if argument is not None:
                found.code.append(f"\\texttt{{{_join_lines(argument)}}}")
                _scan(argument, found)
                drop(token.start(), end)
                i = end
        elif name == "\\mintinline":
            _, j = group(text, i, "[", "]")
            language, j = group(text, j)
            if language is None or j >= len(text):
                continue
            if text[j] == "{":
                code, end = group(text, j)
            else:
                end = text.find(text[j], j + 1) + 1
                code = text[j + 1:end - 1] if end else None
            if code is None:
                continue
            found.code.append(f"\\mintinline{{{language}}}{{{_join_lines(code)}}}")
            drop(token.start(), end)
            i = end
        elif name in ("\\index", "\\idxcmd", "\\term", "\\acro"):
            option, j = group(text, i, "[", "]")
            first, end = group(text, j)
            if first is None:
                continue
            option = collapse(option or "")
            if name == "\\index":
                found.index.append(split_format(first))
                drop(token.start(), end)
                i = end
            elif name == "\\idxcmd":
                key = f"[{option}]" if option else ""
                found.commands.append(f"\\idxcmd{key}{{{collapse(first)}}}")
                drop(token.start(), end)
                i = end
            elif name == "\\term":
                found.index.append((option or collapse(first), "idxmain"))
                # without an index entry of its own, the printed text is searched like any other
                drop(token.start(), j)
                i = j
            else:
                expansion, end = group(text, end)
                if expansion is None:
                    continue
                found.acronyms.append((collapse(first), option or None, collapse(expansion)))
                drop(token.start(), end)
                i = end


def unmatched_braces(text):
    """Where the braces that have no partner are: those never closed, those that close nothing."""
    opened, closing = [], []
    for token in re.finditer(r"\\.|[{}]", text, re.DOTALL):
        if token.group() == "{":
            opened.append(token.start())
        elif token.group() == "}":
            if opened:
                opened.pop()
            else:
                closing.append(token.start())
    return opened, closing


def _comment_start(line):
    for token in re.finditer(r"\\.|%", line):
        if token.group() == "%":
            return token.start()
    return None


def comments(text):
    """What follows each % that no backslash escapes, the % included."""
    found = collections.Counter()
    for line in text.split("\n"):
        start = _comment_start(line)
        if start is not None:
            found[line[start:].rstrip()] += 1
    return found


def has_comment_lines(text):
    return any(line.lstrip().startswith("%") for line in text.split("\n"))


def without_comment_lines(text):
    """text without the lines that are only a comment."""
    return "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("%"))


def without_comments(text, allowed=None):
    """text without its comments, or only without those that are in allowed, a Counter."""
    left = None if allowed is None else collections.Counter(allowed)
    lines = []
    for line in text.split("\n"):
        start = _comment_start(line)
        if start is not None and (left is None or left[line[start:].rstrip()] > 0):
            if left is not None:
                left[line[start:].rstrip()] -= 1
            line = line[:start]
        lines.append(line)
    return "\n".join(lines)


def source_text(tex):
    """A source file without its comments and code blocks."""
    lines, in_code = [], False
    for line in tex.split("\n"):
        if not in_code:
            line = without_comments(line)
        marks = CODE_ENVIRONMENT.findall(line)
        if not in_code and not marks:
            lines.append(line)
        if marks:
            in_code = marks[-1] == "begin"
            if not in_code:
                lines.append("")            # the text after a block starts a paragraph
    return "\n".join(lines)
