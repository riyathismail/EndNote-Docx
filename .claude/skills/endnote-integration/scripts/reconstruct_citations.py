#!/usr/bin/env python3
"""Rebuild plain-text citations in a .docx into live EndNote fields.

Pipeline (see references/reconstruction-workflow.md):
  - harvest full <Cite> records from one or more sources (docx with live fields, incl. base64),
  - optionally generate records for NEW refs from a BibTeX/RIS library export,
  - find plain-text cites FIELD-AWARE (never touch surviving fields),
  - map each component to one record (auto) or flag (ambiguous / missing / author-order),
  - build each field WITH the run-split wrapper and the FULL embedded record,
  - strict-validate; only write output if it passes.

Usage:
    python reconstruct_citations.py --doc flattened.docx \
        --records original_with_fields.docx [--records backup2.docx ...] \
        [--library EndNoteExport.txt] \
        [--db-id pt2x...] [--color C00000] \
        --output relinked.docx

The FINAL "Update Citations & Bibliography" must be run by the user in Word + EndNote.
"""
from __future__ import annotations
import argparse, re, sys, zipfile, base64, shutil, os
from extract_records import build_record_map, _unescape  # noqa: E402

ESC = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def detect_db_id(paths) -> str | None:
    for p in paths:
        with zipfile.ZipFile(p) as z:
            x = z.read("word/document.xml").decode("utf-8", "ignore")
        ids = re.findall(r'db-id="([^"]+)"', x)
        if ids:
            return max(set(ids), key=ids.count)
    return None


def parse_bibtex(path: str) -> dict:
    """RN-keyed BibTeX export -> {(first_author_lower, year): {rn: fields}}"""
    txt = open(path, encoding="utf-8-sig").read()
    out: dict = {}
    for m in re.finditer(r"@(\w+)\{RN(\d+),(.*?)\n\}", txt, re.S):
        kind, rn, body = m.group(1), m.group(2), m.group(3)
        f = lambda n: (re.search(r"\b" + n + r"\s*=\s*\{(.*?)\}", body, re.S) or [None, ""])[1].strip() \
            if re.search(r"\b" + n + r"\s*=\s*\{(.*?)\}", body, re.S) else ""
        authors = [a.strip() for a in f("author").split(" and ") if a.strip()]
        if not authors:
            continue
        year = f("year")
        key = (authors[0].split(",")[0].strip().lower(), year)
        out.setdefault(key, {})[rn] = {
            "authors": authors, "title": f("title"), "journal": f("journal"),
            "volume": f("volume"), "number": f("number"), "pages": f("pages"),
            "year": year, "type": f("type") or kind,
        }
    return out


def gen_record(rn: str, info: dict, db_id: str) -> str:
    reftype = "10" if "report" in info["type"].lower() else "17"
    auth = "".join("<author>" + a + "</author>" for a in info["authors"])
    j = info["journal"]
    pages = info["pages"].replace("–", "-")
    parts = [f'<Cite><Author>{info["authors"][0].split(",")[0]}</Author><Year>{info["year"]}</Year><RecNum>{rn}</RecNum>',
             f'<record><rec-number>{rn}</rec-number><foreign-keys><key app="EN" db-id="{db_id}">{rn}</key></foreign-keys>',
             f'<ref-type name="Journal Article">{reftype}</ref-type><contributors><authors>{auth}</authors></contributors>',
             f'<titles><title>{info["title"]}</title>' + (f'<secondary-title>{j}</secondary-title>' if j else '') + '</titles>',
             (f'<periodical><full-title>{j}</full-title></periodical>' if j else ''),
             (f'<volume>{info["volume"]}</volume>' if info["volume"] else ''),
             (f'<number>{info["number"]}</number>' if info["number"] else ''),
             (f'<pages>{pages}</pages>' if pages else ''),
             f'<dates><year>{info["year"]}</year></dates><urls></urls></record></Cite>']
    return "".join(parts)


def first_author(comp: str) -> str:
    a = re.sub(r",?\s*\d{4}[a-z]?\s*$", "", comp).strip()
    a = re.sub(r"\s+et al\.?$", "", a).strip()
    return re.split(r"\s+and\s+", a)[0].strip().split(",")[0].strip()


def cite_author_count(comp: str) -> int:
    if "et al" in comp.lower():
        return 99
    ap = re.sub(r",?\s*\d{4}[a-z]?\s*$", "", comp)
    return 1 + ap.count(" and ") + ap.count(",")


