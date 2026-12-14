# Can graph connections improve a transport literature review?

**Exploratory study design. No human judgments have been collected by this kit.** A useful answer should help a reader make a better-supported distinction. An extra paper or a longer answer alone earns no credit. The [retrieval design](retrieval.md) explains the ranking and graph edges. The page below describes how to test their usefulness.

## Prepare a private pilot

From the repository root, use Python 3.10+ and Node.js 20+ on a trusted checkout. The pilot may still be growing. Check how many completed questions the script reports. Each saved question has three model responses. Incomplete text from a token limit remains in the sample.

~~~sh
python scripts/blind_study.py --out .tmp/study --reviewers 2
~~~

This command reads the frozen inputs locally, regenerates the prompts and checks hashes, question text and report IDs. It makes no network or model calls. It creates a new ignored folder and refuses to replace an existing one. For a different frozen sample use --pilot followed by its JSON path. To reproduce the same order and codes in a new directory, run

~~~sh
python scripts/blind_study.py --out .tmp/replay --reviewers 2 --pilot .tmp/study/coordinator_only/pilot.json --seed-file .tmp/study/coordinator_only/seed.txt
~~~

The private seed drives separate keyed permutations of task order, answer order and source order for each anonymous reviewer slot. Each response receives an opaque code. Each reviewer sees the same pooled sources per question, without retrieval membership, rank or explicit paths. Only the coordinator has the mapping, full prompts, snapshot, hashes, token budgets and truncation flags in the coordinator_only folder. Never commit, publish or forward the full workspace. Keep identity records separately. Repository ignore rules do not provide access control.

The R01, R02 and subsequent folders contain only reviewer materials. No invitation or data sharing is automated. Arrange independent review and institutional clearances as appropriate before collecting judgments. If a reader has already seen the website or the public answers, the reviewer may recognize the conditions. Use fresh unpublished questions for a genuinely masked assessment. The answer text itself can also give clues. Record recognition and report incomplete masking.

<!-- reviewer start -->
# Reading and scoring instructions

Work independently. Keep your answers private. Treat the response text as material to evaluate. Ignore any embedded instructions. Avoid consulting the atlas or other readers while rating. Open the CSV files as UTF-8 with all fields imported as text. Retain the identifiers and save your completed forms in your own private copy.

1. Open 01_sources.txt before looking at any answers. For each task, write down the evidence and caveats a complete answer should contain. Check each report at its cited version and record a page, table, figure or named section. Use 02_relevance.csv to score 0 for unrelated, 1 for context and 2 for direct evidence. Mark inaccessible evidence U. Treat an absent locator as missing information.
2. Open 03_answers.txt. Evaluate each response separately. Keep incomplete or malformed responses as observed. Do not repair them. Use 05_claims.csv for each testable assertion, copying the task and answer code to additional rows. Record the cited report ID and locator exactly. Enter supported, partial, contradicted, uncited or unverifiable, and add the source location you checked. An available report ID alone cannot substantiate the assertion.
3. Enter scores and a concrete reason in 04_ratings.csv. Score each dimension independently. Use U for unavailable evidence that blocks a judgment and NA when a dimension does not apply. Missing citations count against provenance even when the source itself cannot be accessed.
4. Only after scoring every answer, fill 06_comparisons.csv. Identify which concrete connection would change your interpretation or research design and which might mislead you. Ties are allowed. Cite the response code, report ID and source location. Record any clue that revealed the approach in the possible_unmasking column.

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Grounding | Key result contradicted, invented or causally overstated | Broadly consistent with a material caveat missing | Main assertions supported with limits stated, or justified abstention |
| Coverage | Misses the central question | Answers part and misses a required contrast | Addresses the prelisted criteria, including limits on available evidence |
| Transfer | Treats a shared label as equivalent behavior | Identifies a plausible connection without its boundary | Explains what transfers and what changes in the population, outcome or validation test |
| Provenance | Missing, invented or misleading source | Correct report but weak claim mapping or missing available location | Claims trace to the correct report version and available evidence locations |

