#!/usr/bin/env python3
"""Build an EndNote import file from a simple references list (RIS / BibTeX / EndNote-XML / ENW).

When a manuscript cites references not yet in the library (e.g., refs added as plain text in an
earlier round), give EndNote a file to import in one step. After import, re-export the library so
the new rec-numbers are available, then run reconstruct_citations.py.

Input: a UTF-8 text file, one reference per blank-line-separated block, `key: value` lines:
    type: article            # article | report | book | chapter | conf  (default article)
    authors: Smith, John; Doe, Jane
    title: ...
    journal: ...
    volume: 12
    issue: 2
    pages: 100-120
    year: 2020
    doi: 10.1000/xyz

Usage:
    python build_ris.py refs.txt out.ris                       # RIS (default)
    python build_ris.py refs.txt out.bib   --format bibtex
    python build_ris.py refs.txt out.xml   --format endnote-xml
    python build_ris.py refs.txt out.enw   --format enw
"""
from __future__ import annotations
import sys, argparse
from endnote_formats import dump


def block_to_rec(b: dict) -> dict:
    return {
        "type": b.get("type", "article"),
        "authors": [x.strip() for x in b.get("authors", "").split(";") if x.strip()],
        "title": b.get("title", ""), "journal": b.get("journal", ""),
        "volume": b.get("volume", ""), "issue": b.get("issue", ""),
        "pages": b.get("pages", ""), "year": b.get("year", ""), "doi": b.get("doi", ""),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="references list -> EndNote import file.")
    ap.add_argument("infile")
    ap.add_argument("outfile")
    ap.add_argument("--format", default="ris", choices=["ris", "bibtex", "enw", "endnote-xml"])
    a = ap.parse_args()
    text = open(a.infile, encoding="utf-8").read()
    recs = []
    for raw in [blk for blk in text.split("\n\n") if blk.strip()]:
        b = {}
        for line in raw.splitlines():
            if ":" in line:
                k, _, v = line.partition(":")
                b[k.strip().lower()] = v.strip()
        if b:
            recs.append(block_to_rec(b))
    with open(a.outfile, "w", encoding="utf-8") as fh:
        fh.write(dump(recs, a.format))
    print(f"wrote {a.outfile} ({len(recs)} record(s), {a.format}). Import into EndNote, then re-export the library.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