def main() -> int:
    ap = argparse.ArgumentParser(description="Rebuild plain-text cites into EndNote fields.")
    ap.add_argument("--doc", required=True, help="flattened manuscript (plain-text cites)")
    ap.add_argument("--records", action="append", default=[], help="docx with live fields (repeatable)")
    ap.add_argument("--library", help="BibTeX export (RN-keyed) for NEW refs")
    ap.add_argument("--db-id", help="EndNote library db-id (auto-detected if omitted)")
    ap.add_argument("--color", default="C00000", help="result-run colour (change-mark); '' = none")
    ap.add_argument("--noncite", default="wgi", help="comma list of tokens that look like cites but aren't")
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    sources = a.records or [a.doc]
    db_id = a.db_id or detect_db_id(sources + [a.doc]) or ""
    recmap: dict = {}
    for src in sources:
        for k, v in build_record_map(src).items():
            recmap.setdefault(k, {}).update(v)
    if a.library:
        for k, rns in parse_bibtex(a.library).items():
            for rn, info in rns.items():
                recmap.setdefault(k, {}).setdefault(rn, {"xml": gen_record(rn, info, db_id),
                                                         "authors": len(info["authors"])})
    print(f"db-id: {db_id or '(none)'} | record keys: {len(recmap)}")

    rpr = (f'<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
           f'w:cs="Times New Roman"/>' + (f'<w:color w:val="{a.color}"/>' if a.color else '') +
           f'<w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>')

    def lookup(comp):
        y = re.search(r"(\d{4})", comp)
        if not y:
            return ("BAD", None)
        key = (first_author(comp).lower(), y.group(1))
        if key not in recmap:
            return ("MISS", key)
        rns = recmap[key]
        if len(rns) == 1:
            return ("OK", next(iter(rns.values()))["xml"])
        cnt = cite_author_count(comp)
        match = [v["xml"] for v in rns.values() if v["authors"] == cnt]
        return ("OK", match[0]) if len(match) == 1 else ("AMBIG", (key, list(rns)))

    def build_field(cites, disp):
        instr = " ADDIN EN.CITE " + ESC("<EndNote>" + "".join(cites) + "</EndNote>")
        return ('<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                f'<w:r><w:instrText xml:space="preserve">{instr}</w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                f'<w:r>{rpr}<w:t xml:space="preserve">{ESC(disp)}</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r>')

    with zipfile.ZipFile(a.doc) as z:
        names = z.namelist(); infos = {n: z.getinfo(n) for n in names}; data = {n: z.read(n) for n in names}
    xml = data["word/document.xml"].decode("utf-8")
    parts = re.split(r'(<w:fldChar w:fldCharType="begin".*?<w:fldChar w:fldCharType="end"/>)', xml, flags=re.S)

    noncite = {t.strip().lower() for t in a.noncite.split(",") if t.strip()}
    auto = [0]; flagged = []
    citepat = re.compile(r"\(([A-Z][^()]*?\b(?:19|20)\d\d[a-z]?[^()]*?)\)")

    def repl(mo):
        plain = _unescape(mo.group(0)); inner = _unescape(mo.group(1))
        cites = []
        for c in [s.strip() for s in inner.split(";")]:
            if first_author(c).lower() in noncite:
                flagged.append((plain, c, "NONCITE")); return mo.group(0)
            st, val = lookup(c)
            if st == "OK":
                cites.append(val)
            else:
                flagged.append((plain, c, st)); return mo.group(0)
        auto[0] += 1
        return "</w:t></w:r>" + build_field(cites, plain) + f'<w:r>{rpr}<w:t xml:space="preserve">'

    for i in range(0, len(parts), 2):
        parts[i] = citepat.sub(repl, parts[i])
    new_xml = "".join(parts)

    # strict validation before writing
    import lxml.etree as ET
    ET.fromstring(new_xml.encode("utf-8"))
    bad = re.findall(r"<w:t[^>]*>[^<]*<w:(?:r|fldChar|instrText)\b", new_xml)
    b = new_xml.count('fldCharType="begin"'); e = new_xml.count('fldCharType="end"')
    ro = len(re.findall(r"<w:r[ >]", new_xml)); rc = new_xml.count("</w:r>")
    to = len(re.findall(r"<w:t[ >]", new_xml)); tc = new_xml.count("</w:t>")
    ok = len(bad) == 0 and b == e and ro == rc and to == tc
    print(f"VALIDATION  r-in-t={len(bad)} begin==end={b==e} r-bal={ro==rc} t-bal={to==tc} -> {'PASS' if ok else 'FAIL'}")
    if not ok:
        print("ABORTED — not writing output (would not open in Word).")
        return 1

    data["word/document.xml"] = new_xml.encode("utf-8")
    tmp = a.output + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(infos[n], data[n])
    os.replace(tmp, a.output)
    print(f"\nWROTE {a.output} | auto-rebuilt cite-groups: {auto[0]}")
    if flagged:
        print("\nFLAGGED (left as plain text — resolve, then re-run):")
        seen = set()
        for full, c, st in flagged:
            if c in seen:
                continue
            seen.add(c); print(f"  [{st}] {c!r}")
    print("\nNEXT: open the output in Word -> EndNote -> Update Citations & Bibliography.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