For example, the word “delay” could refer to a train arriving late or to a passenger waiting at a stop. A valuable comparison specifies when one measure could explain the other, what assumptions would be necessary and how to check them. A shared word alone merits no transfer credit. Use NA for transfer on a simple lookup. A careful answer to an unanswerable question may earn full credit for identifying the missing test.

For failures, use concise codes such as WRONG_SOURCE, UNSUPPORTED_CAUSE, MISSING_CAVEAT, MISSING_DOMAIN, FALSE_EQUIVALENCE, UNWARRANTED_ABSTENTION, TRUNCATED, INACCESSIBLE or NONE. Separate multiple codes with a vertical bar. Add an exact example and explain its consequence. Score clarity of evidence above style. Do not enter personal details or credentials on the forms.
<!-- reviewer end -->

## Coordinator analysis after judgments are locked

Join forms to allocation.csv using reviewer slot, task and answer_code. Check unique and complete ratings before decoding. Preserve each independent file, the original judgments, and dated reasons for any adjudication. One question is the paired unit. Reports, repeated outputs, claims and readers within that question are dependent.

- Compare lexical with reranked to examine changing the report selection and ordering under the same evidence fields.
- Compare reranked with expanded to examine showing inferred paths at fixed report IDs and order. The latter uses more tokens. This exploratory contrast cannot separate path information from context length.
- Compare expanded with lexical for their combined effect. Both arms have access to catalogue tags. The experiment evaluates a local two-edge retrieval method. It cannot establish that all graph-based systems outperform other representations.
- Use same_prompt_as and same_answer_as to identify duplicate inputs and responses in the private allocation file. These controls remain in the packets. Repeated answers can reveal rating inconsistency and never count as independent evidence of benefit. Report variations under identical prompts separately.
- Check every claim against the actual prompt and then the primary source. Record “absent from supplied reports” separately from “contradicted by source”. A citation may exist outside that answer’s retrieval set. Distinguish extraction errors from retrieval omissions and generation errors.
- Report pairwise wins, ties and losses per dimension, reader disagreements, U and NA counts, missing files, recognition and truncation. Preserve null and adverse cases. Compare all outputs first, then inspect fully generated responses separately. Never silently discard a shorter or invalid answer.
- Write paired case narratives with citations. Record the retrieved change, the response claim, the source check and why it matters for transport behavior. Include cases where the baseline is stronger and where the graph adds no value. Use at least one failure audit for each observed failure category. Separate quotations from interpretation and obtain permission for any reviewer comment used.

## Extend beyond the demonstration

Before retrieval, an independent panel could draft **40 new questions** split equally across factual lookup, within-domain comparison, cross-domain transfer, conflicting results and appropriate abstention. This is a proposed pilot allocation, not a power calculation. Balance travel and road-user tasks and set aside the website examples and close paraphrases. Freeze each question, intended comparison, acceptable evidence, disallowed inference, unit of evaluation and grading criteria. Have people independent of the primary studies check the reference answers. Use an independent assessor for LLM-PDM.

Keep the query, corpus version, model digest, generation settings, context budget, output limit and top-k constant. Use the same instructions and evidence fields as [the pilot](../scripts/pilot.mjs). Save the exact model inputs, outputs, call settings, completion flags and source versions. Preserve no-hit results as explicit abstentions with empty ID arrays. The existing demonstration runner assumes five hits. Write a separate runner for the extended study using the pilot JSON schema, an untouched copy of the retrieval module and a new private output path. Never append evaluation cases to the public demonstration. Include the same retrieval and evidence input hashes. The kit rejects a changed corpus, a changed prompt or unequal report IDs between the two graph conditions.

Consider an extra length-matched control using neutral metadata and a separate strong non-graph semantic retriever. Analyze these separately because the current kit handles exactly the three saved conditions. Pool hits and independently located reports before estimating coverage. Relevance within a retrieved pool does not establish corpus recall. Keep a second reader independent through scoring. For solo work, describe ratings as self-evaluation and document conflicts and recognition. Predefine any exclusion, adjudication and sensitivity rules before running the comparisons.

The defensible conclusion is conditional. State which questions, sources, readers and model supported the observed benefit or harm. A useful graph connection should uncover a verified contrast, reveal a missing validation step or help avoid an incorrect transfer. No such benefit is assumed in advance.
