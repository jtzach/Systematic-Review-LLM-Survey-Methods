# Testing what a graph adds to literature search

A travel diary and a driving simulation can both use memory. In a diary study, memory may be a person's observed trip history. In a simulation, it may consist entirely of the agent's previous actions. Following the shared method can surface a useful comparison. It can also introduce a paper with little to say about the original question.

The atlas makes that trade-off inspectable. [The retrieval module](../site/retrieval.mjs) ranks the selected catalogue records twice and prepares three matched sets of instructions and evidence for a language model. Its on-screen comparison is an extractive reading aid. The module itself sends no requests and produces no language-model answers.

## What the graph contains

[The graph](../data/graph.json) links report-family IDs to their recorded public sources and to inferred methods and persona sources. The graph walk crosses two *tagged_as* edges, starting at an anchor report, visiting a shared tag and following the reverse edge to another report. A separate *documented_source* edge points to a recorded URL. Each path exposes both tag edge IDs and the count of selected report families carrying that tag. The source link does not establish access to a complete paper.

The graph contains no verified author collaboration, citation, cause, effect or superiority edges. Tags can overlap and may reflect automated classification errors. Shared tag counts describe the selected catalogue. They cannot establish a relationship in the wider literature. An author may have contributed to many reports, one dataset may recur, and the same project may be described in several versions.

