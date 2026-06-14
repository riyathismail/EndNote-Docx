# Finding & Verifying a Missing Reference

When a cited reference is **not in the EndNote library**, do NOT invent it and do NOT blindly
import the first search hit. Find it accurately, then verify it on **two gates** before it goes
into the library. The job is correctness, not coverage.

> Context: a large share of citations in recent literature are hallucinated or mis-attributed.
> The cost of a wrong reference in a submission is high. Both gates below are mandatory.

## Step 1 — Retrieve (accurate metadata, authoritative source)
Priority order (stop when you have a DOI + agreeing metadata):
1. **Known DOI → Crossref** (`https://api.crossref.org/works/{DOI}`) — authoritative. Use
   `crossref_to_ris.py` for a deterministic DOI → RIS.
2. **No DOI → search for it**: Crossref bibliographic query
   (`https://api.crossref.org/works?query.bibliographic=<title author year>&rows=5`), then
   **OpenAlex** (`https://api.openalex.org/works?search=...`) and **Semantic Scholar**, then the
   **publisher article page** / **Google Scholar** to recover the DOI.
3. Prefer the **publisher's official citation export** (RIS/BibTeX) when present.

Never type metadata from memory. Every field (authors, year, title, venue, volume, pages, DOI)
must come from a retrieved source.

## Step 2 — Gate A: existence & metadata accuracy
The record must be a **real, correctly-described paper**:
- DOI resolves, and metadata **agrees across ≥2 independent sources** (Crossref + OpenAlex/S2).
  Reconcile author order, year, and venue. A single weak source is not enough.
- Watch for: a different paper with a similar title; wrong year/venue; an org/report vs a journal
  article; **retraction** (Crossref `update-to` / Retraction Watch); predatory venues.
- If sources conflict or only one is found → **FLAG**, do not add.

## Step 3 — Gate B: claim fidelity (does it support THIS claim?)
A real paper is not enough — it must **substantiate the specific statement it is cited for**.
1. Quote the exact in-text **claim/sentence** the citation supports (from the manuscript context).
2. Retrieve the source's **abstract** (and accessible full text / the relevant section).
3. Assess and assign a verdict, **with evidence**:

| Verdict | Meaning | Action |
|---|---|---|
| **SUPPORTS** | clear evidence the source substantiates the claim (give the quote / locus) | include |
| **PARTIAL** | related but narrower/weaker than the claim states | user decides; consider hedging the claim or a better source |
| **CONTRADICTS** | source says the opposite / does not support it | **do not use** |
| **CANNOT-VERIFY** | paywalled, no accessible text, abstract insufficient | flag for the user's judgement |

Only **SUPPORTS** is auto-included. PARTIAL/CANNOT-VERIFY → ask the user. CONTRADICTS → reject and
recommend a correct source or removing the claim.

Distinguish the two gates explicitly: *exists ≠ supports*. A correctly-cited paper must pass both.

## Step 4 — Output
- A **verified `.ris`** containing only Gate-A + Gate-B-passing records (ready for EndNote import).
- A **per-reference report**:
  - the claim (quoted) + which section/paragraph it is in;
  - the source: title, authors, year, venue, **DOI**, and the ≥2 sources that agree on metadata;
  - the **fidelity verdict** + the supporting evidence (quote or abstract locus);
  - recommendation (include / hedge claim / find better source / drop claim).

Then hand the verified `.ris` to the EndNote import step; afterwards re-export the library so the
new rec-numbers are available for `reconstruct_citations.py`.

## Hard rules
- Never fabricate a DOI, metadata, or a supporting quote. No evidence → CANNOT-VERIFY, not SUPPORTS.
- Never import a record that fails Gate A or whose claim fidelity is CONTRADICTS.
- Mark paywalled / unverifiable items honestly; let the user decide.
- Keep retrieval and verification **separate** in the report so the user can audit each.
