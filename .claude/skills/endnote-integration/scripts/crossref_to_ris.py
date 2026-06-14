#!/usr/bin/env python3
"""Deterministic DOI -> RIS via the Crossref REST API (authoritative metadata, no fabrication).

Fetches the official record for a DOI and emits a single RIS entry for EndNote import. Reduces the
risk of typo'd / hallucinated metadata: every field comes from Crossref. Flags likely retractions.

Usage:
    python crossref_to_ris.py 10.1108/MSAR-08-2025-0277            # print RIS
    python crossref_to_ris.py 10.1108/MSAR-08-2025-0277 out.ris    # write RIS

If this machine has no outbound network, the script prints the Crossref URL to fetch with a
WebFetch tool and the field map to fill — it never invents values.

NOTE: This confirms a DOI's metadata (Gate A). It does NOT verify that the source supports a claim
(Gate B) — that is the reference-finder-verifier agent's job. Do both before importing.
"""
from __future__ import annotations
import sys, json, html
from endnote_formats import dump, EXT  # noqa: E402


def crossref_json(doi: str) -> dict | None:
    url = "https://api.crossref.org/works/" + doi.strip()
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "endnote-integration/1.0 (mailto:user@example.com)"})
        with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310
            return json.loads(r.read().decode("utf-8"))["message"]
    except Exception as exc:  # noqa: BLE001
        print(f"# no direct network ({exc}). Fetch this URL with a WebFetch tool instead:\n# {url}",
              file=sys.stderr)
        return None


_KIND = {"journal-article": "article", "proceedings-article": "conf", "report": "report",
         "posted-content": "article", "book": "book", "book-chapter": "chapter"}


def crossref_to_rec(m: dict) -> dict:
    """Crossref JSON message -> the shared record dict (endnote_formats)."""
    authors = []
    for a in m.get("author", []):
        fam, giv = a.get("family", ""), a.get("given", "")
        if fam:
            authors.append(f"{fam}, {giv}".rstrip(", "))
    try:
        year = str(m["issued"]["date-parts"][0][0])
    except Exception:  # noqa: BLE001
        year = ""
    return {
        "type": _KIND.get(m.get("type", ""), "article"),
        "authors": authors, "year": year,
        "title": html.unescape((m.get("title") or [""])[0]),
        "journal": html.unescape((m.get("container-title") or [""])[0]),
        "volume": m.get("volume", ""), "issue": m.get("issue", ""),
        "pages": m.get("page", ""), "doi": m.get("DOI", ""),
    }


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="DOI -> EndNote import file via Crossref.")
    ap.add_argument("doi")
    ap.add_argument("out", nargs="?", help="output file (extension set by --format if omitted)")
    ap.add_argument("--format", default="ris", choices=["ris", "bibtex", "enw", "endnote-xml"],
                    help="EndNote import format (default ris)")
    a = ap.parse_args()
    m = crossref_json(a.doi)
    if m is None:
        return 3
    # retraction / correction signal
    if any(u.get("type") == "retraction" for u in m.get("update-to", [])) or \
       "retract" in (m.get("title", [""])[0] or "").lower():
        print("# WARNING: possible RETRACTION — verify before use.", file=sys.stderr)
    out_text = dump([crossref_to_rec(m)], a.format)
    out_path = a.out or ("crossref_record" + EXT[a.format])
    if a.out is not None:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(out_text)
        print(f"wrote {out_path}")
    else:
        print(out_text)
    # echo key fields for the human/agent to sanity-check against the article page (Gate A)
    print("\n# verify against the article page:", file=sys.stderr)
    print(f"#   title : {(m.get('title') or [''])[0]}", file=sys.stderr)
    print(f"#   year  : {m.get('issued',{}).get('date-parts',[['?']])[0][0]}", file=sys.stderr)
    print(f"#   venue : {(m.get('container-title') or [''])[0]}", file=sys.stderr)
    print(f"#   type  : {m.get('type','?')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
