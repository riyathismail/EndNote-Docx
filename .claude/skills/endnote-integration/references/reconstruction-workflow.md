# Reconstruction Workflow (end to end)

The proven sequence for turning plain-text citations back into live EndNote fields.

## 0. Confirm the situation
- The `.docx` has a **mix** of live EndNote fields (the parts you didn't edit) and **plain-text
  cites** (the parts edited outside Word).
- The user still has the **EndNote library** that built the document, plus a **record source**
  with live fields for most cites (an earlier version / backup).

## 1. Establish a clean base (avoid Word's run fragmentation)
When Word opens a doc it inserts `<w:proofErr w:type="spellStart"/>` / `spellEnd` around words it
flags (proper nouns especially). These **split runs**, so a cite like `(Alsmady, 2022)` becomes
`(` · `Alsmady` · `, 2022)` across three runs — and naive text matching fails.

- **Best:** reconstruct from a backup saved *before* the file was opened in Word (contiguous runs).
- **Otherwise:** strip `<w:proofErr[^>]*/>` first. (Stripping alone leaves runs split if their
  `rPr` differ — Word fragments with inconsistent formatting — so prefer the clean backup.)

## 2. Detect the library db-id
Read the most common `db-id="…"` from the existing fields in the doc/source. All rebuilt fields
must carry this db-id. (It still works even if it later mismatches, because you embed full
records — but matching db-id means EndNote re-links to the library cleanly.)

## 3. Harvest full records (record source → map)
`extract_records.py` builds `(<Author>.lower(), <Year>) → {rec-number: <Cite> XML}` from:
- every `<Cite>…</Cite>` in plain `instrText`, **and**
- every `<Cite>` inside a **base64 `fldData`** blob (decode first).
Strip `<DisplayText>` from each record.

## 4. Generate records for NEW references
Refs added after the source was saved (or added manually as plain text in a prior revision) are
**not** in the source. Get them from the EndNote library:
- Have the user **import** them (use `build_ris.py` to hand them a `.ris`), then
- read the library's **BibTeX/RIS export** to get each new ref's **real rec-number**, and
- generate a full `<record>` (article `ref-type 17`, report `10`).
Do not invent rec-numbers — they must match the library.

## 5. Find plain-text cites — field-aware
Split `document.xml` on existing field spans:
`re.split(r'(<w:fldChar …"begin".*?<w:fldChar …"end"/>)', xml, DOTALL)` → even segments are
non-field text, odd segments are surviving fields. **Only edit the even segments.** This prevents
corrupting a surviving field whose *display text* also looks like `(Author, Year)`.

Within a non-field segment, match cite groups: `\(([A-Z][^()]*?\b(?:19|20)\d\d[a-z]?[^()]*?)\)`
(a parenthetical that starts with a capital and contains a year — excludes `(about 98.6%…)` etc).

## 6. Map components → records (auto vs flag)
Split a group on `;` into components. For each, extract `(first-author, year)`:
- strip trailing year, ` et al.`, and ` and …`; take the surname before the first comma.
- **Unescape `&amp;` before splitting** — its `;` otherwise breaks the component split
  (e.g., "Governance & Accountability Institute").
Look up in the map:
- exactly one record → **AUTO**.
- multiple records (same author+year) → disambiguate by **author count** (cite "X and Y" = 2;
  "X, Y and Z" = 3; "X et al." = many). One match → AUTO; else **FLAG**.
- no record → **FLAG** (new ref not imported, or author-order mismatch — see below).
If *any* component of a group flags, leave the **whole group** as plain text and report it.

## 7. Build the field — WITH the run-split wrapper
Replace the plain `(group)` text with:
```
</w:t></w:r>                                  ← close the current run/<w:t>
<w:r><w:fldChar begin/></w:r>
<w:r><w:instrText> ADDIN EN.CITE {escaped EN.CITE XML} </w:instrText></w:r>
<w:r><w:fldChar separate/></w:r>
<w:r>{rPr}<w:t>(group)</w:t></w:r>             ← visible result (keep your change-mark colour)
<w:r><w:fldChar end/></w:r>
<w:r>{rPr}<w:t xml:space="preserve">          ← REOPEN a run so following text continues
```
The leading `</w:t></w:r>` and trailing `<w:r>{rPr}<w:t…>` are **mandatory**. Without them the
field runs end up *inside* the original `<w:t>` — invalid OOXML that Word refuses to open.

## 8. Strict-validate, then save
Run `validate_docx.py`. Require all of: well-formed XML; **zero** runs/fldChar inside `<w:t>`;
`fldChar begin == end`; balanced `<w:r>` and `<w:t>`. Only then write the output (back up first).

## 9. Hand off
Tell the user: open the output in **Word → EndNote → Update Citations & Bibliography**. The fields
resolve and the bibliography regenerates (alphabetised — this also fixes manually-misordered
entries). Any still-flagged cites stay plain text until resolved, and **won't appear in the
regenerated bibliography** until rebuilt — note this so the user isn't alarmed.

## 10. Resolve flags, repeat the 2–3 stragglers
Typical flags: a new ref not yet imported; an **author-order** entry (e.g., a classic entered
second-author-first → cite won't match and renders in the wrong order — fix the *record*); an
org/report ref the user substituted with a different source (a content decision — ask, don't
guess). Resolve, re-export the library, re-run for those few.
