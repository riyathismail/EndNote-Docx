# Pitfalls & the Validation Gate

Every trap this method hit, why, and how to avoid it. Read before reconstructing.

## P1 — Field runs inside `<w:t>` (the file-corrupting bug)
**Symptom:** `python-docx` opens the rebuilt file fine, but Word says *"Word experienced an error
trying to open the file."*
**Cause:** the field runs (`<w:r><w:fldChar…>`) were inserted *inside* a text element, e.g.
`<w:t>…accounting <w:r><w:fldChar…></w:t>`. `<w:t>` may contain only text. `python-docx`/`lxml`
parse it (lenient); Word's schema validator rejects it.
**Fix:** the **run-split wrapper** (workflow §7): close `</w:t></w:r>` before the field, reopen
`<w:r>{rPr}<w:t…>` after. **Always validate** that zero `<w:r>`/`fldChar`/`instrText` appear
inside a `<w:t>` (`validate_docx.py`).

## P2 — Minimal field renders as empty `()`
**Symptom:** after Update, a rebuilt cite shows `()`.
**Cause:** the field embedded only `rec-number` + `db-id`, and the library's db-id differs from the
document's original. EndNote formats from the **embedded record**; if it's near-empty, the result
is empty.
**Fix:** embed the **full `<record>`** (travelling library). Then it resolves regardless of db-id.
Diagnostic: a *surviving original* field still resolving (grey, hyperlinked) proves db-id matches.

## P3 — Word's proofErr fragmentation
**Symptom:** cite text that python-docx reports as `(Alsmady, 2022)` is not found by a raw string
search of `document.xml`.
**Cause:** opening in Word inserted `<w:proofErr/>` markers that split the run around flagged
proper nouns.
**Fix:** reconstruct from a **pre-Word backup**, or strip `<w:proofErr[^>]*/>` and prefer the clean
backup (stripping alone leaves runs split when their `rPr` differ).

## P4 — base64 records missed
**Symptom:** some refs never reconstruct ("not in source") though they were live fields.
**Cause:** their records are stored as base64 `EN.CITE.DATA` in `<w:fldData>`, not plain
`instrText`.
**Fix:** decode every `fldData` blob when harvesting (field-anatomy §"Two storage forms").

## P5 — `&amp;` breaks component splitting
**Symptom:** "Governance & Accountability Institute, 2024" parses as "Governance &amp" + junk.
**Cause:** the `&amp;` entity contains a `;`, which collides with the `;` cite-group separator.
**Fix:** **unescape `&amp;`→`&` before splitting** on `;`.

## P6 — Ambiguous (author, year)
**Symptom:** one `(Surname, Year)` matches two library records (e.g., two same-year papers by the
same first author).
**Fix:** disambiguate by **author count** (cite "Nevo and Wade" = 2 authors → the 2-author record,
not the 3-author one). If still ambiguous, **FLAG** — never guess.

## P7 — Author-order entry errors
**Symptom:** a cite won't match, or renders authors reversed (e.g., "(Powell and DiMaggio)" instead
of "(DiMaggio and Powell)").
**Cause:** the library **record** has authors in the wrong order (second author entered first).
**Fix:** fix the **record** in EndNote (this is a data error, not a field error), then re-run.

## P8 — Substituted / mismatched source
**Symptom:** the cite says one source but the library has a different one for that slot (different
org/year that doesn't support the claim).
**Fix:** a **content decision** — ask the user whether to add the cited record or change the
in-text cite (and the sentence it supports). Never silently swap.

## P9 — The Update is not headless
EndNote's CWYW add-in only runs inside Word. You **cannot** perform *Update Citations &
Bibliography* from a script. Deliver valid field code; the user clicks Update. Also warn: Update
**regenerates the whole bibliography from fields**, so any still-plain cites vanish from the
reference list until rebuilt (and manually-added bibliography lines inside the EndNote field are
overwritten).

---

## The validation gate (run every time, before saving)
`python-docx` is lenient; **Word is strict**. Require ALL of:

| Check | Requirement | Why |
|---|---|---|
| Well-formed XML | `lxml.etree.fromstring` succeeds | basic parse |
| **Runs in text** | `0` matches of `<w:t[^>]*>[^<]*<w:(r\|fldChar\|instrText)` | P1 — the killer bug |
| Field balance | `count(fldCharType="begin") == count(...="end")` | no orphaned fields |
| Run balance | `count(<w:r[ >]) == count(</w:r>)` | structural integrity |
| Text balance | `count(<w:t[ >]) == count(</w:t>)` | structural integrity |

`count(separate)` may be **less** than begin/end — fields without a cached result are valid. Do
**not** require separate balance. If any required check fails, **do not save**; fix and re-run.
The ultimate proof is the user opening the file in Word — ask them to confirm once.
