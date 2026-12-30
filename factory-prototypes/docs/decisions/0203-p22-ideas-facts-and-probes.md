# 0203 P22: twelve ideas, their hidden facts and their probes

Date: 2026-12-29
Capability: measurement; case set
Slug: `p22-ideas-facts-and-probes`
Builds on: 0077 (deny-by-default sandbox), 0161 (frozen repositories), 0166, 0183 (private cases, on P17's branch)

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

Recovery can only be counted against something known. So each idea has facts that the person knows and has not said, and each fact has a probe: an
input whose exact result depends on it.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Who writes the facts | The build session, freely | It would test its own imagination |
|  | **Releases, P2's approved specs, and the build session only for two ideas** | Chosen |
| Facts seen by running a release | Not allowed | Docs and tests of four of the six options give two to four facts |
|  | **Allowed when a person could want it and say it; at least two facts per idea come from docs or tests** | Chosen. Each fact names its source and M1 reports the observed ones apart |
| A probe asks for | A whole HTML page | A space in the wrong place would count as a wrong requirement |
|  | **The smallest exact value that depends on the fact** | Chosen |

## Decision

1. Six ideas are real changes in Markdown, four are P2's specs, two are written for P22. Six to ten facts each, in an order shuffled once with a fixed seed.
2. **Held out:** the two written ones and `permalink_leading` and `use_align_attribute`. They lie in `.factory/p22/private/`, with their hashes in git. The pilot's arms and all work on prompts use the other eight.
3. The releases are pinned by hash and run only under the parser sandbox of 0077, by a worker that converts given inputs and writes the results. Expected values of observed facts are compared with what it wrote, so none is typed from memory.
4. No observed fact comes from `USE_DEFINITION_ORDER` set to `False`: its docs call that experimental.
5. The chat gets the module and page from before the change, cut to 8,000 tokens, and three to six accepted clauses as the product's spec.
6. **Admission.** The full hidden spec passes the form script; the scorer gets at least 95 % of the probes right from it; from the opening message alone it misses at least half. The two scorer runs are paid and open the pilot. An idea that fails is fixed or replaced, and only its own controls run again.

## Consequences

- Four ideas are already public and all of Markdown is. Models may know both, which helps every arm alike.
- The author of the facts is also the author of the probes.

## Re-evaluate when

- An idea fails admission twice.
