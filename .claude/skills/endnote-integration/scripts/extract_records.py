#!/usr/bin/env python3
"""Harvest full EndNote <Cite> records from a .docx that still has live fields.

Reads both plain `instrText` fields and base64 `EN.CITE.DATA` (`<w:fldData>`) blobs, and builds a
map (first-author, year) -> {rec-number: full <Cite> XML}. Used as the record source for
reconstruction, and for inspecting a library/version.

Usage:
    python extract_records.py source_with_fields.docx            # print summary
    python extract_records.py source_with_fields.docx --json out.json   # dump the map

Importable: `build_record_map(path) -> dict`.
"""
from __future__ import annotations
import sys, re, json, base64, zipfile


def _unescape(s: str) -> str:
    return (s.replace("&lt;", "<").replace("&gt;", ">")
             .replace("&quot;", '"').replace("&amp;", "&"))


def _corpus(path: str) -> str:
    """All EndNote XML in the doc: plain instrText (unescaped) + decoded base64 fldData."""
    with zipfile.ZipFile(path) as z:
        raw = z.read("word/document.xml").decode("utf-8")
    corpus = _unescape(raw)
    for blob in re.findall(r'<w:fldData xml:space="preserve">([A-Za-z0-9+/=\s]+)</w:fldData>', raw):
        try:
            corpus += _unescape(base64.b64decode(re.sub(r"\s", "", blob)).decode("utf-8", "ignore"))
        except Exception:  # noqa: BLE001
            pass
    return corpus


def _strip_display(cite: str) -> str:
    return re.sub(r"<DisplayText>.*?</DisplayText>", "", cite, flags=re.S)


def build_record_map(path: str) -> dict:
    """(first_author_lower, year) -> {rec_number: {'xml': <Cite>, 'authors': n}}"""
    corpus = _corpus(path)
    out: dict = {}
    for m in re.finditer(r"<Cite>((?:(?!</?Cite>).)*?)</Cite>", corpus, re.S):
        cite = "<Cite>" + m.group(1) + "</Cite>"
        a = re.search(r"<Author>(.*?)</Author>", cite)
        y = re.search(r"<Year>(\d{4})</Year>", cite)
        r = re.search(r"<RecNum>(\d+)</RecNum>", cite)
        if not (a and y and r):
            continue
        key = (a.group(1).strip().lower(), y.group(1))
        n_auth = len(re.findall(r"<author>", cite)) or 1
        out.setdefault(key, {})[r.group(1)] = {"xml": _strip_display(cite), "authors": n_auth}
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    m = build_record_map(path)
    n_records = sum(len(v) for v in m.values())
    print(f"{path!r}: {len(m)} (author,year) keys, {n_records} records.")
    ambiguous = {k: list(v) for k, v in m.items() if len(v) > 1}
    if ambiguous:
        print(f"\nAmbiguous (same author+year, multiple records) — disambiguate by author count:")
        for (auth, yr), rns in sorted(ambiguous.items()):
            print(f"  ({auth}, {yr}) -> RNs {rns}")
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({f"{k[0]}|{k[1]}": v for k, v in m.items()}, fh, ensure_ascii=False, indent=2)
        print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
