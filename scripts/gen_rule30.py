#!/usr/bin/env python3
"""Writes the Rule 30 pattern of the cover and the part pages (styles/notes-motif.sty).

In Rule 30 each cell of a new row is `left XOR (centre OR right)' of the three cells above it.
Started from a single live cell, it grows a triangle whose centre column looks random. The notes
show one run of it, cut into strips of COLS x ROWS cells: the cover has the first strip, from the
row at which the triangle fills the whole width, and each part page the next one.

Strip n goes to <outdir>/seg<n>.tex (0 for the cover, then one per part), as two macros that
notes-motif.sty defines while it reads the file:
    \\Rr{row}{col}{len}   a horizontal run of live cells (the centre column excluded)
    \\Rk{row}{col}        a live cell of the centre column

The files are committed and the build only reads them; `make motif' writes them again. If the
constants below change, the cell size and the strip width in notes-motif.sty must follow.
"""
import argparse
import pathlib

COLS = 27       # odd, so that the seed column is in the middle; 27 cells of 1.75 mm
ROWS = 170      # rows per strip: 170 cells of 1.75 mm are the height of an A4 page
STRIPS = 5      # the cover and four parts
START = 14      # first row of the first strip: from here on the triangle is wider than the strip

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("outdir", nargs="?",
               default=pathlib.Path(__file__).resolve().parent.parent / "styles" / "rule30",
               help="where to write seg0.tex ... (default: styles/rule30)")
out = pathlib.Path(p.parse_args().outdir)
out.mkdir(parents=True, exist_ok=True)

total = START + ROWS * STRIPS
centre = total + 2                  # bit position of the seed: the triangle never reaches bit 0
row = 1 << centre
half = COLS // 2

lines = []
for r in range(total):
    if r >= START:
        k = (r - START) % ROWS
        n = (r - START) // ROWS
        if k == 0:
            lines = [f"% Rule 30, strip {n} (rows {r} to {r + ROWS - 1}),"
                     " written by scripts/gen_rule30.py: do not edit."]
        bits = [(row >> (centre + half - c)) & 1 for c in range(COLS)]
        if bits[half]:
            lines.append(f"\\Rk{{{k}}}{{{half}}}")
        bits[half] = 0
        c = 0
        while c < COLS:
            if bits[c]:
                length = 1
                while c + length < COLS and bits[c + length]:
                    length += 1
                lines.append(f"\\Rr{{{k}}}{{{c}}}{{{length}}}")
                c += length
            else:
                c += 1
        if k == ROWS - 1:
            (out / f"seg{n}.tex").write_text("%\n".join(lines) + "%\n")
    # the most significant bit is on the left
    row = (row >> 1) ^ (row | (row << 1))

print(f"{STRIPS} strips of {COLS}x{ROWS} cells written to {out}")
