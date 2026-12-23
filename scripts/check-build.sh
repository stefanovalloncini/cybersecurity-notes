#!/bin/sh
set -u

# TeX breaks the long lines of a log at any byte, even inside an accented letter, and in a UTF-8
# locale awk stops at the first broken one: read the logs as bytes.
LC_ALL=C
export LC_ALL

# --translation: for a translated edition. Bad boxes are listed but are not problems (the
# translations run longer than English and are hyphenated by other rules), and the index is
# sorted by upmendex.
translation=
index_program=makeindex
if [ "${1:-}" = --translation ]; then
    translation=yes
    index_program=upmendex
    shift
fi

base=${1:-out/main}
log=$base.log
blg=$base.blg

if [ ! -f "$log" ]; then
    echo "No log at $log; build first with 'make all'."
    exit 1
fi

problems=0

# A heading with the number of lines in $2, then those lines; leaves the number in count.
listing() {
    count=$(printf '%s\n' "$2" | wc -l | tr -d ' ')
    printf '%s (%s):\n' "$1" "$count"
    printf '%s\n' "$2" | sed 's/^/  /'
}

report() {
    [ -z "$2" ] && return 0
    listing "$1" "$2"
    problems=$((problems + count))
}

# The last .tex file of the project opened before each box. The log gives the generated files of a
# translation by their absolute path, or relative to the root, without ./
# The absolute path goes through the symbolic link if the build was started from one.
bad_boxes_with_file() {
    awk -v real="$(pwd -P)/" -v linked="$(pwd -L)/" '
        function relative(text, root,    at) {
            while ((at = index(text, "(" root)))
                text = substr(text, 1, at) substr(text, at + 1 + length(root))
            return text
        }
        {
            rest = relative(relative($0, real), linked)
            while (match(rest, /\((\.\.?\/|out\/)[^() ]+\.tex/)) {
                file = substr(rest, RSTART + 1, RLENGTH - 1)
                rest = substr(rest, RSTART + RLENGTH)
            }
        }
        /^(Over|Under)full \\[hv]box/ { print file ": " $0 }
    ' "$log"
}

# Warnings and rejected entries in the index logs. makeindex writes a heading line and a detail
# line for each; upmendex writes one message, at times behind other text on the same line.
index_problems() {
    awk '
        /^(!!|##|\*\*) / { head = $0; next }
        head != "" { sub(/^ +-- /, ""); print FILENAME ": " head " " $0; head = "" }
        match($0, /(Warning|Error): /) { print FILENAME ": " substr($0, RSTART) }
    ' "$@"
}

report "Errors" "$(grep -E '^(! |[^ :]+:[0-9]+: )' "$log")"
report "Warnings" "$(grep -E 'Warning: |pdfTeX warning|^Missing character' "$log" | sort -u)"
if [ -n "$translation" ]; then
    boxes=$(bad_boxes_with_file)
    if [ -n "$boxes" ]; then
        listing "Bad boxes, listed only" "$boxes"
    fi
else
    report "Bad boxes" "$(bad_boxes_with_file)"
fi
if [ -f "$blg" ]; then
    report "Biber warnings and errors" "$(grep -E '(WARN|ERROR) - ' "$blg")"
fi
set -- "$(dirname "$base")"/*.ilg
if [ -f "$1" ]; then
    case $index_program in
        makeindex) heading=Makeindex ;;
        *) heading=Upmendex ;;
    esac
    report "$heading warnings and rejected entries" "$(index_problems "$@")"
fi

if [ "$problems" -gt 0 ]; then
    echo "Build check failed: $problems problem(s)."
    exit 1
fi
if [ -n "$translation" ]; then
    echo "Build check passed: no errors, warnings, biber or $index_program warnings (bad boxes do not count)."
else
    echo "Build check passed: no errors, warnings, bad boxes, biber or $index_program warnings."
fi
