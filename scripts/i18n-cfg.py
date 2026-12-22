#!/usr/bin/env python3
"""Prints the po4a configuration of the whole book. Run po4a from the repository root."""
import argparse
import os
import subprocess
import sys

SOURCES = ["main.tex", "chapters/*.tex", "chapters/*/*.tex", "frontmatter/*.tex"]
OPTIONS = ("--master-charset UTF-8 --localized-charset UTF-8 --keep 0 --width 0 --porefs file"
           " --wrap-po newlines -o definitions=i18n/notes.defs")


def sources():
    # also the files not yet added, so that a new topic file needs no change here
    git = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
         *(f":(glob){pattern}" for pattern in SOURCES)],
        capture_output=True, text=True)
    if git.returncode:
        sys.exit(f"git cannot list the sources:\n{git.stderr}")
    listed = git.stdout
    # a file deleted but not yet staged is still listed
    return sorted(name for name in set(listed.split("\0")) if os.path.isfile(name))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    p.add_argument("--po-dir", required=True)
    p.add_argument("--pot-dir", required=True)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()

    print(f"[po4a_langs] {a.lang}")
    print(f"[po4a_paths] {a.pot_dir}/$master.pot $lang:{a.po_dir}/$master.po")
    print(f'[options] opt:"{OPTIONS}"')
    for src in sources():
        print(f"[type: notes] {src} $lang:{a.out_dir}/{src} pot={src.removesuffix('.tex')}")


if __name__ == "__main__":
    main()
