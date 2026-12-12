# IEEE Access manuscript preparation

**Target:** IEEE Access, article type **Survey**. **Status:** author-review draft; not submitted and not submission-ready. This is a formatting migration of the transportation-focused manuscript assessed on 10 November 2026, with a short description of the companion catalogue/provenance graph. It does not broaden the review or claim an implemented GraphRAG answering system or retrieval experiment. The dated venue/resource amendment is in [`../docs/protocol-amendment-2026-12-12.md`](../docs/protocol-amendment-2026-12-12.md).

The main source is `main.tex`. The scientific narrative is in `content.tex`, with the original bibliography and three conceptual illustrations retained. The final locally compiled reading copy is `main.pdf` (with an identical local copy under `output/pdf/`). The public-source protocol remains in `review_protocol.tex`, with its original execution date and amendments. Screening and extraction records are managed separately from the typesetting files.

Both named authors are affiliated only with the Technical University of Munich. The corresponding author is Ioannis Tzachristas, `ioannis.tzachristas@tum.de`. These details were confirmed by the author. No ORCID, IEEE membership, biography, funding statement or publication approval has been inferred.

## What changed

- The official IEEE Access LaTeX class and IEEE bibliography style replace the Elsevier layout.
- Three figures and two tables use full-width floats suitable for the two-column format. Table wording and scientific claims are preserved.
- Draft headers replace unassigned publication dates, DOI and volume identifiers. These local overrides are isolated in `draft-format.tex`; the official class is unmodified.
- The existing AI-use declaration is placed in the Acknowledgment section. The remaining disclosure requirements below are not represented as fulfilled.
- Author biographies are explicitly marked pending. These placeholders must be replaced with author-approved text before submission.
- A short Methods paragraph describes the actual Persona Atlas catalogue/provenance graph and marks inferred tags and pending human verification. The data-availability statement links to the working repository; no archival DOI, redistributed full texts or GraphRAG performance is claimed.

## Requirements checked on 12 December 2026

The [official submission guidelines](https://ieeeaccess.ieee.org/authors/submission-guidelines/) identify systematic literature reviews as Surveys and require a defined search/screening framework and a technical synthesis that adds to previous reviews. They require the IEEE Access two-column template, matching source and PDF files, all authors on both files, short author biographies, a populated public ORCID for the submitting author, and 3–10 keywords. The template describes a 150–250-word abstract; the retained abstract is approximately 214 words.

The journal recommends keeping the manuscript under 20 pages. Its page contains overlapping older and newer FAQ language for longer Surveys, so any eventual longer submission should be checked against the live instructions. The present draft has not been submitted to the portal or checked by its grammar checker.

IEEE Access requires disclosure of AI-generated text in the acknowledgments and citation of the AI system in affected sections. The existing declaration is retained, but exact tool/model identification where available, section-level citations, author review and final wording remain to be completed. Illustrations already have provenance and AI-use descriptions in their captions. Their final compliance must be checked with the authors and applicable IEEE rules.

## Scientific work and author inputs still open

- Resolve the retained eligibility queue: the last audited snapshot contains 14,815 screened title groups and 683 retained groups with unresolved eligibility. These are not final study counts.
- Complete source-version linkage, full-text assessment and evidence verification, including the five unavailable original pilot target texts and independent human scrutiny of the coauthored LLM-PDM report.
- Complete or transparently amend remaining search/citation coverage; update searches before final submission if required by the agreed protocol.
- Obtain human verification of eligibility, extraction and synthesis. No independent human screening has been claimed.
- Agree funding, competing interests, contributions, biographies, ORCID and both authors' approval.
- Verify the working repository link and contents at release, and establish any intended archival evidence deposit. A GitHub working repository is not automatically a final archived evidence dataset or DOI deposit.
- Resolve the remaining optional bibliography fields and retraction/version checks before submission.

## Compile

The complete official template dependencies used by the source are supplied in this directory. With a normal TeX installation, run:

```sh
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

The same source also supports Tectonic/XeTeX for local verification through explicit mappings for the template's Type 1 fonts and a separate `xetex-compat.tex` shim. The preview uses the official spot color's CMYK alternate because the template's `spotcolor.sty` requires pdfTeX primitives; pdfLaTeX retains the original spot-color handling. The official template is designed for pdfLaTeX. Local Tectonic compatibility does not replace checking a final build in the chosen submission environment.

`migration.json` records source hashes, template provenance and the limited formatting changes. `validation.json` records the performed compile, integrity and visual checks. Temporary template examples, caches and renders are in `_work/` and are excluded from Git. No downloaded primary-study PDFs are redistributed in this directory.

## Template provenance

The official template was downloaded from the journal's [LaTeX template link](https://ieeeaccess.ieee.org/wp-content/uploads/2026/05/ACCESS_latex_template_20260513-1-1.zip), dated 13 May 2026. Its class files, bibliography style, font files, small logo/bullet assets and `spotcolor.sty` are third-party template materials, not newly authored project code. They retain their original notices; see `TEMPLATE-NOTICE.txt`. Sample manuscripts, sample author photographs and the template's example PDF are not included in the public manuscript source.
