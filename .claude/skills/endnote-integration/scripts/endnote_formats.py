#!/usr/bin/env python3
"""Emit one reference record in any format EndNote can import.

A record is a dict:
    {"type": "article"|"report"|"book"|"chapter"|"conf",
     "authors": ["Family, Given", ...],   # one per author
     "year": "2020", "title": "...", "journal": "...",
     "volume": "12", "issue": "2", "pages": "100-120", "doi": "10.x/y"}

Formats (EndNote import filters):
    ris          -> .ris   "Reference Manager (RIS)"        — universal, recommended
    bibtex       -> .bib   "BibTeX"                          — common
    enw          -> .enw   "EndNote Import" (Refer/tagged)   — native tagged
    endnote-xml  -> .xml   "EndNote generated XML"           — most faithful (carries ref-type)

Importable: `dump(records, fmt) -> str`. CLI lets you convert a JSON list of records.
"""
from __future__ import annotations
import sys, json

# canonical type -> (RIS, BibTeX entry, ENW %0 name, EndNote XML ref-type code + name)
_TYPES = {
    "article": ("JOUR", "article", "Journal Article", ("17", "Journal Article")),
    "report":  ("RPRT", "techreport", "Report", ("10", "Report")),
    "book":    ("BOOK", "book", "Book", ("6", "Book")),
    "chapter": ("CHAP", "incollection", "Book Section", ("5", "Book Section")),
    "conf":    ("CPAPER", "inproceedings", "Conference Paper", ("47", "Conference Paper")),
}


def _t(rec):
    return _TYPES.get((rec.get("type") or "article").lower(), _TYPES["article"])


def _pages(rec, dash="-"):
    return (rec.get("pages") or "").replace("–", "-").replace("--", "-").replace("-", dash)


def _xesc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def to_ris(rec) -> str:
    ris, *_ = _t(rec)
    out = [f"TY  - {ris}"]
    out += [f"AU  - {a}" for a in rec.get("authors", []) if a]
    if rec.get("year"):    out.append(f"PY  - {rec['year']}")
    if rec.get("title"):   out.append(f"TI  - {rec['title']}")
    if rec.get("journal"): out.append(f"JO  - {rec['journal']}")
    if rec.get("volume"):  out.append(f"VL  - {rec['volume']}")
    if rec.get("issue"):   out.append(f"IS  - {rec['issue']}")
    p = _pages(rec)
    if p:
        sp, _, ep = p.partition("-")
        out.append(f"SP  - {sp.strip()}")
        if ep:
            out.append(f"EP  - {ep.strip()}")
    if rec.get("doi"):     out.append(f"DO  - {rec['doi']}")
    out.append("ER  - ")
    return "\n".join(out)


def to_bibtex(rec) -> str:
    _, entry, *_ = _t(rec)
    first = (rec.get("authors") or ["Anon"])[0].split(",")[0].strip().replace(" ", "")
    key = f"{first}{rec.get('year','')}"
    fields = {
        "author": " and ".join(rec.get("authors", [])),
        "title": rec.get("title", ""),
        "journal": rec.get("journal", ""),
        "volume": rec.get("volume", ""),
        "number": rec.get("issue", ""),
        "pages": _pages(rec, "--"),
        "year": rec.get("year", ""),
        "doi": rec.get("doi", ""),
    }
    lines = [f"@{entry}{{{key},"]
    lines += [f"  {k} = {{{v}}}," for k, v in fields.items() if v]
    if lines[-1].endswith(","):
        lines[-1] = lines[-1][:-1]
    lines.append("}")
    return "\n".join(lines)


def to_enw(rec) -> str:
    _, _, ref0, _ = _t(rec)
    out = [f"%0 {ref0}"]
    out += [f"%A {a}" for a in rec.get("authors", []) if a]
    if rec.get("year"):    out.append(f"%D {rec['year']}")
    if rec.get("title"):   out.append(f"%T {rec['title']}")
    if rec.get("journal"): out.append(f"%J {rec['journal']}")
    if rec.get("volume"):  out.append(f"%V {rec['volume']}")
    if rec.get("issue"):   out.append(f"%N {rec['issue']}")
    if _pages(rec):        out.append(f"%P {_pages(rec)}")
    if rec.get("doi"):     out.append(f"%R {rec['doi']}")
    return "\n".join(out)


def to_endnote_xml_record(rec) -> str:
    _, _, _, (code, name) = _t(rec)
    auth = "".join(f"<author>{_xesc(a)}</author>" for a in rec.get("authors", []) if a)
    j = _xesc(rec.get("journal", ""))
    parts = [
        f'<record><ref-type name="{name}">{code}</ref-type>',
        f"<contributors><authors>{auth}</authors></contributors>",
        f'<titles><title>{_xesc(rec.get("title",""))}</title>' + (f"<secondary-title>{j}</secondary-title>" if j else "") + "</titles>",
        (f"<periodical><full-title>{j}</full-title></periodical>" if j else ""),
        (f"<volume>{_xesc(rec.get('volume',''))}</volume>" if rec.get("volume") else ""),
        (f"<number>{_xesc(rec.get('issue',''))}</number>" if rec.get("issue") else ""),
        (f"<pages>{_xesc(_pages(rec))}</pages>" if _pages(rec) else ""),
        f"<dates><year>{_xesc(rec.get('year',''))}</year></dates>",
        (f"<electronic-resource-num>{_xesc(rec.get('doi',''))}</electronic-resource-num>" if rec.get("doi") else ""),
        "</record>",
    ]
    return "".join(parts)


def dump(records, fmt: str) -> str:
    fmt = fmt.lower()
    if fmt == "ris":
        return "\n".join(to_ris(r) for r in records) + "\n"
    if fmt == "bibtex":
        return "\n\n".join(to_bibtex(r) for r in records) + "\n"
    if fmt == "enw":
        return "\n\n".join(to_enw(r) for r in records) + "\n"
    if fmt in ("endnote-xml", "xml"):
        body = "".join(to_endnote_xml_record(r) for r in records)
        return f'<?xml version="1.0" encoding="UTF-8"?>\n<xml><records>{body}</records></xml>\n'
    raise ValueError(f"unknown format {fmt!r} (ris | bibtex | enw | endnote-xml)")


EXT = {"ris": ".ris", "bibtex": ".bib", "enw": ".enw", "endnote-xml": ".xml", "xml": ".xml"}

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: python endnote_formats.py records.json {ris|bibtex|enw|endnote-xml} [out]")
        raise SystemExit(2)
    recs = json.load(open(sys.argv[1], encoding="utf-8"))
    s = dump(recs if isinstance(recs, list) else [recs], sys.argv[2])
    if len(sys.argv) >= 4:
        open(sys.argv[3], "w", encoding="utf-8").write(s)
        print("wrote", sys.argv[3])
    else:
        print(s)
