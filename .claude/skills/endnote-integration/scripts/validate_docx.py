#!/usr/bin/env python3
"""Strict OOXML validation for a .docx — a proxy for "will Word open it?".

python-docx and lxml are lenient; Word is strict. This checks the failure modes that flatten
or corrupt reconstructed EndNote fields. Exit code 0 = pass, 1 = fail.

Usage:
    python validate_docx.py manuscript.docx
"""
from __future__ import annotations
import sys, re, zipfile


def validate(path: str) -> bool:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "ignore")

    checks = []

    # 1. well-formed XML
    try:
        import lxml.etree as ET
        ET.fromstring(xml.encode("utf-8"))
        checks.append(("well-formed XML", True, ""))
    except Exception as exc:  # noqa: BLE001
        checks.append(("well-formed XML", False, str(exc)[:80]))

    # 2. no runs / field chars / instrText inside a <w:t> (the file-corrupting bug, P1)
    bad = re.findall(r"<w:t[^>]*>[^<]*<w:(?:r|fldChar|instrText)\b", xml)
    checks.append(("no <w:r>/fldChar inside <w:t>", len(bad) == 0, f"{len(bad)} found"))

    # 3. field balance: begin == end (separate may legitimately be fewer)
    b = xml.count('fldCharType="begin"')
    e = xml.count('fldCharType="end"')
    checks.append(("fldChar begin == end", b == e, f"begin={b} end={e}"))

    # 4. run balance
    ro = len(re.findall(r"<w:r[ >]", xml))
    rc = xml.count("</w:r>")
    checks.append(("<w:r> balanced", ro == rc, f"open={ro} close={rc}"))

    # 5. text balance
    to = len(re.findall(r"<w:t[ >]", xml))
    tc = xml.count("</w:t>")
    checks.append(("<w:t> balanced", to == tc, f"open={to} close={tc}"))

    ok = all(passed for _, passed, _ in checks)
    print(f"Validation of {path!r}:")
    for name, passed, detail in checks:
        print(f"  [{'PASS' if passed else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not passed else ""))
    print("RESULT:", "PASS — safe to open in Word" if ok else "FAIL — do not ship")
    return ok


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(0 if validate(sys.argv[1]) else 1)
