# EndNote Field Anatomy (OOXML)

An EndNote in-text citation is a Word **complex field**. In `word/document.xml` it is a sequence
of runs:

```xml
<w:r><w:fldChar w:fldCharType="begin"/></w:r>
<w:r><w:instrText xml:space="preserve"> ADDIN EN.CITE &lt;EndNote&gt;&lt;Cite&gt;…&lt;/Cite&gt;&lt;/EndNote&gt;</w:instrText></w:r>
<w:r><w:fldChar w:fldCharType="separate"/></w:r>
<w:r><w:t xml:space="preserve">(Smith, 2020)</w:t></w:r>   <!-- the visible "result" -->
<w:r><w:fldChar w:fldCharType="end"/></w:r>
```

- **begin / separate / end** are `fldChar` markers. A field MAY omit `separate` (then it has no
  cached result) — so `count(separate) < count(begin)` is normal; the invariant is
  **`count(begin) == count(end)`**.
- **`instrText`** holds the field instruction: ` ADDIN EN.CITE ` followed by the EndNote XML,
  **XML-escaped** (`<`→`&lt;`, `>`→`&gt;`, `&`→`&amp;`).
- The **result run(s)** between `separate` and `end` are what shows when field codes are hidden.
  EndNote rewrites these on *Update*.

## The EN.CITE payload

```xml
<EndNote>
  <Cite>
    <Author>Smith</Author><Year>2020</Year><RecNum>42</RecNum>
    <DisplayText>(Smith, 2020)</DisplayText>          <!-- optional cached display -->
    <record>
      <rec-number>42</rec-number>
      <foreign-keys><key app="EN" db-id="pt2x…f2" timestamp="…">42</key></foreign-keys>
      <ref-type name="Journal Article">17</ref-type>
      <contributors><authors><author>Smith, John</author></authors></contributors>
      <titles><title>…</title><secondary-title>…journal…</secondary-title></titles>
      <periodical><full-title>…journal…</full-title></periodical>
      <volume>…</volume><number>…</number><pages>…</pages>
      <dates><year>2020</year></dates>
      <urls/><electronic-resource-num>…doi…</electronic-resource-num>
    </record>
  </Cite>
  <!-- a multi-source citation = multiple <Cite> blocks in one <EndNote> -->
</EndNote>
```

What EndNote matches on at *Update*: the **`rec-number` + `db-id`** in `foreign-keys`. If those
match the open library, EndNote refreshes from the library. If the db-id does **not** match (a
copied/recreated library), EndNote falls back to the **embedded `<record>`** — the "travelling
library." **Therefore always embed the full `<record>`**, not just a rec-number: a minimal field
renders as empty `()` when the db-id differs. `ref-type` `17` = Journal Article, `10` = Report.

## Two storage forms — you must read BOTH

EndNote stores small fields as plain `instrText`, and large ones (long records, multi-cite) as a
**base64 blob** inside the field's begin run:

```xml
<w:fldChar w:fldCharType="begin">
  <w:fldData xml:space="preserve">PEVuZE5vdGU+PENpdGU+…(base64)…</w:fldData>
</w:fldChar>
```

`base64.b64decode(...).decode('utf-8')` yields the same `<EndNote>…</EndNote>` XML. A harvester
that only scans `instrText` will **miss every base64 record**. Always scan plain `instrText`
**and** decode every `fldData` blob (`extract_records.py` does both).

## Display vs record
When rebuilding, set the visible result to the original `(Author, Year)` text and **strip any
`<DisplayText>`** from the embedded record so EndNote regenerates it cleanly in the user's style.
