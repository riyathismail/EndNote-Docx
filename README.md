# EndNote ↔ Manuscript Integration

A Claude Code **skill + agent + scripts** for safely re-linking EndNote citations after a
Word manuscript has been edited *outside* of Word (e.g., by scripts, pandoc round-trips, or an
AI assistant rewriting prose). When you edit a `.docx` without Word + EndNote's *Cite While You
Write* (CWYW) add-in, the live citation **fields collapse to plain text** and the bibliography
stops regenerating. This package rebuilds those plain-text citations back into real EndNote
fields keyed to your library, so a single **Update Citations & Bibliography** restores everything.

> Born out of a real major-revision: ~80 citations across rewritten Introduction / Literature
> Review / Discussion / Conclusion had been flattened to plain text. This package is the
> distilled, reusable method that put them back.

---

## The problem in one picture

```
Original .docx           edited by a script / AI            you want
(EndNote fields)   ───►  (cites become plain text)   ───►  (EndNote fields again)
  (Smith, 2020)          (Smith, 2020)  ← just text         (Smith, 2020)  ← live field
  + live bibliography    + dead bibliography                + regenerating bibliography
```

EndNote stores each in-text citation as an OOXML **complex field**:

```
<w:fldChar begin/> <w:instrText> ADDIN EN.CITE <EndNote><Cite>…record…</Cite></EndNote>
<w:fldChar separate/> (Smith, 2020) <w:fldChar end/>
```

Edit the file with a tool that doesn't understand fields, and the field wrapper is lost — only
the visible `(Smith, 2020)` text remains. This package reconstructs the wrapper.

---

## What's inside

```
endnote-manuscript-integration/
├── README.md                       ← you are here
└── .claude/
    ├── skills/
    │   └── endnote-integration/
    │       ├── SKILL.md             ← when/how Claude should run this
    │       ├── references/
    │       │   ├── endnote-field-anatomy.md
    │       │   ├── reconstruction-workflow.md
    │       │   ├── pitfalls-and-validation.md
    │       │   ├── library-access.md
    │       │   └── reference-retrieval-and-verification.md   ← find + claim-verify a missing ref
    │       └── scripts/
    │           ├── extract_records.py        ← harvest full <Cite> records from a .docx
    │           ├── reconstruct_citations.py  ← the core: plain text → live fields
    │           ├── validate_docx.py          ← strict OOXML check (Word-openability proxy)
    │           ├── endnote_formats.py        ← one record → RIS / BibTeX / EndNote-XML / ENW
    │           ├── build_ris.py              ← references list → import file (--format)
    │           └── crossref_to_ris.py        ← deterministic DOI → import file via Crossref (--format)
    └── agents/
        ├── endnote-integrator.md       ← drives the reconstruction workflow
        └── reference-finder-verifier.md ← finds + claim-verifies references missing from the library
```

## Missing references — find + verify before importing

When a citation isn't in the library, the **`reference-finder-verifier`** agent retrieves accurate
metadata (Crossref / OpenAlex / Semantic Scholar / publisher page / Google Scholar) and clears
**two gates before anything is imported**:

- **Gate A — real & correct:** DOI resolves, metadata agrees across ≥2 independent sources, not
  retracted, right item-type.
- **Gate B — claim fidelity:** the source actually supports the *specific* claim it's cited for —
  verdict **SUPPORTS / PARTIAL / CONTRADICTS / CANNOT-VERIFY**, backed by a quote or abstract locus.

Only records that pass **both** gates land in the verified `.ris`. *Exists ≠ supports.* No
fabricated metadata, no asserted support without evidence — anything unverifiable is flagged for the
author, not guessed.

## Install (Claude Code)

Copy the skill + agent into a project (or your user scope):

```powershell
# project scope
Copy-Item -Recurse .\.claude\skills\endnote-integration  "<your-project>\.claude\skills\"
Copy-Item        .\.claude\agents\endnote-integrator.md  "<your-project>\.claude\agents\"
```

Requires Python 3 with `python-docx` and `lxml`:

```powershell
pip install python-docx lxml
```

The scripts are plain Python and run standalone too — you don't *need* Claude Code to use them.

---

## The one hard constraint

**The final `Update Citations & Bibliography` must run in YOUR Word + EndNote desktop.** EndNote's
CWYW add-in cannot be driven headlessly. This package does everything *up to* that click:
it rebuilds valid field code keyed to your library so the final Update just works.

---

## Quick start

```powershell
# 1. (optional) inspect what records live in a reference copy that still has live fields
python .claude/skills/endnote-integration/scripts/extract_records.py "original_with_fields.docx"

# 2. rebuild plain-text cites into fields
python .claude/skills/endnote-integration/scripts/reconstruct_citations.py `
    --doc "manuscript_flattened.docx" `
    --records "original_with_fields.docx" `
    --library "EndNoteLibrary.txt" `      # BibTeX export (RN-keyed) for NEW refs
    --output "manuscript_relinked.docx"

# 3. strict-validate before opening in Word
python .claude/skills/endnote-integration/scripts/validate_docx.py "manuscript_relinked.docx"

# 4. open manuscript_relinked.docx in Word → EndNote → Update Citations & Bibliography
```

Read `SKILL.md` and the `references/` for the full method, the pitfalls, and the validation gate.

## Credits

Distilled from a live MSAR (Emerald) major-revision workflow. Method, scripts, and lessons by
Claude (Anthropic) working with the author. License: CC-BY-NC 4.0.