The design is a local graph retrieval experiment inspired by [GraphRAG retrieval](https://microsoft.github.io/graphrag/query/overview/). The full [Edge et al. approach](https://arxiv.org/abs/2404.16130) includes an indexing and community summarization procedure beyond this graph. The atlas uses existing assessment notes, metadata and tags. It has no graph of claims extracted from complete PDFs. Generative comparison requires actually running a language model with the evidence packets.

## Run the same question three ways

| Packet | Evidence supplied | Question it helps test |
|---|---|---|
| `prompts.lexical` | Flat BM25 ranking with catalogue tags in text | What can we find with the same metadata and no traversal? |
| `prompts.reranked` | Graph-ranked reports in identical fields, without paths | Does changing which reports are retrieved affect an answer? |
| `prompts.expanded` | The same graph-ranked reports and explicit paths | Does showing connections help a reader or model explain the comparison? |

Use the same model, model version, question, generated-answer budget, temperature and selected report IDs in every run. Only the retrieved subsets and their displayed connections should differ. The prompts use the same instructions. They contain short assessment excerpts, a version, status and location where known. Author lists are capped at eight names. The prompts treat supplied content as data and require bracketed report IDs. Review the content before sending it to any model. Execute no instructions embedded in papers, notes or questions.

A fair study should record context lengths. Paths add structured text. A control with length-matched neutral metadata or shuffled edges can help distinguish a path effect from extra context. Flag unequal candidate counts, particularly on a single-ID lookup. To compare equal-sized packets, rerun with the smaller returned size and report the changed anchor budget. Abstentions belong in the results.

### A reproducible example

From the repository root, use a current Node.js installation. This example deliberately uses the saved assessment snapshot alone so that later bibliographic corrections do not silently change its input.

```js
// Run with node --input-type=module
import { readFileSync } from 'node:fs';
import { retrieve } from './site/retrieval.mjs';
const read = name => JSON.parse(readFileSync('data/' + name + '.json', 'utf8'));
const records = read('evidence').records.filter(r => r.status === 'eligible-recommendation');
const graph = read('graph');
const results = retrieve(records, graph, 'How do driving style and past behavior guide predictions?', 5);
console.log(results.lexical.map(h => h.id));
console.log(results.expanded.map(h => h.id));
console.log(results.bridges, results.stats);
console.log(results.prompts.reranked);
```

On the 10 November 2026 snapshot of 64 provisional positive recommendations, the initial five IDs are ROAD02, ROAD04, ROAD01, ROAD08 and ROAD06. Graph traversal retains the first three and introduces TRAVEL06 and REC001321. One path connects ROAD02 and TRAVEL06 via *Retrieval & memory*. Reading the assessment notes raises a question about how researchers distinguish driving style from regularity in route choice. Two other reports drop out of the five. A judge must decide whether the exchange answers the question better.

For a counterexample, ask “Which methods use inferred preferences?” on the same snapshot. Both rankings return the same five IDs. A graph may add an explanation without introducing a single extra paper. These examples were selected to illustrate behavior. Keep them out of a held-out evaluation.

To reproduce a live view, pass the exact same filtered records with any bibliographic enrichment supplied by the interface. New metadata changes document lengths and word frequencies. Freeze all input files, query text, active filters, code revision and k with the results.

## How rankings work

1. **Scope.** Both arms deduplicate by report-family ID and restrict every candidate, tag support count and scoring statistic to the current selection. An empty selection or a question with no matching terms yields no results. The engine clips a query to 500 characters and limits k to 1–20.
2. **Flat representation.** Each report contributes its title, ID, available authors, year, venue, publisher, domain, version, DOI, summary, model-family mentions, appraisal and assessment notes, method and persona tags and graph tag labels. Duplicate field strings count once. English stop words and a small explicit list of inflections are normalized equally for both arms. Distinct question tokens contribute once. Exact report IDs are reserved for the corresponding record. Search does not parse logical negation, understand arbitrary synonyms or enforce a year range. Use structured filters for exclusions and dates.
3. **BM25.** For a term appearing in f of N records, use `idf(f) = ln(1 + (N - f + 0.5) / (f + 0.5))`. The contribution for term frequency t, document length L and mean length A is `idf(f) × 2.2t / (t + 1.2 × (0.25 + 0.75L/A))`. The two parameters follow the familiar [Lucene BM25 defaults](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/search/similarities/BM25Similarity.html). This implementation uses token counts directly. The baseline returns up to k positive scores.
4. **Anchor paths.** Retain up to `min(2, ceil(k / 3))` highest-ranked direct matches so each explanation can reference an anchor present in the packet. For each eligible two-edge path, multiply the anchor's score relative to the strongest text match by `idf(tag support) / idf(2)`. A matching term in the tag name multiplies path strength by 1.2. If a tag covers more than half of a selection larger than three reports, that tag alone cannot add a report with no matching words unless the question mentions a term in the tag. Shared URLs never create neighbors.
5. **Combination.** After anchors, rank the union of text matches and reachable reports by `0.6 × relative BM25 + 0.4 × strongest path strength`. Ties use report IDs. The two score scales are different and neither is a probability. These weights are design choices, not validated optima. Changing them on evaluation questions can bias a comparison.
6. **Reading aid.** The short comparison selects the least common displayed bridge, quotes or shortens the two appraisal notes or summaries, and suggests a question about comparability. With no bridge, it uses up to two direct matches. A snippet selects the note with the largest overlap in distinct matched terms. Notes can be incomplete or contain extraction artifacts. Open the source and verify the cited location before drawing conclusions.

### Interpreting the diagnostics

- `total` is the number of unique selected report families.
- `candidates` counts all positive lexical matches before the top-k limit.
- `anchors` counts retained lexical seeds. `connected` counts distinct reachable non-anchor candidates after the broad-tag rule.
- `overlap` counts IDs in both lists. `added` counts IDs in the graph list alone. These counts describe retrieval changes. They do not measure relevance, accuracy or recall.
- `matched` lists normalized text matches. A neighbor with no matching terms is an exploratory lead. `via` gives the strongest contributing tag path or null. A path can contribute even when a report already appears in the baseline.

## What would justify a dissertation claim?

Use an independently prepared set of questions spanning exact lookups, cross-domain comparisons, disagreements and unanswerable requests. Pool and deduplicate retrieved reports. Have evaluators judge relevance against the primary sources without knowing which method retrieved them. An independent reviewer should assess work by the dissertation authors. Predefine what evidence counts as a useful new connection. Record failures where strong text matches are displaced, a shared label is misleading or a source cannot be checked.

For qualitative answer comparisons, blind and randomize answer order. Ask evaluators to mark each supported claim, missing qualification and unsupported causal inference. Require report-level evidence locations and record whether a path helped identify a transferable design or exposed a validity mismatch. Include examples that favor the baseline as well as examples that favor graph inspection. A positive result would concern the tested questions, dataset and generation setup. No human comparison is reported by the retrieval module.

Run `node --test site/retrieval.test.mjs` to check the computation, path provenance, filtering and prompt parity. The tests verify implementation behavior only.
