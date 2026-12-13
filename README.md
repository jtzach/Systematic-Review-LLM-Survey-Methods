# LLM Persona Methods — Review and Evidence Atlas

Companion research repository for a systematic review of persona-conditioned large language models for human-behavior modeling. The current evidence collection concerns transportation; the data model is designed to support additional domains.

**Target journal:** [Communications in Transportation Research (COMMTR)](https://www.sciopen.com/journal/2097-5023), Review. No journal submission has been made.

**Scientific status:** author-review work in progress. The November 2026 search and assessment snapshot is provisional, with unresolved eligibility decisions and human verification pending. Catalogue entries and graph links must not be interpreted as a final set of included studies or proof of behavioral validity.

The repository contains the COMMTR working manuscript source, **Persona Atlas**, structured assessment records and reproducible build scripts. Downloaded third-party paper PDFs and credentials are not redistributed.

Authors: Ioannis Tzachristas and Constantinos Antoniou, Technical University of Munich.

The [13 December venue amendment](docs/commtr-transition-2026-12-13.md) describes the new target and remaining checks. The [reading PDF](manuscript/main.pdf) is a working preview. COMMTR requires the separate Word manuscript for submission.

## Persona Atlas

The [printable illustrated guide](docs/persona-atlas-visual-guide.pdf) puts the four figures and their teaching examples on individual landscape pages. To rebuild the guide after changing a figure, run `python scripts/build_visual_guide.py` with ReportLab and pypdf installed.

[Open the owner-private Persona Atlas preview](https://persona-atlas-llm-methods.jtzach.chatgpt.site). Access requires the owner's account; this is not yet a public research portal.

The companion website supports:

- Searching report titles, methods, model mentions and assessment notes.
- Filtering by behavior domain, conditioning method, person-information source, assessment status and scope.
- Comparing up to three reports with their source versions, evidence locations and appraisal notes.
- Exploring the illustrated research map and following a branch to matching reports.
- Comparing four conditioning setups and working through a two-person validation example.
- Browsing method categories and a separate interactive method-to-report network.
- Downloading filtered records as CSV or JSON.
- Inspecting the review's scope, provenance and remaining work.

The current data release contains **181 working report-family entries**, including **64 provisional eligible recommendations** across core, boundary and minimal-history strata. These are not final study-inclusion counts. All assessments await human verification. Browse tags are inferred navigation aids, not independently verified evidence claims.

The [research mind map](manuscript/figure1_research_map.svg) organizes the transportation review around six questions. The [worked example](manuscript/figure4_validation_example.svg) uses invented trips to show why agreement on mode shares cannot establish individual accuracy. All four illustrations and the [graphical abstract](manuscript/graphical_abstract.pdf) have editable SVG and vector PDF versions. They are conceptual drafts generated with code assisted by OpenAI Codex, pending journal policy clarification. To regenerate the SVG and PDF pairs, install ReportLab and run `python scripts/draw_figures.py`. The website uses the checked-in files directly.

The [interactive guide](https://persona-atlas-llm-methods.jtzach.chatgpt.site/#view=map) and [evidence network](https://persona-atlas-llm-methods.jtzach.chatgpt.site/#view=map&panel=network) are part of the private preview. The network connects provisional method tags to catalogue records. GraphRAG remains a proposal documented in [the dated protocol amendment](docs/protocol-amendment-2026-12-12.md).

## Repository layout

| Directory | Purpose |
|---|---|
| `site/` | Buildless HTML, CSS and JavaScript for the explorer |
| `data/` | Public assessment snapshot, generated catalogue, graph and provenance |
| `manuscript/` | COMMTR author draft, bibliography and editable vector figures |
| `scripts/` | Offline data generation and static-site build |
| `tests/` | Data and provenance checks |
| `docs/` | Protocol amendments and development notes |

## Build and preview

Use Python 3.10 or later; the site build has no third-party package dependencies.

```sh
python scripts/build_data.py
python tests/data_checks.py
node --test site/engine.test.mjs
python scripts/build_site.py
python -m http.server 8765 --directory dist
```

Open `http://localhost:8765`. The output is a portable static site in `dist/`. Relative asset paths allow hosting beneath a repository subpath. Node.js is needed only for the JavaScript checks. See `manuscript/README.md` for LaTeX compilation.

The build copies the verified `manuscript/main.pdf`, when present, to `dist/downloads/manuscript.pdf`. The manuscript is an unsubmitted author-review draft. Website generation does not rerun searches or complete outstanding screening.

## Updating the collection

Keep the source snapshot and its provenance when changing extraction records. Rebuild the catalogue and graph, run the checks, and inspect affected records and source links. Record new search dates explicitly. Add domains through the data taxonomy and a corresponding scoped evidence collection; the expandable interface does not itself establish cross-domain coverage.

Please report corrections or candidate papers through [repository issues](https://github.com/jtzach/Systematic-Review-LLM-Survey-Methods/issues), with a DOI or primary source link and the affected record where applicable. A suggested paper still requires eligibility assessment.

## Attribution and permissions

The project distinguishes author-created review content from the publishers' source papers and the historical IEEE template assets. Template provenance is recorded in `manuscript/TEMPLATE-NOTICE.txt`. No blanket license is asserted over third-party materials. Public repository access does not imply a license to redistribute the original paper PDFs.
