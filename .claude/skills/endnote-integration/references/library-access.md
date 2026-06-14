# Accessing the EndNote Library

You don't need to drive EndNote to get what you need from a library — you need each reference's
**rec-number** and bibliographic fields. Three read-only sources, easiest first.

## 1. BibTeX / RIS export (best)
In EndNote: `File → Export`, choosing **BibTeX** gives a text file whose keys ARE the
rec-numbers:

```bibtex
@article{RN42,
   author = {Smith, John and Doe, Jane},
   title = {…},
   journal = {…}, volume = {12}, number = {2}, pages = {100-120}, year = {2020},
   type = {Journal Article}
}
```

`RN42` → rec-number 42. Parse with
`re.findall(r'@\w+\{RN(\d+),(.*?)\n\}', text, re.S)`. This gives you, for every record:
first author surname, year, and the fields needed to build a `<record>`. **Re-export after adding
records** — an export does not auto-update, so freshly-added refs (RN206+) won't appear until you
export again.

## 2. The library files on disk
An EndNote library is a `.enl` file plus a same-named `.Data` folder:

```
Sustainability.enl
Sustainability.Data/
   sdb/sdb.eni        ← SQLite database of records ("SQLite format 3")
   sdb/pdb.eni
   PDF/…              ← attached PDFs
```

`sdb/sdb.eni` is a SQLite 3 database — you can open a **copy** read-only (`sqlite3` / Python
`sqlite3`) to enumerate records if no export is available. Never write to the live library; copy
first.

## 3. The document itself (and backups)
The surviving EndNote fields in the manuscript (and any earlier version) embed full `<record>`s
with their rec-numbers and the library **db-id** — harvest these directly (`extract_records.py`).
This is how you get full records without any export, for every ref that was ever a live field.

## Verifying it's the SAME library
Reconstruction is reliable only against the library that built the document. Cross-check a few
known rec-numbers: if the original field for "Smith 2020" had `<RecNum>42</RecNum>` and the export
shows `@article{RN42, author={Smith…}}`, it's the same library and the db-id matches. If
rec-numbers don't line up, the library was rebuilt/copied — you can still reconstruct (embed full
records), but EndNote may need a one-time *Update from My Library* re-link.

## ref-type codes (common)
`17` Journal Article · `10` Report · `25` Web Page · `1` Book · `47` Conference Paper. Use the
right code so EndNote formats the entry correctly (a report cited as a journal article looks wrong).
