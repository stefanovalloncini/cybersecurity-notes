#!/usr/bin/env python3
"""Runs po4a on all the sources of the book. Run it from the repository root."""
import argparse
import os
import pathlib
import subprocess
import sys

import i18n_po

SOURCES = ["main.tex", "chapters/*.tex", "chapters/*/*.tex", "config/*.tex", "frontmatter/*.tex"]
OPTIONS = ("--master-charset UTF-8 --localized-charset UTF-8 --keep 0 --width 0 --porefs file"
           " --wrap-po no -o definitions=i18n/notes.defs")
# the header of the PO files; without these msginit makes one up, from the name of the folder
HEADER = ["--package-name", "Cybersecurity Notes", "--package-version", "1.0",
          "--copyright-holder", "Stefano Valloncini"]


def sources():
    # also the files not yet added, so that a new topic file needs no change here
    git = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
         *(f":(glob){pattern}" for pattern in SOURCES)],
        capture_output=True, text=True)
    if git.returncode:
        sys.exit(f"git cannot list the sources:\n{git.stderr}")
    # a file deleted but not yet staged is still listed
    return sorted(name for name in set(git.stdout.split("\0")) if os.path.isfile(name))


def orphans(po_dir, files):
    """The PO files under po_dir that belong to none of the sources, relative to it."""
    used = {pathlib.Path(src).with_suffix(".po") for src in files}
    return sorted({po.relative_to(po_dir) for po in pathlib.Path(po_dir).rglob("*.po")} - used)


def orphan_advice(po):
    return (f"no source {po.with_suffix('.tex')}: its translations are not used. If the source was"
            " renamed or moved, give the PO file the same new name with git mv, and they all come"
            " back (git mv -f if make po has already made one under that name and nothing has been"
            " translated in it since). If the source was deleted and its text is not in another"
            " file, delete the PO file.")


def config(files, lang, po_dir, pot_dir, out_dir):
    lines = [f"[po4a_langs] {lang}",
             f"[po4a_paths] {pot_dir}/$master.pot $lang:{po_dir}/$master.po",
             f'[options] opt:"{OPTIONS}"']
    lines += [f"[type: notes] {src} $lang:{out_dir}/{src} pot={src.removesuffix('.tex')}"
              for src in files]
    return "\n".join(lines) + "\n"


def run(lang, po_dir, pot_dir, out_dir):
    """Creates or updates the PO files and writes the translated sources; returns their names.
    The configuration is written next to pot_dir. Stops with po4a's message when po4a fails,
    and passes its warnings on when it succeeds."""
    files = sources()
    for po in orphans(po_dir, files):
        # po_dir may be a copy: the file to act on is the committed one
        print(f"Warning: i18n/{lang}/po/{po}: {orphan_advice(po)}", file=sys.stderr)
    # po4a creates the files, but not all the folders it writes to
    for src in files:
        for folder in (po_dir, pot_dir, out_dir):
            pathlib.Path(folder, src).parent.mkdir(parents=True, exist_ok=True)
    cfg = pathlib.Path(pot_dir).parent / "po4a.cfg"
    cfg.write_text(config(files, lang, po_dir, pot_dir, out_dir))
    pos = [pathlib.Path(po_dir, src).with_suffix(".po") for src in files]
    new = [po for po in pos if not po.is_file()]

    env = dict(os.environ, PERL5OPT=f"{os.environ.get('PERL5OPT', '')} -Ii18n/lib".strip())
    po4a = subprocess.run(["po4a", *HEADER, "--msgmerge-opt", "--no-wrap", str(cfg)],
                          env=env, capture_output=True, text=True)
    if po4a.returncode:
        sys.exit(f"po4a failed with status {po4a.returncode}:\n{(po4a.stdout + po4a.stderr)[-2000:]}\n"
                 "For a new environment or macro, declare it in i18n/notes.defs (see"
                 " CONTRIBUTING.md).")
    # its progress goes to standard output
    sys.stderr.write(po4a.stderr)
    # po4a creates a PO file with msginit, which wraps the lines and has no option not to
    for po in new:
        if po.is_file():
            subprocess.run(["msgcat", "--no-wrap", "-o", str(po), str(po)], check=True)
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lang", required=True)
    p.add_argument("--po-dir", required=True)
    p.add_argument("--pot-dir", required=True)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    i18n_po.check_syntax(i18n_po.po_files(pathlib.Path("i18n", a.lang, "po")))
    run(a.lang, a.po_dir, a.pot_dir, a.out_dir)


if __name__ == "__main__":
    main()
