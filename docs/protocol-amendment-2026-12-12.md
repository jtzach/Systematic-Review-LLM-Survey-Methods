# Protocol amendment: venue and companion evidence atlas

Recorded on 12 December 2026. This is a dated working amendment, not a prospective registration.

## Decisions

- The target journal is **IEEE Access**, using its Survey article category. No journal submission has occurred.
- The paper remains focused on persona-conditioned generative LLM methods for human behavior in transportation, comparing travel/activity decisions with road-user behavior.
- The companion website, **Persona Atlas**, uses a domain-aware data model so future collections can be added. Its current evidence collection covers transportation; it is not a systematic review of all LLM persona methods.
- The existing eligibility criteria and original screening decisions are unchanged by this amendment.

## Evidence status

The website draws from the saved 10 November 2026 assessment snapshot. Website publication or code changes do not constitute a new literature search. The catalogue contains assessed reports, contextual cases, exclusions and unresolved records. It is not the final set of included studies. Human source verification and closure of the retained eligibility queue remain open.

Browse classifications inferred from authored assessment notes are labeled as provisional. An inferred method tag is not a separately verified extraction from the paper. Missing fields mean unknown or unreported information, not evidence that a method or validation procedure was absent.

## Current graph functionality

The website exposes a structured catalogue graph connecting report records with their coded categories and source links. It supports navigation, inspection and comparison. It does not implement a GraphRAG question-answering system, measure causal effects, or establish that graph-assisted synthesis is superior to other methods.

## Proposed GraphRAG evaluation

A future evaluation would require a fixed question set and human-checked reference answers, separated from tuning. Compare a structured-table baseline, a strong lexical-plus-dense text retrieval baseline, and graph-assisted retrieval with the same corpus, generation model and comparable context budgets. If human-corrected evidence is available to the graph, it must also be available to a baseline.

Measure extraction accuracy, correct report/version/experiment attribution, evidence coverage, supported-answer accuracy, citation correctness, abstention on unanswerable questions, latency, cost and human correction effort. Distinguish automatic extraction from the corrected graph. No performance results are claimed before these experiments are completed.

The graph should retain report and version identifiers, experiment units, person-information provenance, conditioning mechanisms, behavioral targets, comparators, validation design, outcomes and precise supporting source locations. Shared datasets and repeated report versions must not be counted as independent human evidence.

## Publication and maintenance

The public repository distributes authored summaries, structured assessment records, code and manuscript source. It does not redistribute downloaded third-party full texts. Each new evidence release should record its search dates, source versions, decision changes and human verification status. Automated website hosting does not automatically update the literature.

## References for the design

- [IEEE Access submission guidelines](https://ieeeaccess.ieee.org/authors/submission-guidelines/)
- [Original GraphRAG research](https://www.microsoft.com/en-us/research/publication/from-local-to-global-a-graph-rag-approach-to-query-focused-summarization/)
- [GraphRAG query documentation](https://microsoft.github.io/graphrag/query/overview/)
- [Knowledge-Based Aerospace Engineering—A Systematic Literature Review (2025 preprint)](https://arxiv.org/abs/2505.10142)

Knowledge-graph-supported reviews already exist. The proposed contribution is a useful, auditable transportation evidence resource and, if evaluated, evidence about its added value for synthesis.
