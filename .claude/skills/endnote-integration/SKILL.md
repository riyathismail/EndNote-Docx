---
name: endnote-integration
description: >
  Re-link EndNote citations in a Word manuscript after the .docx was edited outside Word (by a
  script, pandoc, or an AI rewriting prose), which flattens EndNote Cite-While-You-Write fields
  into plain text and breaks the bibliography. Rebuilds plain-text citations into real EndNote
  fields keyed to the user's library (rec-number + db-id, full embedded record), with strict
  OOXML validation so Word can open the result and one "Update Citations & Bibliography"
  regenerates everything. TRIGGER on: "EndNote", "citations became plain text", "re-link
  citations", "bibliography stopped updating", "CWYW fields lost", "relink references", "rebuild
  citation fields", "convert plain-text cites to EndNote".
---

# EndNote ↔ Manuscript Integration

## When to use
The user edited a `.docx` that uses EndNote, but **not through Word + EndNote's CWYW add-in**
(they used a script, pandoc, an AI assistant, etc.). The live citation fields are now **plain
text**: the visible `(Author, Year)` survives but the field wrapper is gone, so the bibliography
no longer regenerates. Goal: turn those plain-text cites back into live EndNote fields.

## The non-negotiable constraint
**The final `Update Citations & Bibliography` must run in the user's Word + EndNote desktop.**
EndNote's add-in cannot be driven headlessly. This skill prepares valid field code so that click
just works — it does not (and cannot) perform the Update itself. Always tell the user this.

## Inputs to gather first
1. The **flattened manuscript** (`.docx` with plain-text cites).
2. A **record source** — anything with the *live* EndNote fields for those cites: an earlier
   version of the same manuscript, a backup, or the same doc's surviving fields. (Full records
   live in these fields, as plain `instrText` or base64 `EN.CITE.DATA` — see field-anatomy.)
3. The **EndNote library** for any *new* references not in the record source: a BibTeX export
   (`File → Export`, RN-keyed `@article{RN123,…}`) or a `.ris`. Confirm new refs are imported.
4. The library's **db-id** — auto-detect from existing fields; it must match the library on the
   user's machine (see pitfalls: db-id mismatch).

## Workflow (see references/reconstruction-workflow.md for the full version)
1. **Work from a clean base.** If Word ever opened the file, it injects `<w:proofErr>` markers
   that fragment runs and break text matching. Reconstruct from a pre-Word backup, or strip
   proofErr first. Never edit a Word-fragmented file by string-matching cite text.
2. **Harvest full records** from the record source (`extract_records.py`): map
   `(first-author, year) → {rec-number: full <Cite> XML}`. Cover both plain `instrText` and the
   base64 `EN.CITE.DATA` blocks.
3. **Generate records for new refs** from the library export (`build_ris.py` logic / reconstruct's
   `--library`). Use the library's real rec-numbers.
4. **Find plain-text cites field-aware.** Split the document XML on existing field spans; only
   touch the *non-field* segments (so you never corrupt a surviving field's display text).
5. **Map each cite component** to one record. If `(author, year)` is ambiguous (multiple records),
   disambiguate by author count / second author. Flag — never guess — anything ambiguous,
   missing from the library, or with a wrong author order.
6. **Build the field with the run-split wrapper** (the #1 bug — see pitfalls). Always embed the
   **full record** (minimal rec-number-only fields render empty if the db-id differs).
7. **Strict-validate before saving** (`validate_docx.py`): `python-docx` is lenient, Word is
   strict. Require: well-formed XML, zero runs/fldChar inside `<w:t>`, `fldChar begin == end`,
   balanced `<w:r>` and `<w:t>`. Do not save if it fails.
8. **Hand back + tell the user to Update** in Word + EndNote. Warn that EndNote regenerates the
   whole bibliography from fields, so any still-plain (flagged) cites won't appear until rebuilt.

## Hard rules
- Never fabricate a citation or a record. Only reconstruct cites that map to a real library record;
  flag the rest for the user to resolve.
- Always embed the **full** record (travelling library), not a minimal rec-number reference.
- Always use the **run-split wrapper**; never let field runs land inside `<w:t>`.
- Always run the **strict validator** before declaring success; the Word-open test is the proof.
- Keep a **backup** before writing; reconstruction is idempotent from a clean base, so re-running
  is safe.
- Surface **author-order** and **db-id mismatch** issues explicitly — they cause silent wrong/empty
  citations.

## Missing references (not in the library)
A flagged cite often means the reference was never an EndNote record (e.g., added as plain text in
an earlier round). Do **not** invent it and do **not** blindly import the first search hit. Hand it
to the **`reference-finder-verifier`** agent, which retrieves accurate metadata (Crossref / OpenAlex
/ Semantic Scholar / publisher page / Google Scholar), then verifies on **two gates** before
import: **(A) the source is real and correctly described** (metadata agrees across ≥2 sources, not
retracted), and **(B) it actually supports the specific claim it is cited for** (SUPPORTS / PARTIAL
/ CONTRADICTS / CANNOT-VERIFY, with evidence). Only Gate-A+B-passing records go into the verified
`.ris`. See `references/reference-retrieval-and-verification.md`. *Exists ≠ supports* — require both.

## Scripts
- `scripts/extract_records.py` — inspect/harvest `(author, year, rec-number)` + full records.
- `scripts/reconstruct_citations.py` — the core reconstruction (auto + flag + validate).
- `scripts/validate_docx.py` — strict OOXML / Word-openability proxy.
- `scripts/endnote_formats.py` — one record → **RIS / BibTeX / EndNote-XML / ENW** (shared formatter).
- `scripts/build_ris.py` — references list → import file in any format (`--format`).
- `scripts/crossref_to_ris.py` — deterministic DOI → import file via Crossref (`--format`; Gate A).

## References
- `references/endnote-field-anatomy.md` — the OOXML field structure; instrText vs base64.
- `references/reconstruction-workflow.md` — the end-to-end method, step by step.
- `references/pitfalls-and-validation.md` — every trap we hit, and the validation gate.
- `references/library-access.md` — reading `.enl` / `.Data/sdb` and the BibTeX RN export.
- `references/reference-retrieval-and-verification.md` — find + claim-verify a missing reference.
