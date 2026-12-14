# LLM Persona Methods — Review and Evidence Atlas

Companion research repository for a systematic review of persona-conditioned large language models for human-behavior modeling. The current evidence collection concerns transportation; the data model is designed to support additional domains.

**Target journal:** [Communications in Transportation Research (COMMTR)](https://www.sciopen.com/journal/2097-5023), Review. No journal submission has been made.

**Scientific status:** author-review work in progress. The November 2026 search and assessment snapshot is provisional, with unresolved eligibility decisions and human verification pending. Catalogue entries and graph links must not be interpreted as a final set of included studies or proof of behavioral validity.

The repository contains the COMMTR working manuscript source, **Persona Atlas**, structured assessment records and reproducible build scripts. Downloaded third-party paper PDFs and credentials are not redistributed.

Authors: Ioannis Tzachristas and Constantinos Antoniou, Technical University of Munich.

[Read the ten-page working draft](docs/commtr-review.pdf) · [Inspect the executed searches](docs/search.pdf) · [Read the 14 December update](docs/public-source-update-2026-12-14.md) · [Open the horizontal graphical abstract](manuscript/graphical_abstract.pdf)

The source set uses public OpenAlex, TRID, arXiv, web and citation searches. Scopus was omitted. No Web of Science exports were used. Broad arXiv retrieval is incomplete. Of 14,815 groups screened by normalized title, 683 still require an eligibility decision. The [editable LaTeX reading copy](manuscript/main.tex) contains 25 references. The separate submission master uses the journal’s Word template.

## Persona Atlas

[Open the owner-private Atlas](https://persona-atlas-llm-methods.jtzach.chatgpt.site) or build the same site locally using the commands below.

- Start with a question about a traveler, a road user or a model evaluation. The three lessons use examples and immediate feedback.
- Follow one of six branches in the research map. Compare the conditioning methods and test whether correct mode shares imply correct individual predictions.
- Browse authors and the timeline. Combine eleven filters and a text query. Compare up to three reports, inspect evidence locations and export CSV or JSON.
- Explore which articles appeared with each publisher, where they were hosted and which method and persona tags co-occur. Inspect the records and the four underlying counts before interpreting the phi coefficient.
- Compare keyword and graph-assisted retrieval in the Graph lab. Download the paths and prompts for each query. The live comparison is deterministic. The saved pilot contains actual local model outputs.
- Read or print the [four illustrated lessons](docs/persona-atlas-visual-guide.pdf).

The Atlas covers **181 report families** as of 10 November 2026. **64 provisional recommendations** comprise 52 core, eight boundary and four minimal-history entries. All require human checks. A 14 December metadata update supplies authors for 181 records, version years for 180 and publishers for 68. The 23 journal articles and 99 preprints refer to the displayed versions. Records and publication versions can refer to the same study.

## Graph-assisted generation

The [retrieval design](docs/retrieval.md) explains how a shared method or persona tag can lead a reader to another report. The graph contains inferred associations and source links. It is not a verified citation network or a full-text graph of all papers.

The [local pilot](docs/pilot.md) compares twelve responses from one model on four questions. For the question about driving style, graph ranking replaced two of the five keyword results. On two other questions the ordered lists stayed identical. One response misidentified a section as a table. These cases motivate a [blinded evaluation](docs/qualitative-study.md). No quality improvement has been established. The study kit and its allocation key belong outside a public checkout.

## Illustrations

The [research mind map](manuscript/figure1_research_map.svg) organizes the area around six questions. The [worked example](manuscript/figure4_validation_example.svg) uses hypothetical trips. The illustrations are original diagrams produced with code assisted by OpenAI Codex and await editorial review. The teaching figures and horizontal graphical abstract can be regenerated with ReportLab using `python scripts/draw_figures.py`. Set `TIMES_TTF` to an available Times New Roman font file outside Windows. Rebuild the teaching handout with `python scripts/build_visual_guide.py` using ReportLab and pypdf. The short manuscript uses its own print layouts.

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
python tests/data_checks.py
python scripts/enrich_metadata.py --check
python tests/enrich_checks.py
node --test site/engine.test.mjs site/atlas.test.mjs site/retrieval.test.mjs
node scripts/pilot.mjs
python scripts/build_site.py --require-manuscript
python scripts/offline.py
python -m http.server 8765 --directory dist
```

Open `http://localhost:8765`. The output is a portable static site in `dist/`. Relative asset paths allow hosting beneath a repository subpath. Node.js is needed only for the JavaScript checks. See `manuscript/README.md` for LaTeX compilation.

The build serves `docs/commtr-review.pdf` as `dist/downloads/manuscript.pdf`. The optional offline script embeds all released assets in `../output/Persona-Atlas-10-pages.html`. No local language model or network is needed for saved comparisons. Visiting external paper links still requires internet access. Website generation does not rerun searches or complete screening.

## Updating the collection

Keep the source snapshot and its provenance when changing extraction records. Rebuild the catalogue and graph with `python scripts/build_data.py`, run the checks, and inspect affected records and source links. Record new search dates explicitly. Add domains through the data taxonomy and a corresponding scoped evidence collection; the expandable interface does not itself establish cross-domain coverage.

Please report corrections or candidate papers through [repository issues](https://github.com/jtzach/Systematic-Review-LLM-Survey-Methods/issues), with a DOI or primary source link and the affected record where applicable. A suggested paper still requires eligibility assessment.

## Attribution and permissions

The project distinguishes author-created review content from the publishers' source papers and the historical IEEE template assets. Template provenance is recorded in `manuscript/TEMPLATE-NOTICE.txt`. No blanket license is asserted over third-party materials. Public repository access does not imply a license to redistribute the original paper PDFs.
