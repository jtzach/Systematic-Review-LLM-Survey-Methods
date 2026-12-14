# Public evidence data

This is an **author-review dataset**, not a completed systematic-review inclusion ledger. The current collection concerns persona-conditioned generative LLM methods for human behavior in transportation. The broader search and full-text queue were not complete at the source cutoff of **10 November 2026**. The website revision is **12 December 2026**; the later website date does not imply a refreshed literature search.

The 181 entries are working report-family catalogue entries. The 64 eligible recommendations include core, boundary-response, and minimal own-agent-history strata. They are **not a final included-study count**. All assessment notes await human verification. Exclusion is under this review's scope, not an assessment of general paper quality.

- `source_assessments.json`: allowlisted author-created notes from the review ledger, preserving recommendations and source locators. No downloaded PDFs, bulk abstracts, full paper text, local file paths, or credentials are distributed.
- `year_metadata.json`: explicit bibliography years joined only by exact catalogue ID and matching source/version. The year refers to that version; a later journal publication's year is not transferred to an assessed preprint.
- `review_progress.json`: count-only snapshot of the larger review workflow, checked against the underlying screening and linkage records. These are normalized-title groups: 14,815 screened, 13,873 excluded, 274 advanced, and 668 uncertain at initial screening; 942 retained, of which 683 remained unresolved after subsequent linkage. These numbers must not be added to or equated with the 181 report-family catalogue entries.
- `evidence.json`: the public website catalogue, taxonomy, count semantics, provenance, and assessment notes.
- `graph.json`: a catalogue/provenance graph. Report-to-source links reproduce recorded public URLs. Method and persona-source edges are **inferred browse tags**, not validated claims that a study implements a mechanism. This graph is **not GraphRAG**.

Domain and method filters are deterministic keyword mappings from authored assessment notes. Explicitly nontransport application domains in exclusion rationales take precedence over generic transport keywords. These browse tags can be incomplete or wrong and require review. Model labels indicate model-family mentions, including baselines and version inconsistencies. Years come from explicit coded fields or exact matches to the existing assessed-version bibliography. A null year means that neither source supplied a matching year; years are not guessed from identifiers. A recorded URL or year does not imply that the complete paper was retrieved.

Rebuild locally with Python 3.10 or later; no external packages or APIs are required:

```sh
python scripts/build_data.py
python tests/data_checks.py
```

To import a revised author-created ledger, use `python scripts/build_data.py --import-source path/to/evidence_catalog.json`, inspect the sanitized snapshot and decisions, and rerun the checks. Do not supply a bulk full-text or abstract export. Changes to the search cutoff, eligibility protocol, or scope require an explicit metadata update; rebuilding does not perform new screening.

To refresh the optional year metadata from an existing assessed-version bibliography and its provenance records, use `python scripts/build_data.py --import-bibliography path/to/references.bib --import-reference-provenance path/to/added_reference_provenance.json`. The importer checks exact catalogue IDs and source identities, preserving arXiv version numbers. The checked-in subset supports subsequent offline builds without access to the original workspace.

The original source file's SHA-256 digest is preserved in the snapshot metadata. Source-linked extraction notes are assessments rather than a substitute for consulting the version of the paper cited. Any public reuse should preserve the AI-assisted and human-verification-pending labels.
