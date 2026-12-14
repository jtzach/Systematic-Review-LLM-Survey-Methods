# A local graph-assisted generation pilot

Four questions, three retrieval conditions and one small language model produced twelve saved answers. The first two questions show how the choice of reports can change. The last two hold the retrieved reports and order fixed so that the effect of displaying connections is easier to inspect.

**These are unverified model outputs.** This pilot demonstrates a working retrieval and generation pipeline and examples of failure. No human judges have evaluated the answers. It provides no estimate of a quality advantage for graph-assisted generation.

## Read the comparison

The [frozen output](../data/pilot.json) records the question, selected IDs, graph paths, answers, token counts, prompt and answer hashes, and mechanical reference checks. All three conditions use the same [retrieval implementation](retrieval.md) and underlying 64 report families with provisional positive recommendations, including core, boundary and minimal-history entries. The source cutoff is 10 November 2026. The saved pilot excludes the website’s additional bibliographic metadata. Changes to live filters do not alter any pilot answer.

| Condition | How five records were chosen | What the local model saw |
|---|---|---|
| A · Lexical | BM25 over the flat catalogue including tag names | Report notes, metadata, source and status |
| B · Graph ranking | Preserve lexical anchors and rank neighbors connected through shared tags | The same fields as A |
| C · Graph ranking with paths | Exactly the same five IDs in the same order as B | The same fields as B plus connecting paths and support counts |

The first comparison isolates retrieval changes while holding the presentation format constant. The second isolates path presentation while holding the ordered reports constant. Adding paths also increases input length by 198–211 tokens on these questions. A length-matched control would strengthen a future comparison. No dense-vector baseline or community-summary system was tested.

### Inspection examples

| Question | Report overlap between A and B | A point to verify before drawing conclusions |
|---|---|---|
| Q1 · Observed histories in road users and mobility | 4 of 5 | B replaces TRAVEL04 with ROAD07. C connects observed histories in TRAVEL09 and ROAD05, but then describes a single intersection. The supplied note distinguishes intersection versus midblock as outcome categories. It gives no support for that single-site claim. |
| Q2 · Driving style and past behavior | 3 of 5 | B adds TRAVEL06 and REC001321 and drops ROAD08 and ROAD06. C distinguishes enacting a style in a simulator from predicting a held-out person. The reader must still decide whether the route-choice comparison improves the answer. B garbles the identifier of DriverDoubles. |
| Q3 · Causal effect of a fare reduction | 5 of 5 | This negative control asks for causal proof absent from the packets. All three responses reject the requested conclusion. C nevertheless describes several reports collectively as modeling mode distributions, even though REC002500 concerns battery-electric vehicle purchase preferences. Check ancillary claims as well as the conclusion. |
| Q4 · Human histories and agent memory | 5 of 5 | C distinguishes the source of a history from the conditioning method. It also labels 6.2 as a table in TRAVEL09. The packet identifies Section 6.2 and Tables 1, 2 and 4. A and B attribute conditional prediction tests to ROAD08 as well as TRAVEL09, which the supplied ROAD08 appraisal does not establish. |

These observations compare output text with input notes only. They are prompts for human source checks. They do not adjudicate the underlying research.

### Diagnostic results

| Question | Detected report IDs in A / B / C | Input tokens in A / B / C | Output tokens in A / B / C |
|---|---|---|---|
| Q1 | 0 / 3 / 3 | 1,453 / 1,482 / 1,684 | 77 / 100 / 123 |
| Q2 | 4 / 0 / 3 | 1,441 / 1,567 / 1,768 | 93 / 96 / 115 |
| Q3 | 2 / 2 / 4 | 1,571 / 1,571 / 1,782 | 87 / 87 / 93 |
| Q4 | 4 / 4 / 3 | 1,535 / 1,535 / 1,733 | 110 / 110 / 140 |

A and B used identical prompts for Q3 and Q4 and produced identical answers. The twelve calls therefore yielded ten distinct prompt hashes and ten distinct answer hashes. No final output reached its generation limit. No answer complied with the requested square-bracket ID format. Two answers contained no recognized contiguous ID. Two contained possible malformed references. No detected contiguous ID fell outside its packet. These facts can coexist with serious factual errors.

- **cited** counts distinct contiguous letter-and-digit strings matching the documented pattern in the script, regardless of case. A string match is neither proof of attribution nor proof of support.
- **bracketed** counts ID-like strings inside square brackets. **invalid** identifies detected IDs absent from that answer’s five input records.
- **uncited** lists input IDs absent from the response. A selective answer may need only a subset.
- **possibleMalformed** is a heuristic flag for patterns such as “Road 05” and “DriverDoubles 01821”. The checker does not silently repair them. It can miss malformed references and can produce false positives.

## Reproduce the pilot

The [runner](../scripts/pilot.mjs) uses a local installation of [Ollama](https://docs.ollama.com/api/generate) and [Qwen3.5 2B](https://ollama.com/library/qwen3.5:2b). The recorded environment used Ollama 0.40.22 and the 2.3-billion-parameter Q8_0 build with model digest 53a3cb30c58c8971d650fd15e50fabe4e72bd40dcbf25fa08371460e49ee0b05. Generation used the installed model template, temperature zero, seed 7062, 4,096 context tokens, at most 300 new tokens, thinking off and streaming off. The remaining defaults come from that model build. No credentials or external inference services were used.

An early Q1 calibration tried a 360-token cap and the default packet instructions alone. The model imitated the JSON input format, and two of the three Q1 responses reached the cap. The calibration run was stopped. The saved run started over with an identical plain-English instruction appended to all three conditions and a 300-token cap. It retains all four complete triplets from the rerun, including citation and reasoning failures. The four questions were selected after inspecting the retrieval behavior. The pilot is exploratory.

From the repository root with Node.js 20 or newer, run

~~~sh
node --test site/retrieval.test.mjs
node scripts/pilot.mjs
~~~

These checks make no network calls. They recompute the input, ordering, bridge, prompt, answer and reference diagnostics. They can detect inconsistencies but cannot establish who generated a response or whether it is correct.

To generate a fresh copy, first preserve the original pilot or work in a separate checkout. The next command replaces data/pilot.json after each completed triplet. Use only a trusted local server with the pinned model already available.

~~~sh
node scripts/pilot.mjs --run
~~~

The script uses only 127.0.0.1 on port 11434, rejects redirects and never pulls a model. Add --resume after an interruption to continue at the next complete question. Matching the seed and settings does not guarantee byte-for-byte identical outputs on different machines. The checker accepts only the complete four-question snapshot unless resuming. Each prompt is the corresponding retrieval packet followed by two newline characters and the stored suffix. The offline blind-study script reconstructs these prompts for the coordinator.

## Evaluate before making a research claim

Use the [private rating kit](qualitative-study.md) to randomize presentation and keep the allocation key away from reviewers. The saved questions are useful for training and debugging. For the dissertation, freeze a separate evaluation set before running retrieval. Include questions where no connection should be made. Blind raters to the method, check claims against original papers, and record both helpful and misleading bridges. Avoid treating duplicated answers, repeated versions or overlapping reports as independent evidence.
